# WorkDayLogger 工作日报助手

WorkDayLogger 是一个 Windows 桌面小工具，用于后台记录工作活动，并在下班时生成工作日报。

现在支持使用 **Ollama 本地模型**生成总结，工作记录不会上传到云端，更适合日常办公和隐私敏感场景。

## 效果图

![Ollama 本地模型生成日报效果](assets/ollama-report-demo.png)

## 功能

- 后台定时截图
- 记录当前活动窗口标题和应用名
- 本地 SQLite 存储活动数据
- 支持 Ollama 本地模型生成日报
- 支持 OpenAI API 生成日报
- 支持无模型/无 API Key 时的本地统计摘要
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

## Ollama 本地模型

推荐使用 Ollama，本地生成日报，不上传工作记录。

1. 安装并启动 Ollama。
2. 拉取一个模型，例如：

```powershell
ollama pull qwen2.5:7b
```

3. 打开 WorkDayLogger 设置。
4. 日报生成引擎选择 `ollama`。
5. Ollama 地址保持默认：`http://127.0.0.1:11434`。
6. 点击“刷新模型”。
7. 选择模型后保存。
8. 点击“生成今日日报”。

如果 Ollama 没有启动、模型未选择或请求超时，程序会自动回退为本地统计摘要，不会卡死。

## OpenAI 配置

如果你想使用 OpenAI，也可以在设置里将日报生成引擎切换为 `openai`，然后填写：

- OpenAI API Key
- API Base URL，可选
- OpenAI 模型名，默认 `gpt-4o-mini`

## 数据位置

运行数据默认保存在用户目录：

```text
%USERPROFILE%\.workday_logger
```

包括截图、SQLite 数据库和配置文件。默认不会提交到 Git 仓库。

## 打包 EXE

```powershell
pyinstaller --clean --noconfirm WorkDayLogger.spec
```

打包后的文件会输出到：

```text
dist/WorkDayLogger.exe
```
