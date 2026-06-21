import os, sys, json, time, tempfile
sys.path.insert(0, r"C:\Users\Fzw\Desktop\ai周报\workday_logger")
from collector import ActivityCollector

tmpdir = os.path.join(tempfile.gettempdir(), "wdl_test_collector")
print(f"临时目录: {tmpdir}")

collector = ActivityCollector(data_dir=tmpdir, capture_interval=3)
collector.start()
print(f"采集状态: {collector.is_running}")
print("等待 5 秒采集...")
time.sleep(5)
collector.stop()

log_file = collector.log_file
print(f"日志文件: {log_file}")
if os.path.exists(log_file):
    with open(log_file, "r", encoding="utf-8") as f:
        lines = f.readlines()
    print(f"采集了 {len(lines)} 条记录")
    for line in lines[:2]:
        data = json.loads(line)
        ts = data["timestamp"][:19]
        app = data["window"]["app"]
        title = data["window"]["title"]
        ss = os.path.basename(data.get("screenshot", ""))
        print(f"  - {ts} | app={app} | title={title} | ss={ss}")
else:
    print("ERROR: 日志文件不存在!")

ss_dir = os.path.join(tmpdir, "screenshots")
if os.path.exists(ss_dir):
    ss_files = os.listdir(ss_dir)
    print(f"截图文件: {len(ss_files)} 个")
    for sf in ss_files[:2]:
        fpath = os.path.join(ss_dir, sf)
        print(f"  - {sf} ({os.path.getsize(fpath)} bytes)")
else:
    print("ERROR: 截图目录不存在!")
print("DONE")
