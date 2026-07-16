import os
import sys
from pathlib import Path


def check_models():
    models_dir = Path("models")
    f5tts_dir = models_dir / "f5tts"
    vocoder_dir = models_dir / "vocos-mel-24khz"
    
    model_file = f5tts_dir / "model_1250000.safetensors"
    vocoder_config = vocoder_dir / "config.yaml"
    vocoder_model = vocoder_dir / "pytorch_model.bin"
    
    result = {
        "model_exists": model_file.exists(),
        "vocoder_exists": vocoder_config.exists() and vocoder_model.exists(),
        "model_path": str(model_file),
        "vocoder_path": str(vocoder_dir),
        "model_size": model_file.stat().st_size if model_file.exists() else 0,
        "vocoder_size": vocoder_model.stat().st_size if vocoder_model.exists() else 0
    }
    return result


def print_status():
    status = check_models()
    
    print("=" * 60)
    print("F5-TTS 模型状态检查")
    print("=" * 60)
    print()
    
    print("1. F5-TTS 主模型")
    print(f"   路径: {status['model_path']}")
    if status["model_exists"]:
        print(f"   状态: ✅ 已存在 ({status['model_size']/1024/1024:.1f} MB)")
    else:
        print(f"   状态: ❌ 不存在")
    print()
    
    print("2. Vocos Vocoder")
    print(f"   路径: {status['vocoder_path']}")
    if status["vocoder_exists"]:
        print(f"   状态: ✅ 已存在 ({status['vocoder_size']/1024/1024:.1f} MB)")
    else:
        print(f"   状态: ❌ 不存在")
    print()
    
    if status["model_exists"] and status["vocoder_exists"]:
        print("✅ 所有模型文件已就绪，可以正常使用")
    else:
        print("⚠️  部分模型缺失，请按以下方式下载")
    print("=" * 60)


def main():
    models_dir = Path("models")
    f5tts_dir = models_dir / "f5tts"
    vocoder_dir = models_dir / "vocos-mel-24khz"
    
    models_dir.mkdir(parents=True, exist_ok=True)
    f5tts_dir.mkdir(parents=True, exist_ok=True)
    vocoder_dir.mkdir(parents=True, exist_ok=True)
    
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        print_status()
        return
    
    print("=" * 60)
    print("F5-TTS 模型下载指南")
    print("=" * 60)
    print()
    print("由于模型文件较大，建议手动下载：")
    print()
    
    print("1. Vocos Vocoder (音频解码器，约52MB)")
    print("   需要下载以下文件到 vocos-mel-24khz 目录：")
    print("   ├── config.yaml")
    print("   └── pytorch_model.bin")
    print(f"   目标目录: {vocoder_dir.resolve()}")
    print()
    print("   下载地址 (任选其一):")
    print("   - 官方: https://huggingface.co/charactr/vocos-mel-24khz")
    print("   - 镜像: https://hf-mirror.com/charactr/vocos-mel-24khz")
    print()
    
    print("2. F5-TTS 主模型 (约1.3GB)")
    print("   需要下载以下文件到 f5tts 目录：")
    print("   └── model_1250000.safetensors")
    print(f"   目标目录: {f5tts_dir.resolve()}")
    print()
    print("   下载地址 (任选其一):")
    print("   - 官方: https://huggingface.co/SWivid/F5-TTS")
    print("   - 镜像: https://hf-mirror.com/SWivid/F5-TTS")
    print()
    print("=" * 60)
    print()
    print("下载完成后，在 .env 文件中确认以下配置：")
    print(f"  F5_TTS_MODEL_PATH={f5tts_dir}/model_1250000.safetensors")
    print(f"  F5_TTS_VOCODER_PATH={vocoder_dir}")
    print()
    print("也可以在 Streamlit 侧边栏的 F5-TTS 设置中配置")
    print("=" * 60)
    
    status = check_models()
    if status["model_exists"] and status["vocoder_exists"]:
        print()
        print("✅ 检测到所有模型已就绪！")
    
    env_path = Path(".env")
    if env_path.exists():
        with open(env_path, "r", encoding="utf-8") as f:
            content = f.read()
        
        needs_update = False
        if "F5_TTS_MODEL_PATH" not in content:
            content += f"\nF5_TTS_MODEL_PATH=models/f5tts/model_1250000.safetensors\n"
            needs_update = True
        if "F5_TTS_VOCODER_PATH" not in content:
            content += f"F5_TTS_VOCODER_PATH=models/vocos-mel-24khz\n"
            needs_update = True
        if "F5_TTS_SPEED" not in content:
            content += f"F5_TTS_SPEED=1.0\n"
            needs_update = True
        
        if needs_update:
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(content)
            print()
            print("✅ 已更新 .env 文件")


if __name__ == "__main__":
    main()
