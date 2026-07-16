from typing import Dict, Optional
import os
import json
from pathlib import Path


class ConfigManager:
    CONFIG_FILE = "data/config/config.json"
    
    def __init__(self):
        self.config_dir = Path("data/config")
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_path = self.config_dir / "config.json"
    
    def load_config(self) -> Dict:
        if self.config_path.exists():
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def save_config(self, config: Dict):
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
    
    def get_llm_settings(self) -> Dict:
        config = self.load_config()
        return config.get("llm_settings", {})
    
    def save_llm_settings(self, settings: Dict):
        config = self.load_config()
        config["llm_settings"] = settings
        self.save_config(config)
    
    def get_agnes_settings(self) -> Dict:
        config = self.load_config()
        return config.get("agnes_settings", {})
    
    def save_agnes_settings(self, settings: Dict):
        config = self.load_config()
        config["agnes_settings"] = settings
        self.save_config(config)
    
    def get_tts_settings(self) -> Dict:
        config = self.load_config()
        return config.get("tts_settings", {})
    
    def save_tts_settings(self, settings: Dict):
        config = self.load_config()
        config["tts_settings"] = settings
        self.save_config(config)
    
    def test_llm_connection(self, api_key: str, base_url: str, model: str) -> tuple:
        import requests
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": model,
            "messages": [{"role": "user", "content": "测试连接"}],
            "temperature": 0.0,
            "max_tokens": 10
        }
        
        try:
            response = requests.post(
                f"{base_url}/chat/completions",
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if "choices" in result and len(result["choices"]) > 0:
                    return True, f"✅ LLM连接成功！模型: {model}"
                else:
                    return False, f"❌ 响应格式错误"
            elif response.status_code == 401:
                return False, f"❌ API密钥无效"
            elif response.status_code == 403:
                return False, f"❌ 无访问权限"
            elif response.status_code == 429:
                return False, f"❌ 请求频率超限"
            elif response.status_code == 503:
                return False, f"❌ 服务暂时不可用"
            else:
                return False, f"❌ 连接失败: HTTP {response.status_code}"
        except requests.exceptions.ConnectionError:
            return False, f"❌ 网络连接失败，请检查网络"
        except requests.exceptions.Timeout:
            return False, f"❌ 请求超时"
        except Exception as e:
            return False, f"❌ 未知错误: {str(e)}"
    
    def test_agnes_connection(self, api_key: str, api_url: str) -> tuple:
        import requests
        
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "prompt": "test",
            "size": "256x256",
            "n": 1
        }
        
        try:
            response = requests.post(
                api_url,
                headers=headers,
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                if "data" in result and len(result["data"]) > 0:
                    return True, "✅ Agnes AI连接成功！"
                else:
                    return False, f"❌ 响应格式错误"
            elif response.status_code == 401:
                return False, f"❌ API密钥无效"
            elif response.status_code == 403:
                return False, f"❌ 无访问权限"
            elif response.status_code == 429:
                return False, f"❌ 请求频率超限"
            elif response.status_code == 503:
                return False, f"❌ 服务暂时不可用"
            else:
                return False, f"❌ 连接失败: HTTP {response.status_code}"
        except requests.exceptions.ConnectionError:
            return False, f"❌ 网络连接失败，请检查网络"
        except requests.exceptions.Timeout:
            return False, f"❌ 请求超时"
        except Exception as e:
            return False, f"❌ 未知错误: {str(e)}"