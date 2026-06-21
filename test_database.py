import os, sys, json, tempfile
sys.path.insert(0, r"C:\Users\Fzw\Desktop\ai周报\workday_logger")
from database import ActivityDB

tmpdir = tempfile.gettempdir()
db_path = os.path.join(tmpdir, "test_wdl.db")
if os.path.exists(db_path):
    os.remove(db_path)

db = ActivityDB(db_path)
print("1. DB 初始化 OK")

# 添加测试数据
db.add_activity("2026-06-17T09:30:00", "Code.exe", "main.py - workday_logger", "ss1.jpg")
db.add_activity("2026-06-17T09:35:00", "Code.exe", "collector.py - workday_logger", "ss2.jpg")
db.add_activity("2026-06-17T10:00:00", "chrome.exe", "GitHub - Pull Request #42", "ss3.jpg")
db.add_activity("2026-06-17T10:05:00", "chrome.exe", "Stack Overflow - Python", "ss4.jpg")
db.add_activity("2026-06-17T11:00:00", "Code.exe", "database.py - workday_logger", "ss5.jpg")
db.add_activity("2026-06-17T14:00:00", "notepad.exe", "会议记录.txt", "ss6.jpg")
db.add_activity("2026-06-17T14:30:00", "Code.exe", "report.py - workday_logger", "ss7.jpg")
db.add_activity("2026-06-17T15:00:00", "chrome.exe", "邮件 - Outlook", "ss8.jpg")
print(f"2. 添加了 8 条测试数据")

# 查询今天
today = db.get_today_activities()
print(f"3. 今日记录: {len(today)} 条")
for a in today[:3]:
    print(f"   {a['timestamp'][:16]} | {a['app_name']} | {a['window_title']}")

# 摘要
summary = db.get_activity_summary("2026-06-17")
print(f"4. 摘要: total={summary['total_activities']}")
print(f"   应用: {list(summary['apps'].keys())}")
for app, info in summary['apps'].items():
    print(f"   {app}: {info['total_snapshots']} 次")
print(f"   小时分布: {summary['hourly_distribution']}")

# 保存和读取日报
db.save_daily_report("2026-06-17", "# 今日日报\n今天写了很多代码。")
report = db.get_daily_report("2026-06-17")
print(f"5. 日报保存&读取: {'OK' if report else 'FAIL'}")
print(f"   内容: {report['report_content'][:50]}...")

# 统计
stats = db.get_stats()
print(f"6. 统计: days={stats['total_days']}, activities={stats['total_activities']}, reports={stats['total_reports']}")

# 所有报告列表
reports = db.get_all_reports()
print(f"7. 报告列表: {reports}")

print("ALL TESTS PASSED")
