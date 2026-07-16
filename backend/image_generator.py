from typing import List, Dict, Optional
import requests
from PIL import Image
from io import BytesIO
import base64
import os
from pathlib import Path
from dotenv import load_dotenv


class ImageGenerator:
    DEFAULT_SIZE = "1920x1080"
    DEFAULT_MODEL = "agnes-diffusion-v1"
    
    def __init__(
        self, 
        config: Optional[Dict] = None,
        api_key: Optional[str] = None,
        api_url: Optional[str] = None,
        model: Optional[str] = None,
        size: Optional[str] = None
    ):
        load_dotenv()
        if config:
            img_config = config.get("image_generation", {})
            self.api_url = api_url or img_config.get("api_url", os.getenv("AGNES_API_URL", "https://apihub.agnes-ai.com/v1/images/generations"))
            self.api_key = api_key or img_config.get("api_key", os.getenv("AGNES_API_KEY", ""))
            self.model = model or img_config.get("model", os.getenv("AGNES_MODEL", self.DEFAULT_MODEL))
            self.size = size or img_config.get("size", self.DEFAULT_SIZE)
        else:
            self.api_url = api_url or os.getenv("AGNES_API_URL", "https://apihub.agnes-ai.com/v1/images/generations")
            self.api_key = api_key or os.getenv("AGNES_API_KEY", "")
            self.model = model or os.getenv("AGNES_MODEL", self.DEFAULT_MODEL)
            self.size = size or self.DEFAULT_SIZE

        self.width, self.height = self._parse_size(self.size)

    def _parse_size(self, size_str: str) -> tuple:
        try:
            parts = size_str.split("x")
            return int(parts[0]), int(parts[1])
        except:
            return 1920, 1080

    def generate(self, prompt: str, **kwargs) -> Image.Image:
        if not self.api_key:
            raise ValueError("未配置Agnes AI API密钥")
        
        return self._generate_via_api(prompt, **kwargs)

    def _generate_via_api(self, prompt: str, **kwargs) -> Image.Image:
        size = kwargs.get("size", self.size)
        negative_prompt = kwargs.get("negative_prompt", "")
        style = kwargs.get("style", "")
        
        full_prompt = f"{style}, {prompt}" if style else prompt
        
        payload = {
            "model": self.model,
            "prompt": full_prompt,
            "size": size,
            "n": 1
        }
        
        if negative_prompt:
            payload["negative_prompt"] = negative_prompt

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }

        print(f"📤 调用Agnes AI生成图片: prompt={full_prompt[:80]}..., size={size}")
        
        response = requests.post(
            self.api_url,
            headers=headers,
            json=payload,
            timeout=60
        )
        response.raise_for_status()

        result = response.json()

        if "data" in result and len(result["data"]) > 0:
            data = result["data"][0]

            if "url" in data:
                image_url = data["url"]
                image_data = requests.get(image_url, timeout=30).content
                return Image.open(BytesIO(image_data))

            elif "b64_json" in data:
                image_data = base64.b64decode(data["b64_json"])
                return Image.open(BytesIO(image_data))

            elif "image_url" in data:
                image_url = data["image_url"]
                image_data = requests.get(image_url, timeout=30).content
                return Image.open(BytesIO(image_data))

            elif "image_base64" in data:
                image_data = base64.b64decode(data["image_base64"])
                return Image.open(BytesIO(image_data))

        raise ValueError("API响应格式错误")

    def generate_batch(self, prompts: List[Dict], output_dir: str) -> List[str]:
        output_paths = []
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)

        for i, prompt_data in enumerate(prompts):
            prompt = prompt_data.get("prompt", "")
            negative_prompt = prompt_data.get("negative_prompt", "")
            style = prompt_data.get("style", "")
            visual_id = prompt_data.get("visual_id", f"visual_{i:03d}")

            try:
                image = self.generate(prompt, negative_prompt=negative_prompt, style=style)
                output_path = str(output_dir_path / f"{visual_id}.png")
                image.save(output_path)
                file_size = os.path.getsize(output_path) / 1024
                print(f"✅ 生成图片{i+1}: {output_path}, 大小={file_size:.1f}KB")
                output_paths.append(output_path)
            except Exception as e:
                print(f"❌ 生成图片{i+1}失败: {e}")
                output_paths.append("")

        return output_paths