"""
主程序入口 - 系统托盘GUI + 后台采集 + 日报生成
"""
import os
import sys
import json
import threading
import ctypes
import tkinter as tk
from tkinter import scrolledtext, messagebox, ttk
from datetime import datetime, date
from pathlib import Path

import pystray
from PIL import Image, ImageDraw

from collector import ActivityCollector
from database import ActivityDB
from report import DEFAULT_OLLAMA_URL, DEFAULT_OPENAI_MODEL, ReportGenerator, get_ollama_models


# ====== 配置 ======
APP_NAME = "WorkDayLogger"
APP_DIR = Path(os.path.expanduser("~")) / ".workday_logger"
DATA_DIR = APP_DIR / "data"
DB_PATH = APP_DIR / "activities.db"
CONFIG_PATH = APP_DIR / "config.json"


def ensure_dirs():
    APP_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_config():
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "capture_interval": 60,
        "provider": "ollama",
        "api_key": "",
        "base_url": "",
        "openai_model": DEFAULT_OPENAI_MODEL,
        "ollama_url": DEFAULT_OLLAMA_URL,
        "ollama_model": "",
        "auto_start": True
    }


def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# ====== 托盘图标 ======
def create_tray_icon():
    """创建托盘图标"""
    img = Image.new("RGB", (64, 64), (52, 152, 219))
    draw = ImageDraw.Draw(img)
    draw.rectangle([12, 20, 52, 44], fill="white")
    draw.text((22, 28), "W", fill=(52, 152, 219))
    return img


