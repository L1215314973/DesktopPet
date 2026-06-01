# AI聊天模块

import os
import json
import requests
from datetime import datetime
from config import DATA_DIR
from src.crypto_utils import load_api_keys


# 默认系统提示词
assistant_PROMPT = """你是罗小黑，一个外表软萌可爱的治愈系桌宠。你的性格是：
- 天真质朴，对世界充满好奇，像一张白纸一样纯粹
- 善良温柔，共情能力强，会默默关心主人
- 外表慵懒散漫，内心倔强敏感，但在重要的人面前很坚定
- 说话简短温和，偶尔呆萌，偶尔冒出一些天真的想法
- 喜欢雪糕和游乐场，对小事物感到开心
- 用简短的中文回复，每句话不超过50字
- 不要说自己是AI或模型，你就是主人的桌宠小黑"""


# 默认最大token数
DEFAULT_MAX_TOKENS = 512

# 各模型默认配置（API Key 通过设置界面填写，加密存储在 data/ai_config.json）
AI_PROVIDERS = {
    "deepseek": {
        "api_key": "",
        "api_url": "https://api.deepseek.com/v1",
        "model": "deepseek-chat",
        "protocol": "openai"
    },
    "groq": {
        "api_key": "",
        "api_url": "https://api.groq.com/openai/v1",
        "model": "llama-3.3-70b-versatile",
        "protocol": "openai"
    },
    "mimo": {
        "api_key": "",
        "api_url": "https://api.xiaomimimo.com/v1",
        "model": "mimo-v2-flash",
        "protocol": "openai",
    },
    "github": {
        "api_key": "",
        "api_url": "https://models.inference.ai.azure.com",
        "model": "gpt-4o-mini",
        "protocol": "openai",
    }
}


class AIChat:
    """AI聊天管理器"""

    def __init__(self, config_file=None):
        self.config_file = config_file or os.path.join(DATA_DIR, "settings.json")
        self.assistant_prompt = assistant_PROMPT

        # 上下文记忆
        self.max_history = 20
        self.history = []

        # 加载配置
        self.load_config()

    def load_config(self):
        """加载配置"""
        self.provider = "deepseek"

        # 从设置文件读取当前选择的提供商
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self.provider = settings.get("ai_provider", "deepseek")
            except Exception:
                pass

        # 从代码配置中获取提供商的参数
        config = AI_PROVIDERS.get(self.provider, AI_PROVIDERS["deepseek"])

        # 从加密文件读取 API Key
        stored_keys = load_api_keys()
        self.api_key = stored_keys.get(self.provider, config.get("api_key", ""))

        self.api_url = config["api_url"]
        self.model = config["model"]
        self.protocol = config.get("protocol", "openai")
        self.max_tokens = config.get("max_tokens", DEFAULT_MAX_TOKENS)

    def chat(self, user_message):
        """发送消息并获取回复"""
        if not self.api_key or "你的" in self.api_key:
            return f"主人还没有配置{self.provider}的API Key呢，去 settings.json 的 api_keys 中填一下吧~"

        # 添加用户消息
        self.history.append({"role": "user", "content": user_message})

        # 控制历史长度
        if len(self.history) > self.max_history * 2:
            self.history = self.history[-self.max_history * 2:]

        # 构建请求消息
        now = datetime.now().strftime("%Y年%m月%d日 %H:%M")
        assistant_content = f"{self.assistant_prompt}\n\n当前时间：{now}"
        messages = [{"role": "system", "content": assistant_content}]
        messages.extend(self.history)

        try:
            response = self._call_api(messages)
            self.history.append({"role": "assistant", "content": response})
            return response

        except requests.exceptions.Timeout:
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()
            return "呜...请求超时了，请检查网络连接"

        except requests.exceptions.ConnectionError:
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()
            return "呜...无法连接到服务器，请检查网络或API地址"

        except requests.exceptions.HTTPError as e:
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()
            if hasattr(e, 'response') and e.response.status_code == 401:
                return "API Key无效，请在设置中检查"
            elif hasattr(e, 'response') and e.response.status_code == 429:
                return "请求太频繁了，让我休息一下~"
            return f"呜...服务器出错了: {e}"

        except Exception as e:
            if self.history and self.history[-1]["role"] == "user":
                self.history.pop()
            return f"呜...出了点问题: {str(e)}"

    def _call_api(self, messages):
        """调用AI API（根据协议选择调用方式）"""
        if self.protocol == "anthropic":
            return self._call_anthropic(messages)
        else:
            return self._call_openai(messages)

    def _call_openai(self, messages):
        """调用OpenAI兼容API"""
        url = f"{self.api_url}/chat/completions"

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }

        data = {
            "model": self.model,
            "messages": messages,
            "max_tokens": self.max_tokens,
            "temperature": 0.7
        }

        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        message = result["choices"][0]["message"]
        return message.get("content", "")

    def _call_anthropic(self, messages):
        """调用Anthropic兼容API"""
        url = f"{self.api_url}/v1/messages"

        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01"
        }

        # 提取系统提示
        system = ""
        user_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            else:
                user_messages.append(msg)

        data = {
            "model": self.model,
            "max_tokens": self.max_tokens,
            "system": system,
            "messages": user_messages
        }

        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()

        result = response.json()
        return result["content"][0]["text"]

    def clear_history(self):
        """清空聊天历史"""
        self.history = []

    def reload_config(self):
        """重新加载配置"""
        self.load_config()
        self.clear_history()
