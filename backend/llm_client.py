from typing import List, Dict, Optional
import httpx
from dotenv import load_dotenv
import os


class LLMClient:
    def __init__(self, settings: Optional[Dict] = None):
        load_dotenv()
        if settings:
            self.api_key = settings.get("api_key", os.getenv("LLM_API_KEY", ""))
            self.base_url = settings.get("base_url", os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"))
            self.model = settings.get("model", os.getenv("LLM_MODEL", "gpt-4o"))
        else:
            self.api_key = os.getenv("LLM_API_KEY", "")
            self.base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
            self.model = os.getenv("LLM_MODEL", "gpt-4o")

    def chat(self, messages: List[Dict], temperature: float = 0.7, max_tokens: int = 2000) -> str:
        if not self.api_key:
            raise ValueError("未配置LLM API密钥")

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        with httpx.Client(timeout=60.0, follow_redirects=True, verify=False) as client:
            response = client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            result = response.json()
            if "choices" in result and len(result["choices"]) > 0:
                return result["choices"][0]["message"]["content"]
            raise ValueError("API响应格式错误")
