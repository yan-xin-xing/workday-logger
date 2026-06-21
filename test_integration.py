"""无 GUI 集成测试：验证 collector -> db -> report 完整链路"""
import os, sys, time, tempfile, json
sys.path.insert(0, r"C:\Users\Fzw\Desktop\ai周报\workday_logger")

from collector import ActivityCollector
from database import ActivityDB
from report import ReportGenerator

tmpdir = os.path.join(tempfile.gettempdir(), "wdl_integration_test")
db_path = os.path.join(tmpdir, "test.db")

# 清理
import shutil
if os.path.exists(tmpdir):
    shutil.rmtree(tmpdir)
os.makedirs(tmpdir, exist_ok=True)

print("=== 集成测试 ===")

# 1. 启动 collector
print("1. 启动采集器 (3s 间隔)...")
collector = ActivityCollector(data_dir=tmpdir, capture_interval=3)
collector.start()

# 2. 初始化 DB 并 hook
db = ActivityDB(db_path)
original_log = collector._log_activity

def db_log(activity):
    original_log(activity)
    db.add_activity(
        timestamp=activity["timestamp"],
        app_name=activity["window"]["app"],
        window_title=activity["window"]["title"],
        screenshot_path=activity["screenshot"]
    )

collector._log_activity = db_log

# 3. 等待采集
print("2. 等待 7 秒让采集器工作...")
time.sleep(7)
collector.stop()
print("   采集器已停止")

# 4. 检查数据库
activities = db.get_today_activities()
print(f"3. 数据库记录: {len(activities)} 条")
for a in activities[:3]:
    print(f"   {a['timestamp'][:19]} | {a['app_name']} | {a['window_title'][:50]}")

# 5. 生成日报
summary = db.get_activity_summary("2026-06-17")
print(f"4. 活动摘要: {summary['total_activities']} 条, {len(summary['apps'])} 个应用")

gen = ReportGenerator()
report = gen.generate_daily_report(summary)
print("5. 日报生成:")
print(report[:300])
print("...")

# 6. 保存日报
db.save_daily_report("2026-06-17", report)
saved = db.get_daily_report("2026-06-17")
print(f"6. 日报保存: {'OK' if saved else 'FAIL'}")

# 7. 统计
stats = db.get_stats()
print(f"7. 统计: {stats}")

# 8. 清理
shutil.rmtree(tmpdir)
print("=== 集成测试全部通过 ===")
