"""
AI 日报生成模块 - 调用 OpenAI API 生成工作日报
"""
import os
import json
import urllib.error
import urllib.request
from typing import Optional
from openai import OpenAI, APIConnectionError, APIStatusError, APITimeoutError


DEFAULT_API_TIMEOUT = 20.0
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"


DAILY_REPORT_PROMPT = """你是一个专业的工作日报生成助手。请根据以下用户一天的工作活动记录，生成一份结构清晰、专业的工作日报。

要求：
1. 根据活动记录中不同应用的使用时间，推断用户做了哪些工作
2. 用具体的事项描述（而非笼统的"使用了某软件"）
3. 格式采用：
   **今日工作总结**
   一句话概括...
   
   **主要工作事项**
   1. 【事项标题】简要描述
   2. ...
   
   **时间分布**
   - 上午：xxx
   - 下午：xxx

如果活动记录过少，请诚实说明"今日记录较少，建议检查采集设置"。

活动记录如下：
{activity_data}

请生成日报："""


class ReportGenerator:
    """日报生成器"""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        provider: str = "openai",
        openai_model: str = DEFAULT_OPENAI_MODEL,
        ollama_url: str = DEFAULT_OLLAMA_URL,
        ollama_model: str = "",
        timeout: float = DEFAULT_API_TIMEOUT,
    ):
        self.provider = (provider or "openai").lower()
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        self.openai_model = openai_model or DEFAULT_OPENAI_MODEL
        self.ollama_url = (ollama_url or DEFAULT_OLLAMA_URL).rstrip("/")
        self.ollama_model = ollama_model
        self.timeout = timeout
        self.client = None
        
        if self.api_key:
            kwargs = {"api_key": self.api_key, "timeout": self.timeout, "max_retries": 1}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            
            self.client = OpenAI(**kwargs)
    
    def generate_daily_report(self, activity_summary: dict) -> str:
        """基于活动摘要生成日报"""
        if self.provider == "ollama":
            return self._generate_daily_report_with_ollama(activity_summary)

        if not self.api_key:
            return self._generate_fallback_report(activity_summary)
        
        # 格式化活动数据
        activity_text = self._format_activity_for_prompt(activity_summary)
        
        try:
            response = self.client.chat.completions.create(
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": "你是一个专业的工作日报生成助手。"},
                    {"role": "user", "content": DAILY_REPORT_PROMPT.format(activity_data=activity_text)}
                ],
                temperature=0.7,
                max_tokens=1500,
                timeout=self.timeout,
            )
            return response.choices[0].message.content
        except APITimeoutError:
            return self._generate_fallback_report(activity_summary, "AI 请求超时，已自动切换为本地统计摘要。")
        except APIConnectionError as e:
            return self._generate_fallback_report(activity_summary, f"无法连接 AI 服务，已自动切换为本地统计摘要。原因：{e}")
        except APIStatusError as e:
            return self._generate_fallback_report(
                activity_summary,
                f"AI 服务返回错误 {e.status_code}，已自动切换为本地统计摘要。原因：{e.message}",
            )
        except Exception as e:
            print(f"[AI Error] {e}")
            return self._generate_fallback_report(activity_summary, f"AI 生成失败，已自动切换为本地统计摘要。原因：{e}")

    def _generate_daily_report_with_ollama(self, activity_summary: dict) -> str:
        """基于 Ollama 本地模型生成日报"""
        if not self.ollama_model:
            return self._generate_fallback_report(activity_summary, "未选择 Ollama 模型，已自动切换为本地统计摘要。")

        activity_text = self._format_activity_for_prompt(activity_summary)
        prompt = DAILY_REPORT_PROMPT.format(activity_data=activity_text)
        try:
            return self._ollama_chat(
                [
                    {"role": "system", "content": "你是一个专业的工作日报生成助手。"},
                    {"role": "user", "content": prompt},
                ]
            )
        except TimeoutError:
            return self._generate_fallback_report(activity_summary, "Ollama 本地模型响应超时，已自动切换为本地统计摘要。")
        except Exception as e:
            return self._generate_fallback_report(activity_summary, f"Ollama 生成失败，已自动切换为本地统计摘要。原因：{e}")

    def _ollama_chat(self, messages: list[dict]) -> str:
        payload = {
            "model": self.ollama_model,
            "messages": messages,
            "stream": False,
        }
        data = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            f"{self.ollama_url}/api/chat",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as e:
            raise RuntimeError(f"无法连接 Ollama：{e.reason}") from e

        message = body.get("message", {})
        content = message.get("content", "").strip()
        if not content:
            raise RuntimeError("Ollama 没有返回正文，请检查模型是否可用。")
        return content
    
    def _format_activity_for_prompt(self, summary: dict) -> str:
        """将活动摘要格式化为适合prompt的文本"""
        lines = [f"日期: {summary['date']}"]
        lines.append(f"总活动记录数: {summary['total_activities']}")
        lines.append("")
        
        # 按应用
        for app, info in sorted(summary["apps"].items(), key=lambda x: -x[1]["total_snapshots"]):
            lines.append(f"应用: {app} (记录数: {info['total_snapshots']})")
            for w in info["windows"][:5]:  # 最多5个窗口
                title = w["title"] if w["title"] else "(无标题)"
                lines.append(f"  - 窗口: {title}")
                lines.append(f"    时间: {w['first_seen'][:16]} ~ {w['last_seen'][:16]}")
            lines.append("")
        
        # 小时分布
        lines.append("每小时活跃度:")
        for h, cnt in sorted(summary["hourly_distribution"].items()):
            bar = "█" * min(cnt, 20)
            lines.append(f"  {h:02d}:00 [{cnt:3d}] {bar}")
        
        return "\n".join(lines)
    
    def _generate_fallback_report(self, summary: dict, reason: Optional[str] = None) -> str:
        """无API时的本地统计报告"""
        lines = ["**今日工作总结**"]
        
        total = summary["total_activities"]
        if total == 0:
            lines.append("今日暂无活动记录。")
            return "\n\n".join(lines)
        
        lines.append(f"今日共记录 {total} 条活动快照。")
        lines.append("")
        lines.append("**主要工作事项**")
        
        for app, info in sorted(summary["apps"].items(), key=lambda x: -x[1]["total_snapshots"])[:10]:
            windows = info["windows"]
            main_title = windows[0]["title"] if windows else "(无标题)"
            lines.append(f"1. 【{app}】{main_title} - 约 {info['total_snapshots']} 次记录")
        
        lines.append("")
        lines.append("**时间分布**")
        active_hours = [f"{h}:00" for h, c in summary["hourly_distribution"].items() if c > 0]
        if active_hours:
            lines.append(f"活跃时段: {', '.join(sorted(active_hours))}")
        
        lines.append("")
        if reason:
            lines.append(f"> ⚠️ {reason}")
        elif not self.api_key:
            lines.append("> ⚠️ 未配置 OpenAI API Key，以上为本地统计摘要。配置 API Key 后可获得 AI 生成的详细日报。")
        else:
            lines.append("> ⚠️ AI 生成不可用，以上为本地统计摘要。")
        
        return "\n".join(lines)
    
    def generate_weekly_report(self, daily_summaries: list) -> str:
        """生成周报"""
        if self.provider == "ollama":
            if not self.ollama_model:
                return "需要先选择 Ollama 模型以生成周报。"
            week_text = "\n\n".join([
                f"=== {d['date']} ===\n{d['report'][:500]}"
                for d in daily_summaries
            ])
            try:
                return self._ollama_chat(
                    [
                        {"role": "system", "content": "你是周报生成助手，请根据每日日报生成一份简练的周报。"},
                        {"role": "user", "content": f"请根据以下日报内容生成一份周报：\n\n{week_text}"},
                    ]
                )
            except Exception as e:
                return f"周报生成失败: {e}"

        if not self.api_key:
            return "需要配置 OpenAI API Key 以生成周报。"
        
        week_text = "\n\n".join([
            f"=== {d['date']} ===\n{d['report'][:500]}"
            for d in daily_summaries
        ])
        
        try:
            response = self.client.chat.completions.create(
                model=self.openai_model,
                messages=[
                    {"role": "system", "content": "你是周报生成助手，请根据每日日报生成一份简练的周报。"},
                    {"role": "user", "content": f"请根据以下日报内容生成一份周报：\n\n{week_text}"}
                ],
                temperature=0.7,
                max_tokens=2000,
                timeout=self.timeout,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"周报生成失败: {e}"


def get_ollama_models(ollama_url: str = DEFAULT_OLLAMA_URL, timeout: float = 5.0) -> list[str]:
    """读取本机 Ollama 已安装模型列表"""
    url = (ollama_url or DEFAULT_OLLAMA_URL).rstrip("/")
    request = urllib.request.Request(f"{url}/api/tags", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as e:
        raise RuntimeError(f"无法连接 Ollama：{e.reason}") from e

    return sorted(model.get("name", "") for model in body.get("models", []) if model.get("name"))


if __name__ == "__main__":
    gen = ReportGenerator()
    test_summary = {
        "date": "2026-06-17",
        "total_activities": 100,
        "apps": {
            "Code.exe": {"total_snapshots": 50, "windows": [{"title": "main.py - ai周报", "first_seen": "09:00", "last_seen": "12:00"}]},
            "chrome.exe": {"total_snapshots": 30, "windows": [{"title": "GitHub", "first_seen": "13:00", "last_seen": "15:00"}]},
        },
        "hourly_distribution": {9: 10, 10: 15, 11: 20, 13: 10, 14: 20, 15: 15}
    }
    print(gen.generate_daily_report(test_summary))
