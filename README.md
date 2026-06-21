# WorkDayLogger 工作日报助手

WorkDayLogger 是一个 Windows 桌面小工具，用于后台记录工作活动，并在下班时生成工作日报。

## 功能

- 后台定时截图
- 记录当前活动窗口标题和应用名
- 本地 SQLite 存储活动数据
- 支持 Ollama 本地模型生成日报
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

## Ollama 本地模型

推荐使用 Ollama，本地生成日报，不上传工作记录。

1. 安装并启动 Ollama
2. 拉取一个模型，例如：

```powershell
ollama pull qwen2.5:7b
```

3. 打开应用设置
4. 选择生成引擎 `ollama`
5. 点击“刷新模型”
6. 选择模型后保存

默认 Ollama 地址：

```text
http://127.0.0.1:11434
```

## OpenAI 配置

打开应用设置，填入 OpenAI API Key 后即可生成更完整的 AI 日报。

如果不配置 API Key，应用仍可生成本地统计摘要。
