from typing import Optional, Dict
from pathlib import Path
import time
from .image_generator import ImageGenerator


class AgnesClient:
    def __init__(self, settings: Optional[Dict] = None):
        self.settings = settings or {}
        api_key = self.settings.get("api_key", "")
        base_url = self.settings.get("base_url", "")
        model = self.settings.get("model", "")
        
        if base_url and "/images/generations" not in base_url:
            if base_url.endswith("/"):
                api_url = base_url + "images/generations"
            else:
                api_url = base_url + "/images/generations"
        else:
            api_url = base_url
        
        self.generator = ImageGenerator(
            api_key=api_key,
            api_url=api_url,
            model=model
        )

    def generate_image(self, prompt, output_dir: str, index: int, max_retries: int = 3) -> str:
        for attempt in range(max_retries):
            try:
                image = self.generator.generate(prompt)
                output_path = Path(output_dir) / f"prompt_{index:03d}.png"
                image.save(str(output_path))
                return str(output_path)
            except Exception as e:
                print(f"生成图片失败(第{attempt+1}/{max_retries}次): {e}")
                if attempt < max_retries - 1:
                    time.sleep(5)  # 重试间隔增加到5秒
        return ""

    def generate_images_batch(self, prompts: list, output_dir: str, start_index: int = 0) -> list:
        """批量生成图片，每个请求之间添加间隔"""
        generated_images = []
        failed_list = []
        
        for i, prompt in enumerate(prompts):
            img_path = self.generate_image(prompt, output_dir, start_index + i)
            if img_path:
                generated_images.append(img_path)
            else:
                failed_list.append((start_index + i, prompt))
            
            # 图片生成之间添加间隔，避免API过载
            if i < len(prompts) - 1:
                time.sleep(2)
        
        return generated_images, failed_list
