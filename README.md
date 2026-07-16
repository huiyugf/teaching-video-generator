# 教学视频生成器

基于AI的教学视频自动生成系统，支持上传课程文档，自动生成分镜脚本、课件图片、配音和教学视频。

## 功能特性

- 📄 支持多种文档格式上传（TXT、Markdown、Word、PPT、HTML）
- 🤖 智能课程规划与板书生成
- 📝 自动生成讲解脚本和图片提示词
- 🎨 AI生成课件图片（支持多种风格）
- 🔊 高质量语音合成（F5-TTS）
- 🎬 自动合成教学视频
- 🔄 支持批量处理多个文档
- ⚙️ 手动/自动双模式生成

## 技术栈

- **Web框架**: Streamlit
- **LLM API**: OpenAI兼容接口
- **图片生成**: Agnes AI
- **语音合成**: F5-TTS
- **视频处理**: MoviePy

## 安装步骤

### 1. 克隆项目

```bash
git clone <your-repo-url>
cd teaching-video-generator
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 下载模型

运行模型下载脚本：

```bash
python download_models.py
```

或手动下载：
- F5-TTS模型: 约1.3GB
- Vocoder模型: 约52MB

### 4. 配置环境变量

复制 `.env.example` 为 `.env` 并填写你的API密钥：

```bash
cp .env.example .env
```

编辑 `.env` 文件：

```env
# LLM配置
LLM_API_KEY=your-llm-api-key-here
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4o

# Agnes AI配置
AGNES_API_KEY=your-agnes-api-key-here
AGNES_API_URL=https://api.agnes.ai/v1/images/generate
AGNES_MODEL=agnes-diffusion-v1

# F5-TTS配置
F5_TTS_MODEL_PATH=models/f5tts/model_1250000.safetensors
F5_TTS_VOCODER_PATH=models/vocos-mel-24khz
F5_TTS_SPEED=1.0
```

### 5. 启动应用

```bash
streamlit run app.py
```

然后在浏览器中打开 `http://localhost:8501`

## 使用方法

1. 在侧边栏配置LLM和Agnes AI的API密钥
2. 上传课程文档（支持多个文件）
3. 选择一个声音模板
4. 点击"开始自动生成"或"手动分步生成"
5. 等待视频生成完成
6. 下载或预览生成的视频

## 项目结构

```
teaching-video-generator/
├── app.py                  # 主应用入口
├── audio_api.py            # 音频API服务
├── download_models.py      # 模型下载脚本
├── requirements.txt        # Python依赖
├── .env.example            # 环境变量模板
├── .gitignore              # Git忽略规则
├── backend/                # 核心业务逻辑
│   ├── agnes_client.py     # Agnes AI客户端
│   ├── config_manager.py   # 配置管理器
│   ├── course_divider.py   # 课程分割器
│   ├── document_parser.py  # 文档解析器
│   ├── image_generator.py  # 图片生成器
│   ├── image_prompt_generator.py  # 图片提示词生成器
│   ├── lesson_manager.py   # 课程管理器
│   ├── lesson_planner.py   # 课程规划器
│   ├── llm_client.py       # LLM客户端
│   ├── script_generator.py # 脚本生成器
│   ├── tts_client.py       # TTS客户端
│   ├── video_generator.py  # 视频生成器
│   └── ...
├── config/                 # 配置文件
│   ├── prompts/            # 提示词模板
│   └── config.yaml         # 应用配置
└── .streamlit/             # Streamlit配置
    └── config.toml
```

## 注意事项

- 生成视频需要较长时间，请耐心等待
- 确保API密钥配置正确
- F5-TTS模型较大，首次使用需要下载
- 建议使用GPU加速图片生成和语音合成
- 项目输出文件保存在 `output/` 目录下

## License

MIT
