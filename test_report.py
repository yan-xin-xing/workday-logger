import os, sys, json
sys.path.insert(0, r"C:\Users\Fzw\Desktop\ai周报\workday_logger")
from report import ReportGenerator

# 测试 1: fallback 模式（无 API Key）
print("=" * 40)
print("测试 1: Fallback 模式（无 API Key）")
gen = ReportGenerator()
summary = {
    "date": "2026-06-17",
    "total_activities": 45,
    "apps": {
        "Code.exe": {"total_snapshots": 25, "windows": [
            {"title": "main.py - workday_logger", "first_seen": "2026-06-17T09:00:00", "last_seen": "2026-06-17T12:00:00"},
            {"title": "database.py - workday_logger", "first_seen": "2026-06-17T10:00:00", "last_seen": "2026-06-17T11:00:00"}
        ]},
        "chrome.exe": {"total_snapshots": 15, "windows": [
            {"title": "GitHub - Pull Request #42", "first_seen": "2026-06-17T13:00:00", "last_seen": "2026-06-17T15:00:00"},
            {"title": "Stack Overflow", "first_seen": "2026-06-17T14:00:00", "last_seen": "2026-06-17T14:30:00"}
        ]},
        "wechat.exe": {"total_snapshots": 5, "windows": [
            {"title": "产品讨论群", "first_seen": "2026-06-17T09:30:00", "last_seen": "2026-06-17T10:30:00"}
        ]}
    },
    "hourly_distribution": {9: 8, 10: 12, 11: 5, 13: 5, 14: 10, 15: 5}
}
report = gen.generate_daily_report(summary)
print(report)

# 测试 2: 空数据
print("=" * 40)
print("测试 2: 空数据")
empty_summary = {
    "date": "2026-06-17",
    "total_activities": 0,
    "apps": {},
    "hourly_distribution": {}
}
empty_report = gen.generate_daily_report(empty_summary)
print(empty_report)

# 测试 3: 格式化函数
print("=" * 40)
print("测试 3: 活动格式化")
formatted = gen._format_activity_for_prompt(summary)
print(f"格式化输出长度: {len(formatted)} 字符")
print(formatted[:400])

# 测试 4: 周报（无 API Key）
print("=" * 40)
print("测试 4: 周报生成（无 API Key）")
weekly = gen.generate_weekly_report([{"date": "2026-06-17", "report": "test"}])
print(weekly)

print("=" * 40)
print("ALL REPORT TESTS PASSED")
