from typing import List
from pathlib import Path
from .video_composer import VideoComposer


class VideoGenerator:
    def __init__(self):
        self.composer = VideoComposer()

    def generate_video(self, images: List[str], audios: List[str], output_dir: str) -> str:
        output_path = str(Path(output_dir) / "lesson_video.mp4")
        try:
            self.composer.compose_lesson_video(images, audios, output_path)
            return output_path
        except Exception as e:
            print(f"视频生成失败: {e}")
            return ""