# ====== 设置窗口 ======
class SettingsWindow:
    """设置窗口"""
    
    def __init__(self, app):
        self.app = app
        self.window = None
    
    def show(self):
        if self.window:
            self.window.deiconify()
            self.window.lift()
            return
        
        self.window = tk.Toplevel(self.app.root)
        self.window.title(f"{APP_NAME} - 设置")
        self.window.geometry("520x620")
        self.window.resizable(False, False)
        self.window.protocol("WM_DELETE_WINDOW", self._on_close)
        
        config = self.app.config
        
        # 生成引擎
        ttk.Label(self.window, text="日报生成引擎:").pack(anchor="w", padx=20, pady=(15, 0))
        self.provider_var = tk.StringVar(value=config.get("provider", "ollama"))
        provider_combo = ttk.Combobox(
            self.window,
            textvariable=self.provider_var,
            values=["ollama", "openai"],
            state="readonly",
            width=20,
        )
        provider_combo.pack(anchor="w", padx=20, pady=(5, 0))
        ttk.Label(self.window, text="推荐使用 ollama，本地模型不上传工作记录", foreground="gray").pack(anchor="w", padx=20)

        # Ollama
        ttk.Label(self.window, text="Ollama 地址:").pack(anchor="w", padx=20, pady=(10, 0))
        self.ollama_url_var = tk.StringVar(value=config.get("ollama_url", DEFAULT_OLLAMA_URL))
        ttk.Entry(self.window, textvariable=self.ollama_url_var, width=50).pack(fill="x", padx=20, pady=(5, 0))

        ollama_model_frame = ttk.Frame(self.window)
        ollama_model_frame.pack(fill="x", padx=20, pady=(10, 0))
        ttk.Label(ollama_model_frame, text="Ollama 模型:").pack(side="left")
        ttk.Button(ollama_model_frame, text="刷新模型", command=self._refresh_ollama_models).pack(side="right")
        self.ollama_model_var = tk.StringVar(value=config.get("ollama_model", ""))
        self.ollama_model_combo = ttk.Combobox(self.window, textvariable=self.ollama_model_var, values=[], width=50)
        self.ollama_model_combo.pack(fill="x", padx=20, pady=(5, 0))

        # OpenAI
        ttk.Label(self.window, text="OpenAI API Key:").pack(anchor="w", padx=20, pady=(10, 0))
        self.api_key_var = tk.StringVar(value=config.get("api_key", ""))
        api_entry = ttk.Entry(self.window, textvariable=self.api_key_var, width=50, show="*")
        api_entry.pack(fill="x", padx=20, pady=(5, 0))
        
        ttk.Label(self.window, text="API Base URL (可选):").pack(anchor="w", padx=20, pady=(10, 0))
        self.base_url_var = tk.StringVar(value=config.get("base_url", ""))
        base_entry = ttk.Entry(self.window, textvariable=self.base_url_var, width=50)
        base_entry.pack(fill="x", padx=20, pady=(5, 0))
        self.openai_model_var = tk.StringVar(value=config.get("openai_model", DEFAULT_OPENAI_MODEL))
        ttk.Label(self.window, text="OpenAI 模型:").pack(anchor="w", padx=20, pady=(10, 0))
        ttk.Entry(self.window, textvariable=self.openai_model_var, width=50).pack(fill="x", padx=20, pady=(5, 0))
        
        # 采集间隔
        ttk.Label(self.window, text="采集间隔 (秒):").pack(anchor="w", padx=20, pady=(15, 0))
        self.interval_var = tk.IntVar(value=config.get("capture_interval", 60))
        interval_frame = ttk.Frame(self.window)
        interval_frame.pack(fill="x", padx=20, pady=(5, 0))
        ttk.Scale(interval_frame, from_=10, to=300, variable=self.interval_var, orient="horizontal").pack(side="left", fill="x", expand=True)
        self.interval_label = ttk.Label(interval_frame, text=f"{self.interval_var.get()}秒")
        self.interval_label.pack(side="right", padx=(10, 0))
        self.interval_var.trace_add("write", lambda *a: self.interval_label.config(text=f"{self.interval_var.get()}秒"))
        
        # 开机自启
        self.auto_start_var = tk.BooleanVar(value=config.get("auto_start", True))
        ttk.Checkbutton(self.window, text="启动时自动开始采集", variable=self.auto_start_var).pack(anchor="w", padx=20, pady=(15, 0))
        
        # 按钮
        btn_frame = ttk.Frame(self.window)
        btn_frame.pack(pady=20)
        ttk.Button(btn_frame, text="保存", command=self._save).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="取消", command=self._on_close).pack(side="left", padx=5)
        self._refresh_ollama_models(silent=True)

    def _refresh_ollama_models(self, silent: bool = False):
        current_model = self.ollama_model_var.get()
        ollama_url = self.ollama_url_var.get().strip() or DEFAULT_OLLAMA_URL

        def _load_models():
            try:
                models = get_ollama_models(ollama_url)
                self.window.after(0, lambda: self._update_ollama_models(models, current_model, silent))
            except Exception as e:
                if not silent:
                    error_message = str(e)
                    self.window.after(0, lambda: messagebox.showwarning("Ollama", f"读取模型失败：{error_message}"))

        threading.Thread(target=_load_models, daemon=True).start()

    def _update_ollama_models(self, models: list[str], current_model: str, silent: bool):
        self.ollama_model_combo["values"] = models
        if current_model:
            self.ollama_model_var.set(current_model)
        elif models:
            self.ollama_model_var.set(models[0])
        elif not silent:
            messagebox.showinfo("Ollama", "没有找到已安装模型，请先运行：ollama pull 模型名")
    
    def _save(self):
        self.app.config["provider"] = self.provider_var.get()
        self.app.config["api_key"] = self.api_key_var.get().strip()
        self.app.config["base_url"] = self.base_url_var.get().strip()
        self.app.config["openai_model"] = self.openai_model_var.get().strip() or DEFAULT_OPENAI_MODEL
        self.app.config["ollama_url"] = self.ollama_url_var.get().strip() or DEFAULT_OLLAMA_URL
        self.app.config["ollama_model"] = self.ollama_model_var.get().strip()
        self.app.config["capture_interval"] = self.interval_var.get()
        self.app.config["auto_start"] = self.auto_start_var.get()
        save_config(self.app.config)
        
        # 更新采集间隔
        if self.app.collector:
            self.app.collector.capture_interval = self.interval_var.get()
        
        messagebox.showinfo("设置", "设置已保存！")
        self._on_close()
    
    def _on_close(self):
        if self.window:
            self.window.withdraw()


