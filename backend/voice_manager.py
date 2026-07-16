import shutil
import json
import hashlib
import wave
from pathlib import Path
from datetime import datetime
from typing import Optional


class VoiceManager:
    def __init__(self, voice_dir: str = "data/voices"):
        self.voice_dir = Path(voice_dir)
        self.voice_dir.mkdir(parents=True, exist_ok=True)

    def upload_voice(
        self,
        file_path: str,
        voice_name: str,
        description: str = "",
        ref_text: str = ""
    ) -> dict:
        self._validate_audio(file_path)

        voice_id = self._generate_voice_id(voice_name)
        target_path = self.voice_dir / f"{voice_id}.wav"
        shutil.copy(file_path, target_path)
        target_path = target_path.resolve()

        duration, sample_rate, channels = self._get_audio_info(str(target_path))

        metadata = {
            "voice_id": voice_id,
            "voice_name": voice_name,
            "description": description,
            "file_path": str(target_path),
            "created_at": datetime.now().isoformat(),
            "duration": duration,
            "sample_rate": sample_rate,
            "channels": channels,
            "ref_text": ref_text
        }
        self._save_metadata(voice_id, metadata)

        return metadata
    
    def _transcribe_audio(self, file_path: str) -> str:
        try:
            from transformers import pipeline
            import torch
            
            device = "cuda" if torch.cuda.is_available() else "cpu"
            dtype = torch.float16 if device == "cuda" else torch.float32
            
            asr_pipe = pipeline(
                "automatic-speech-recognition",
                model="openai/whisper-base",
                torch_dtype=dtype,
                device=device,
            )
            
            result = asr_pipe(file_path)
            return result["text"].strip()
        except Exception as e:
            print(f"⚠️ 转录失败: {e}")
            return ""

    def list_voices(self) -> list:
        voices = []
        for meta_file in self.voice_dir.glob("*.json"):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    voices.append(json.load(f))
            except Exception:
                pass
        return sorted(voices, key=lambda x: x.get("created_at", ""), reverse=True)

    def get_voices(self) -> list:
        raw_voices = self.list_voices()
        result = []
        for v in raw_voices:
            file_path = v.get("file_path", "")
            abs_path = str(Path(file_path).resolve()) if file_path else ""
            result.append({
                "id": v.get("voice_id", ""),
                "name": v.get("voice_name", "未命名"),
                "path": abs_path,
                "description": v.get("description", ""),
                "ref_text": v.get("ref_text", ""),
                "duration": v.get("duration", 0),
                "created_at": v.get("created_at", "")
            })
        return result

    def get_voice(self, voice_id: str) -> Optional[dict]:
        meta_path = self.voice_dir / f"{voice_id}.json"
        if meta_path.exists():
            with open(meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return None

    def delete_voice(self, voice_id_or_name: str):
        meta_path = self.voice_dir / f"{voice_id_or_name}.json"
        if meta_path.exists():
            (self.voice_dir / f"{voice_id_or_name}.wav").unlink(missing_ok=True)
            meta_path.unlink(missing_ok=True)
            return True
        
        for meta_file in self.voice_dir.glob("*.json"):
            try:
                with open(meta_file, "r", encoding="utf-8") as f:
                    meta = json.load(f)
                if meta.get("voice_name") == voice_id_or_name:
                    voice_id = meta.get("voice_id", "")
                    (self.voice_dir / f"{voice_id}.wav").unlink(missing_ok=True)
                    meta_file.unlink(missing_ok=True)
                    return True
            except Exception:
                pass
        return False

    def update_voice(
        self,
        voice_id: str,
        voice_name: str = None,
        description: str = None
    ) -> Optional[dict]:
        voice = self.get_voice(voice_id)
        if not voice:
            return None

        if voice_name is not None:
            voice["voice_name"] = voice_name
        if description is not None:
            voice["description"] = description
        voice["updated_at"] = datetime.now().isoformat()

        self._save_metadata(voice_id, voice)
        return voice

    def _validate_audio(self, file_path: str):
        path = Path(file_path)
        if not path.exists():
            raise ValueError(f"文件不存在: {file_path}")

        if path.suffix.lower() != ".wav":
            raise ValueError("只支持WAV格式的音频文件")

        try:
            with wave.open(str(path), "rb") as wf:
                sample_rate = wf.getframerate()
                channels = wf.getnchannels()
                duration = wf.getnframes() / sample_rate

                if duration < 3 or duration > 30:
                    raise ValueError(f"音频时长应为3-30秒，当前时长: {duration:.1f}秒")

                if sample_rate not in [16000, 22050, 24000, 44100, 48000]:
                    raise ValueError(f"采样率应为16kHz、22kHz、24kHz、44.1kHz或48kHz，当前采样率: {sample_rate}")

                if channels != 1:
                    raise ValueError("只支持单声道音频")

        except wave.Error as e:
            raise ValueError(f"WAV文件格式错误: {e}")

    def _get_audio_info(self, file_path: str) -> tuple:
        with wave.open(file_path, "rb") as wf:
            sample_rate = wf.getframerate()
            channels = wf.getnchannels()
            duration = wf.getnframes() / sample_rate
            return duration, sample_rate, channels

    def _generate_voice_id(self, voice_name: str) -> str:
        timestamp = datetime.now().isoformat()
        return "voice_" + hashlib.md5(f"{voice_name}{timestamp}".encode()).hexdigest()[:8]

    def _save_metadata(self, voice_id: str, metadata: dict):
        meta_path = self.voice_dir / f"{voice_id}.json"
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)