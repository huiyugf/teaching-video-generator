from typing import List, Dict, Optional, Tuple
from pathlib import Path
import os
from PIL import Image
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.LANCZOS
from moviepy.editor import (
    VideoFileClip,
    AudioFileClip,
    ImageClip,
    CompositeVideoClip,
    concatenate_videoclips,
    ColorClip
)


class VideoComposer:
    def __init__(self, config: Optional[Dict] = None):
        if config:
            video_config = config.get("video", {})
            self.resolution = tuple(video_config.get("resolution", [1920, 1080]))
            self.fps = video_config.get("fps", 30)
            self.codec = video_config.get("codec", "libx264")
        else:
            self.resolution = (1920, 1080)
            self.fps = 30
            self.codec = "libx264"

        self.width, self.height = self.resolution

    def create_video_segment(
        self,
        image_path: str,
        audio_path: str,
        output_path: str
    ) -> str:
        audio_clip = None
        img_clip = None
        
        try:
            if os.path.exists(audio_path):
                audio_clip = AudioFileClip(audio_path)
                segment_duration = audio_clip.duration
                print(f"   音频: {audio_path[:50]}..., 时长={segment_duration:.1f}s")
            else:
                segment_duration = 3.0
                audio_clip = None
                print(f"   音频缺失，使用静音，时长={segment_duration:.1f}s")

            if os.path.exists(image_path):
                img_clip = ImageClip(image_path)
                print(f"   图片: {image_path[:50]}..., 大小={os.path.getsize(image_path)/1024:.0f}KB")
            else:
                print(f"   图片缺失，使用占位符")
                img_clip = self._create_placeholder_clip(segment_duration)

            img_clip = img_clip.set_duration(segment_duration)
            img_clip = img_clip.resize(height=self.height)
            img_clip = img_clip.set_position("center")

            if audio_clip:
                img_clip = img_clip.set_audio(audio_clip)

            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)

            img_clip.write_videofile(
                output_path,
                fps=self.fps,
                codec=self.codec,
                audio_codec="aac",
                bitrate="5000k",
                preset="medium",
                threads=4,
                verbose=False,
                logger="bar"
            )

            return output_path
        finally:
            if audio_clip:
                try:
                    audio_clip.close()
                except:
                    pass
            if img_clip:
                try:
                    img_clip.close()
                except:
                    pass

    def compose_lesson_video(
        self,
        image_paths: List[str],
        audio_paths: List[str],
        output_path: str,
        title: str = ""
    ) -> str:
        print(f"\n📹 视频合成 - {len(image_paths)}张图片, {len(audio_paths)}段音频")

        segment_paths = []
        found_images = 0
        found_audio = 0
        missing_images = 0
        missing_audio = 0

        segment_count = min(len(image_paths), len(audio_paths))
        
        for i in range(segment_count):
            img_path = image_paths[i]
            audio_path = audio_paths[i]
            
            print(f"\n--- 合成片段{i+1} ---")
            
            if os.path.exists(audio_path):
                found_audio += 1
            else:
                missing_audio += 1

            if os.path.exists(img_path):
                found_images += 1
            else:
                missing_images += 1

            segment_output_path = str(Path(output_path).parent / f"segment_{i:03d}.mp4")
            self.create_video_segment(img_path, audio_path, segment_output_path)
            segment_paths.append(segment_output_path)

        print(f"\n   片段处理完成: {found_images}张图片找到, {missing_images}张缺失, {found_audio}段音频找到, {missing_audio}段缺失")

        if not segment_paths:
            raise ValueError("没有有效的视频片段")

        print(f"\n--- 合并所有视频片段 ---")
        clips = []
        for path in segment_paths:
            if os.path.exists(path):
                clip = VideoFileClip(path)
                clips.append(clip)

        final_clip = concatenate_videoclips(clips, method="compose")

        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        try:
            final_clip.write_videofile(
                output_path,
                fps=self.fps,
                codec=self.codec,
                audio_codec="aac",
                bitrate="5000k",
                preset="medium",
                threads=4,
                verbose=False,
                logger="bar"
            )
        finally:
            for clip in clips:
                try:
                    clip.close()
                except:
                    pass
            try:
                final_clip.close()
            except:
                pass

        for path in segment_paths:
            try:
                os.remove(path)
            except:
                pass

        file_size = os.path.getsize(output_path) / 1024 / 1024
        print(f"✅ 视频合成完成: {output_path}, 文件大小={file_size:.1f}MB")

        return output_path

    def _create_placeholder_clip(self, duration: float):
        img = Image.new("RGB", self.resolution, color="#f0f4f8")
        placeholder_path = "data/temp/placeholder.png"
        Path(placeholder_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(placeholder_path)

        clip = ImageClip(placeholder_path)
        clip = clip.set_duration(duration)

        return clip

    def compose_course_videos(
        self,
        lessons: List[Dict],
        output_dir: str
    ) -> List[str]:
        output_paths = []
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)

        for lesson in lessons:
            lesson_id = lesson.get("lesson_id", "")
            image_paths = lesson.get("image_paths", [])
            audio_paths = lesson.get("audio_paths", [])
            title = lesson.get("title", "")

            if image_paths or audio_paths:
                output_path = str(output_dir_path / f"{lesson_id}.mp4")
                self.compose_lesson_video(image_paths, audio_paths, output_path, title)
                output_paths.append(output_path)

        return output_paths

    def add_intro_outro(
        self,
        video_path: str,
        intro_text: str = "",
        outro_text: str = "",
        output_path: str = None
    ) -> str:
        main_clip = VideoFileClip(video_path)

        clips = []

        if intro_text:
            intro_clip = self._create_text_clip(intro_text, duration=3)
            clips.append(intro_clip)

        clips.append(main_clip)

        if outro_text:
            outro_clip = self._create_text_clip(outro_text, duration=3)
            clips.append(outro_clip)

        final_clip = concatenate_videoclips(clips)

        if not output_path:
            output_path = video_path.replace(".mp4", "_with_intro_outro.mp4")

        final_clip.write_videofile(
            output_path,
            fps=self.fps,
            codec=self.codec,
            audio_codec="aac",
            verbose=False,
            logger=None
        )

        return output_path

    def _create_text_clip(self, text: str, duration: float):
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", self.resolution, color="#2c3e50")
        draw = ImageDraw.Draw(img)

        try:
            font = ImageFont.truetype("arial.ttf", 48)
        except:
            font = ImageFont.load_default()

        draw.text(
            (self.width // 2, self.height // 2),
            text,
            fill="#ffffff",
            font=font,
            anchor="mm",
            align="center"
        )

        temp_path = "data/temp/text_clip.png"
        Path(temp_path).parent.mkdir(parents=True, exist_ok=True)
        img.save(temp_path)

        clip = ImageClip(temp_path).set_duration(duration)

        try:
            os.remove(temp_path)
        except:
            pass

        return clip

    def merge_videos(self, video_paths: List[str], output_path: str) -> str:
        clips = []
        for path in video_paths:
            if os.path.exists(path):
                clip = VideoFileClip(path)
                clips.append(clip)

        if not clips:
            raise ValueError("没有有效的视频文件")

        final_clip = concatenate_videoclips(clips)

        output_dir = Path(output_path).parent
        output_dir.mkdir(parents=True, exist_ok=True)

        final_clip.write_videofile(
            output_path,
            fps=self.fps,
            codec=self.codec,
            audio_codec="aac",
            verbose=False,
            logger=None
        )

        return output_path