# ====== 日报窗口 ======
class ReportWindow:
    """日报查看窗口"""
    
    def __init__(self, app):
        self.app = app
        self.window = None
    
    def show(self, report_content: str = None):
        if self.window:
            self.window.destroy()
        
        self.window = tk.Toplevel(self.app.root)
        self.window.title(f"{APP_NAME} - 日报")
        self.window.geometry("600x500")
        self.window.resizable(True, True)
        
        # 日期选择
        top_frame = ttk.Frame(self.window)
        top_frame.pack(fill="x", padx=10, pady=5)
        
        ttk.Label(top_frame, text="日期:").pack(side="left")
        today = date.today().isoformat()
        self.date_var = tk.StringVar(value=today)
        date_entry = ttk.Entry(top_frame, textvariable=self.date_var, width=12)
        date_entry.pack(side="left", padx=5)
        
        ttk.Button(top_frame, text="查看", command=self._load_report).pack(side="left", padx=5)
        self.generate_button = ttk.Button(top_frame, text="生成今日日报", command=self._generate_today)
        self.generate_button.pack(side="left", padx=5)
        
        stats = self.app.db.get_stats()
        ttk.Label(top_frame, text=f"共 {stats['total_days']} 天 | {stats['total_activities']} 条记录", foreground="gray").pack(side="right")
        
        # 日报内容
        self.text_area = scrolledtext.ScrolledText(self.window, wrap=tk.WORD, font=("Microsoft YaHei", 10))
        self.text_area.pack(fill="both", expand=True, padx=10, pady=5)
        
        # 如果有传入内容直接显示
        if report_content:
            self.text_area.insert("1.0", report_content)
        else:
            self._load_report()
    
    def _load_report(self):
        target_date = self.date_var.get()
        report = self.app.db.get_daily_report(target_date)
        
        self.text_area.delete("1.0", tk.END)
        
        if report and report["report_content"]:
            self.text_area.insert("1.0", report["report_content"])
        else:
            summary = self.app.db.get_activity_summary(target_date)
            if summary["total_activities"] > 0:
                self.text_area.insert("1.0", f"📊 {target_date} 共记录 {summary['total_activities']} 条活动\n\n点击「生成今日日报」按钮生成 AI 日报。")
            else:
                self.text_area.insert("1.0", f"📭 {target_date} 暂无活动记录。")
    
    def _generate_today(self):
        target_date = self.date_var.get()
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", "⏳ 正在生成日报，请稍候...\n\n如果 AI 服务网络较慢，最多等待约 20 秒，之后会自动生成本地统计摘要。")
        self.generate_button.config(state="disabled")
        self.window.update()
        
        def _do_generate():
            try:
                summary = self.app.db.get_activity_summary(target_date)
                gen = ReportGenerator(
                    api_key=self.app.config.get("api_key"),
                    base_url=self.app.config.get("base_url"),
                    provider=self.app.config.get("provider", "ollama"),
                    openai_model=self.app.config.get("openai_model", DEFAULT_OPENAI_MODEL),
                    ollama_url=self.app.config.get("ollama_url", DEFAULT_OLLAMA_URL),
                    ollama_model=self.app.config.get("ollama_model", ""),
                    timeout=20.0,
                )
                report = gen.generate_daily_report(summary)
                
                self.app.db.save_daily_report(target_date, report)
                
                # 回主线程更新
                self.window.after(0, lambda: self._update_report(report))
            except Exception as e:
                self.window.after(0, lambda: self._update_report(f"❌ 日报生成失败：{e}"))
        
        threading.Thread(target=_do_generate, daemon=True).start()
    
    def _update_report(self, report):
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", report)
        self.generate_button.config(state="normal")


