from typing import List, Optional, Dict
from pathlib import Path
import os
import re
import numpy as np
import soundfile as sf
from pydub import AudioSegment
from dotenv import load_dotenv


class F5TTSClient:
    def __init__(self, config: Optional[Dict] = None):
        load_dotenv()
        if config:
            tts_config = config.get("tts", {})
            self.speed = tts_config.get("speed", 1.0)
            self.model_path = tts_config.get("model_path", "")
            self.vocoder_path = tts_config.get("vocoder_path", "")
        else:
            self.speed = float(os.getenv("F5_TTS_SPEED", "1.0"))
            self.model_path = os.getenv("F5_TTS_MODEL_PATH", "")
            self.vocoder_path = os.getenv("F5_TTS_VOCODER_PATH", "")
        
        self.f5tts = None
        self._initialized = False
        self._device = None
        self._nfe_step = 32

    def _detect_device(self):
        try:
            import torch
            if torch.cuda.is_available():
                self._device = "cuda"
                self._nfe_step = 32
                print(f"✅ 检测到GPU，使用CUDA加速，nfe_step={self._nfe_step}")
            else:
                self._device = "cpu"
                self._nfe_step = 8
                print(f"⚠️ 未检测到GPU，使用CPU，nfe_step={self._nfe_step}（生成速度较慢）")
        except ImportError:
            self._device = "cpu"
            self._nfe_step = 8
            print(f"⚠️ PyTorch未安装，使用CPU，nfe_step={self._nfe_step}")

    def _initialize(self):
        if self._initialized and self.f5tts is not None:
            return
        
        self._detect_device()
        
        try:
            proxy_env_vars = ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']
            saved_proxies = {}
            for var in proxy_env_vars:
                if var in os.environ:
                    saved_proxies[var] = os.environ[var]
                    del os.environ[var]
            
            from f5_tts.api import F5TTS
            
            model_path = self.model_path
            vocoder_path = self.vocoder_path
            
            if model_path and not Path(model_path).is_absolute():
                model_path = str(Path(model_path).resolve())
            if vocoder_path and not Path(vocoder_path).is_absolute():
                vocoder_path = str(Path(vocoder_path).resolve())
            
            print("Initializing F5-TTS model...")
            print(f"  Model: {model_path or '默认'}")
            print(f"  Vocoder: {vocoder_path or '默认'}")
            print(f"  Device: {self._device}")
            print(f"  NFE Step: {self._nfe_step}")
            
            kwargs = {}
            if model_path and os.path.exists(model_path):
                kwargs["ckpt_file"] = model_path
                print(f"  Using local model: {model_path}")
            if vocoder_path and os.path.exists(vocoder_path):
                kwargs["vocoder_local_path"] = vocoder_path
                print(f"  Using local vocoder: {vocoder_path}")
            if self._device:
                kwargs["device"] = self._device
            
            self.f5tts = F5TTS(**kwargs)
            self._initialized = True
            print("F5-TTS model initialized successfully")
            
            for var, value in saved_proxies.items():
                os.environ[var] = value
        except ImportError as e:
            print(f"Failed to import F5-TTS: {e}")
            raise
        except Exception as e:
            print(f"Failed to initialize F5-TTS: {e}")
            raise

    def clean_text(self, text: str) -> str:
        text = text.replace('\\n', ' ')
        text = text.replace('\\r', ' ')
        text = text.replace('\n', ' ')
        text = text.replace('\r', ' ')
        
        text = re.sub(r'\[PAUSE:\d+s?\]', '', text)
        text = re.sub(r'\[VISUAL:.*?\]', '', text)
        text = re.sub(r'\[EMPHASIS:.*?\]', '', text)
        text = re.sub(r'\[.*?\]', '', text)
        
        text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
        text = re.sub(r'\*(.*?)\*', r'\1', text)
        text = re.sub(r'`(.*?)`', r'\1', text)
        
        text = re.sub(r'\s+', ' ', text).strip()
        
        return text

    def synthesize(
        self,
        text: str,
        voice_path: str,
        ref_text: str = "",
        speed: Optional[float] = None,
        output_path: Optional[str] = None
    ) -> bytes:
        self._initialize()

        cleaned_text = self.clean_text(text)
        print(f"🔊 合成文本: {cleaned_text[:100]}...")
        
        if not cleaned_text:
            print("⚠️ 文本为空，生成静音")
            return self._generate_silence(3.0, output_path)

        effective_speed = speed if speed is not None else self.speed

        try:
            proxy_env_vars = ['http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY']
            saved_proxies = {}
            for var in proxy_env_vars:
                if var in os.environ:
                    saved_proxies[var] = os.environ[var]
                    del os.environ[var]

            if not ref_text.strip():
                print("⚠️ ref_text为空，请先上传声音模板并输入参考语音内容")
                return self._generate_silence(len(cleaned_text) * 0.1, output_path)
            
            wav, sr, _ = self.f5tts.infer(
                ref_file=voice_path,
                ref_text=ref_text,
                gen_text=cleaned_text,
                speed=effective_speed,
                nfe_step=self._nfe_step,
                file_wave=output_path
            )

            for var, value in saved_proxies.items():
                os.environ[var] = value

            if wav is None or len(wav) == 0:
                print("⚠️ F5-TTS返回空音频")
                return self._generate_silence(len(cleaned_text) * 0.1, output_path)

            if output_path and os.path.exists(output_path):
                file_size = os.path.getsize(output_path) / 1024
                print(f"✅ 音频生成完成: {file_size:.1f}KB")

            return (wav * 32767).astype(np.int16).tobytes()

        except Exception as e:
            print(f"F5-TTS synthesis failed: {e}")
            return self._generate_silence(len(cleaned_text) * 0.1, output_path)

    def synthesize_text(
        self,
        text: str,
        voice_path: str,
        output_path: str,
        ref_text: str = "",
        speed: Optional[float] = None
    ) -> str:
        cleaned_text = self.clean_text(text)
        if not cleaned_text:
            self._generate_silence(3.0, output_path)
            return output_path

        self.synthesize(cleaned_text, voice_path, ref_text, speed, output_path)
        
        return output_path

    def generate_single_audio(
        self,
        text: str,
        voice_path: str,
        output_dir: str,
        index: int,
        ref_text: str = "",
        speed: Optional[float] = None
    ) -> str:
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)
        
        output_path = str(output_dir_path / f"audio_segment_{index:03d}.wav")
        print(f"🎙️ 生成音频片段{index+1}: {text[:30]}...")
        
        self.synthesize_text(text, voice_path, output_path, ref_text, speed)
        
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path) / 1024
            print(f"   ✅ 音频片段{index+1}完成: {file_size:.1f}KB")
            return output_path
        else:
            print(f"   ❌ 音频片段{index+1}失败")
            return ""

    def generate_segments_audio(
        self,
        segments: List[Dict],
        voice_path: str,
        output_dir: str,
        ref_text: str = "",
        speed: Optional[float] = None
    ) -> List[str]:
        output_paths = []
        output_dir_path = Path(output_dir)
        output_dir_path.mkdir(parents=True, exist_ok=True)

        for i, segment in enumerate(segments):
            text = segment.get("text", "").strip()
            if not text:
                output_paths.append("")
                continue

            output_path = str(output_dir_path / f"audio_segment_{i:03d}.wav")
            print(f"🎙️ 生成音频片段{i+1}: {text[:30]}...")
            
            self.synthesize_text(text, voice_path, output_path, ref_text, speed)
            
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path) / 1024
                print(f"   ✅ 音频片段{i+1}完成: {file_size:.1f}KB")
                output_paths.append(output_path)
            else:
                print(f"   ❌ 音频片段{i+1}失败")
                output_paths.append("")

        return output_paths

    def _generate_silence(self, duration: float, output_path: Optional[str] = None) -> bytes:
        silence = AudioSegment.silent(duration=int(duration * 1000))

        if output_path:
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)
            silence.export(output_path, format="wav")

        return silence.raw_data

    def is_available(self) -> bool:
        try:
            self._initialize()
            return self.f5tts is not None
        except Exception:
            return False

    def get_device_info(self) -> Dict:
        if not self._initialized:
            self._detect_device()
        return {
            "device": self._device,
            "nfe_step": self._nfe_step,
            "initialized": self._initialized
        }

    def check_model_files(self) -> Dict:
        result = {
            "model_exists": False,
            "vocoder_exists": False,
            "model_path": self.model_path,
            "vocoder_path": self.vocoder_path
        }
        
        model_path = self.model_path
        vocoder_path = self.vocoder_path
        
        if model_path and not Path(model_path).is_absolute():
            model_path = str(Path(model_path).resolve())
        if vocoder_path and not Path(vocoder_path).is_absolute():
            vocoder_path = str(Path(vocoder_path).resolve())
        
        if model_path and os.path.isfile(model_path):
            result["model_exists"] = True
            result["model_path"] = model_path
        
        if vocoder_path and os.path.isdir(vocoder_path):
            config_file = os.path.join(vocoder_path, "config.yaml")
            model_file = os.path.join(vocoder_path, "pytorch_model.bin")
            if os.path.isfile(config_file) and os.path.isfile(model_file):
                result["vocoder_exists"] = True
                result["vocoder_path"] = vocoder_path
        
        return result


TTSClient = F5TTSClient
