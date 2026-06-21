"""
数据存储模块 - SQLite 数据库 + 活动记录管理
"""
import sqlite3
import json
from datetime import datetime, date
from pathlib import Path
from typing import Optional


class ActivityDB:
    """活动数据库管理"""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path)
        self._init_db()
    
    def _get_conn(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        return conn
    
    def _init_db(self):
        with self._get_conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS activities (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    date TEXT NOT NULL,
                    hour INTEGER NOT NULL,
                    app_name TEXT,
                    window_title TEXT,
                    screenshot_path TEXT,
                    created_at TEXT DEFAULT (datetime('now','localtime'))
                );
                
                CREATE TABLE IF NOT EXISTS daily_reports (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date TEXT NOT NULL UNIQUE,
                    raw_activities_count INTEGER,
                    report_content TEXT,
                    created_at TEXT DEFAULT (datetime('now','localtime'))
                );
                
                CREATE INDEX IF NOT EXISTS idx_activities_date ON activities(date);
                CREATE INDEX IF NOT EXISTS idx_activities_hour ON activities(hour);
            """)
    
    def add_activity(self, timestamp: str, app_name: str, window_title: str, screenshot_path: str):
        dt = datetime.fromisoformat(timestamp)
        with self._get_conn() as conn:
            conn.execute(
                "INSERT INTO activities (timestamp, date, hour, app_name, window_title, screenshot_path) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (timestamp, dt.strftime("%Y-%m-%d"), dt.hour, app_name, window_title, screenshot_path)
            )
    
    def get_today_activities(self) -> list:
        """获取今天的活动记录"""
        today = date.today().isoformat()
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM activities WHERE date = ? ORDER BY timestamp",
                (today,)
            ).fetchall()
        return [dict(r) for r in rows]
    
    def get_date_activities(self, target_date: str) -> list:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT * FROM activities WHERE date = ? ORDER BY timestamp",
                (target_date,)
            ).fetchall()
        return [dict(r) for r in rows]
    
    def get_activity_summary(self, target_date: str) -> dict:
        """获取某天的活动摘要（用于AI总结）"""
        with self._get_conn() as conn:
            # 按应用统计使用时间
            rows = conn.execute("""
                SELECT app_name, window_title, 
                       MIN(timestamp) as first_seen,
                       MAX(timestamp) as last_seen,
                       COUNT(*) as snapshot_count
                FROM activities 
                WHERE date = ?
                GROUP BY app_name, window_title
                ORDER BY snapshot_count DESC
            """, (target_date,)).fetchall()
        
        apps = {}
        for r in rows:
            app = r["app_name"] or "unknown"
            if app not in apps:
                apps[app] = {"total_snapshots": 0, "windows": []}
            apps[app]["total_snapshots"] += r["snapshot_count"]
            apps[app]["windows"].append({
                "title": r["window_title"],
                "first_seen": r["first_seen"],
                "last_seen": r["last_seen"],
                "snapshots": r["snapshot_count"]
            })
        
        # 按小时分布
        hour_rows = conn.execute("""
            SELECT hour, COUNT(*) as cnt 
            FROM activities 
            WHERE date = ? 
            GROUP BY hour 
            ORDER BY hour
        """, (target_date,)).fetchall()
        
        return {
            "date": target_date,
            "total_activities": len(self.get_date_activities(target_date)),
            "apps": apps,
            "hourly_distribution": {r["hour"]: r["cnt"] for r in hour_rows}
        }
    
    def save_daily_report(self, date_str: str, content: str):
        activities_count = len(self.get_date_activities(date_str))
        with self._get_conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO daily_reports (date, raw_activities_count, report_content) "
                "VALUES (?, ?, ?)",
                (date_str, activities_count, content)
            )
    
    def get_daily_report(self, date_str: str) -> Optional[dict]:
        with self._get_conn() as conn:
            row = conn.execute(
                "SELECT * FROM daily_reports WHERE date = ?", (date_str,)
            ).fetchone()
        return dict(row) if row else None
    
    def get_all_reports(self) -> list:
        with self._get_conn() as conn:
            rows = conn.execute(
                "SELECT date, raw_activities_count, created_at FROM daily_reports ORDER BY date DESC"
            ).fetchall()
        return [dict(r) for r in rows]
    
    def get_stats(self) -> dict:
        """获取总体统计"""
        with self._get_conn() as conn:
            days = conn.execute("SELECT COUNT(DISTINCT date) FROM activities").fetchone()[0]
            total = conn.execute("SELECT COUNT(*) FROM activities").fetchone()[0]
            reports = conn.execute("SELECT COUNT(*) FROM daily_reports").fetchone()[0]
        return {"total_days": days, "total_activities": total, "total_reports": reports}


if __name__ == "__main__":
    db = ActivityDB("./data_test/activities.db")
    # 测试
    db.add_activity("2026-06-17T10:30:00", "Code.exe", "main.py - ai周报", "ss.jpg")
    print("Today:", db.get_today_activities())
    print("Summary:", json.dumps(db.get_activity_summary("2026-06-17"), ensure_ascii=False, indent=2))