# ====== 主应用 ======
class WorkDayLoggerApp:
    """主应用程序"""
    
    def __init__(self):
        ensure_dirs()
        self.config = load_config()
        self.db = ActivityDB(str(DB_PATH))
        self.collector: ActivityCollector = None
        self.tray_icon = None
        self.root = None
        self.status_var = None
        self.stats_var = None
        self.settings_window = None
        self.report_window = None
        
        # 设置环境变量
        if self.config.get("api_key"):
            os.environ["OPENAI_API_KEY"] = self.config["api_key"]
        if self.config.get("base_url"):
            os.environ["OPENAI_BASE_URL"] = self.config["base_url"]
    
    def start_collector(self):
        if self.collector and self.collector.is_running:
            return
        
        self.collector = ActivityCollector(
            data_dir=str(DATA_DIR),
            capture_interval=self.config.get("capture_interval", 60)
        )
        
        # 钩子：采集到活动后存入数据库
        original_log = self.collector._log_activity
        
        def db_log(activity):
            original_log(activity)
            try:
                self.db.add_activity(
                    timestamp=activity["timestamp"],
                    app_name=activity["window"]["app"],
                    window_title=activity["window"]["title"],
                    screenshot_path=activity["screenshot"]
                )
            except Exception as e:
                print(f"[DB Error] {e}")
        
        self.collector._log_activity = db_log
        self.collector.start()
        self._refresh_dashboard()
    
    def stop_collector(self):
        if self.collector:
            self.collector.stop()
        self._refresh_dashboard()

    def toggle_collector(self):
        if self.collector and self.collector.is_running:
            self.stop_collector()
        else:
            self.start_collector()
        if self.tray_icon:
            self.tray_icon.update_menu()

    def show_main_window(self):
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def hide_main_window(self):
        self.root.withdraw()

    def show_report(self):
        self.report_window = ReportWindow(self)
        self.report_window.show()

    def show_settings(self):
        self.settings_window = SettingsWindow(self)
        self.settings_window.show()

    def _refresh_dashboard(self):
        if not self.root or not self.status_var:
            return
        running = bool(self.collector and self.collector.is_running)
        self.status_var.set("正在记录工作" if running else "记录已暂停")
        stats = self.db.get_stats()
        self.stats_var.set(
            f"已记录 {stats['total_days']} 天 · {stats['total_activities']} 条活动 · {stats['total_reports']} 份日报"
        )

    def _schedule_refresh(self):
        self._refresh_dashboard()
        self.root.after(3000, self._schedule_refresh)

    def _create_main_window(self):
        self.root = tk.Tk()
        self.root.title("WorkDayLogger 工作日报助手")
        self.root.geometry("520x330")
        self.root.resizable(False, False)
        self.root.protocol("WM_DELETE_WINDOW", self.hide_main_window)

        container = ttk.Frame(self.root, padding=28)
        container.pack(fill="both", expand=True)
        ttk.Label(container, text="工作日报助手", font=("Microsoft YaHei", 20, "bold")).pack(anchor="w")
        ttk.Label(container, text="后台记录工作轨迹，下班后一键生成日报", foreground="gray").pack(anchor="w", pady=(4, 24))

        self.status_var = tk.StringVar()
        self.stats_var = tk.StringVar()
        ttk.Label(container, textvariable=self.status_var, font=("Microsoft YaHei", 13)).pack(anchor="w")
        ttk.Label(container, textvariable=self.stats_var, foreground="gray").pack(anchor="w", pady=(5, 24))

        buttons = ttk.Frame(container)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="开始 / 暂停记录", command=self.toggle_collector).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="查看并生成日报", command=self.show_report).pack(side="left", padx=8)
        ttk.Button(buttons, text="设置", command=self.show_settings).pack(side="left", padx=8)

        ttk.Label(container, text="关闭窗口后程序仍会在系统托盘运行", foreground="gray").pack(anchor="w", pady=(28, 0))
    
    def _on_tray_toggle(self, icon, item):
        """切换采集状态"""
        self.root.after(0, self.toggle_collector)
    
    def _on_tray_status_text(self, icon):
        """获取托盘菜单中「状态」文本"""
        if self.collector and self.collector.is_running:
            return "🟢 采集运行中"
        return "🔴 采集已停止"
    
    def _on_show_report(self, icon, item):
        self.root.after(0, self.show_report)
    
    def _on_show_settings(self, icon, item):
        self.root.after(0, self.show_settings)

    def _on_show_main(self, icon, item):
        self.root.after(0, self.show_main_window)
    
    def _on_quit(self, icon, item):
        self.root.after(0, self.quit)

    def quit(self):
        self.stop_collector()
        if self.tray_icon:
            self.tray_icon.stop()
        self.root.destroy()
    
    def _create_menu(self):
        """动态创建托盘菜单"""
        status_text = self._on_tray_status_text(self.tray_icon)
        
        def toggle_text(icon):
            return "⏹ 停止采集" if (self.collector and self.collector.is_running) else "▶ 开始采集"
        
        return pystray.Menu(
            pystray.MenuItem(status_text, None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("打开主界面", self._on_show_main, default=True),
            pystray.MenuItem(toggle_text, self._on_tray_toggle),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("📋 查看日报", self._on_show_report),
            pystray.MenuItem("⚙ 设置", self._on_show_settings),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("❌ 退出", self._on_quit),
        )
    
    def run(self):
        """启动应用"""
        self._create_main_window()

        # 自动开始采集
        if self.config.get("auto_start", True):
            self.start_collector()
        
        icon_image = create_tray_icon()
        self.tray_icon = pystray.Icon(
            APP_NAME,
            icon_image,
            APP_NAME,
            menu=self._create_menu()
        )
        
        threading.Thread(target=self.tray_icon.run, daemon=True).start()
        self._schedule_refresh()
        self.root.mainloop()


def main():
    mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\WorkDayLogger.SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:
        ctypes.windll.user32.MessageBoxW(0, "工作日报助手已经在运行，请查看桌面窗口或系统托盘。", "WorkDayLogger", 0x40)
        ctypes.windll.kernel32.CloseHandle(mutex)
        return
    app = WorkDayLoggerApp()
    try:
        app.run()
    finally:
        ctypes.windll.kernel32.CloseHandle(mutex)


if __name__ == "__main__":
    main()
