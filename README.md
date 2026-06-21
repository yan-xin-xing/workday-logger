# WorkDayLogger 工作日报助手

WorkDayLogger 是一个 Windows 桌面小工具，用于后台记录工作活动，并在下班时生成工作日报。

## 功能

- 后台定时截图
- 记录当前活动窗口标题和应用名
- 本地 SQLite 存储活动数据
- 支持 OpenAI API 生成日报
- 支持无 API Key 的本地统计摘要
- 提供主窗口和系统托盘入口

## 快速运行

```powershell
pip install -r requirements.txt
python main.py
```

也可以直接运行：

```powershell
run.bat
```

## 打包 EXE

```powershell
pyinstaller --clean --noconfirm WorkDayLogger.spec
```

打包后的文件会输出到：

```text
dist/WorkDayLogger.exe
```

## 数据位置

运行数据默认保存在用户目录：

```text
%USERPROFILE%\.workday_logger
```

包括截图、SQLite 数据库和配置文件。默认不会提交到 Git 仓库。

## OpenAI 配置

打开应用设置，填入 OpenAI API Key 后即可生成更完整的 AI 日报。

如果不配置 API Key，应用仍可生成本地统计摘要。
