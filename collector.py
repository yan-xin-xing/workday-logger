"""
数据采集模块 - 定时截屏 + 活动窗口标题 + 输入活跃度检测
"""
import time
import threading
import os
import json
from datetime import datetime
from pathlib import Path
import io

try:
    import win32gui
    import win32process
    import win32api
    HAS_WIN32 = True
except ImportError:
    HAS_WIN32 = False

from PIL import ImageGrab


class ActivityCollector:
    """后台工作活动采集器"""
    
    def __init__(self, data_dir: str, capture_interval: int = 60):
        self.data_dir = Path(data_dir)
        self.screenshots_dir = self.data_dir / "screenshots"
        self.screenshots_dir.mkdir(parents=True, exist_ok=True)
        
        self.capture_interval = capture_interval  # 秒
        self._running = False
        self._thread = None
        self._last_input_count = 0
        self._today = datetime.now().strftime("%Y-%m-%d")
        
        # 当天活动日志文件
        self._log_file = self.data_dir / f"activity_{self._today}.jsonl"

    def _refresh_today(self):
        today = datetime.now().strftime("%Y-%m-%d")
        if today != self._today:
            self._today = today
            self._log_file = self.data_dir / f"activity_{self._today}.jsonl"
        
    def _get_active_window_info(self) -> dict:
        """获取当前活动窗口信息"""
        if not HAS_WIN32:
            return {"app": "unknown", "title": "unknown"}
        try:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                handle = win32api.OpenProcess(0x0400 | 0x0010, False, pid)
                exe_path = win32process.GetModuleFileNameEx(handle, 0)
                win32api.CloseHandle(handle)
                app_name = Path(exe_path).name
            except:
                app_name = "unknown"
            return {"app": app_name, "title": title, "pid": pid}
        except:
            return {"app": "unknown", "title": "unknown"}
    
    def _capture_screenshot(self) -> str:
        """截屏并保存，返回文件路径"""
        self._refresh_today()
        timestamp = datetime.now().strftime("%H%M%S")
        filename = f"ss_{self._today}_{timestamp}.jpg"
        filepath = self.screenshots_dir / filename
        
        img = ImageGrab.grab()
        # 压缩保存以减少存储空间
        img = img.convert("RGB")
        img.save(filepath, "JPEG", quality=60)
        
        return str(filepath)
    
    def _log_activity(self, activity: dict):
        """追加写入活动日志"""
        self._refresh_today()
        with open(self._log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(activity, ensure_ascii=False) + "\n")
    
    def _capture_loop(self):
        """后台采集循环"""
        while self._running:
            try:
                window_info = self._get_active_window_info()
                
                # 每 capture_interval 秒截一次屏
                screenshot_path = self._capture_screenshot()
                
                activity = {
                    "timestamp": datetime.now().isoformat(),
                    "window": window_info,
                    "screenshot": screenshot_path,
                }
                
                self._log_activity(activity)
                
                # 等待下一次采集
                elapsed = 0
                while elapsed < self.capture_interval and self._running:
                    time.sleep(1)
                    elapsed += 1
                    
            except Exception as e:
                print(f"[Collector Error] {e}")
                time.sleep(5)
    
    def start(self):
        """启动后台采集"""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()
        print(f"[Collector] 开始采集，间隔 {self.capture_interval}s")
    
    def stop(self):
        """停止采集"""
        self._running = False
        if self._thread:
            self._thread.join(timeout=5)
        print("[Collector] 已停止")
    
    @property
    def is_running(self):
        return self._running
    
    @property
    def log_file(self):
        return self._log_file


if __name__ == "__main__":
    # 简单测试
    collector = ActivityCollector(data_dir="./data_test", capture_interval=5)
    collector.start()
    try:
        time.sleep(12)
    finally:
        collector.stop()
    print(f"日志文件: {collector.log_file}")

