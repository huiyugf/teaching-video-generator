import streamlit as st
import json
import os
import time
from pathlib import Path

from backend.lesson_manager import LessonManager
from backend.script_generator import ScriptGenerator
from backend.image_prompt_generator import ImagePromptGenerator
from backend.voice_manager import VoiceManager
from backend.tts_client import TTSClient
from backend.video_generator import VideoGenerator
from backend.llm_client import LLMClient
from backend.agnes_client import AgnesClient

if "active_tab" not in st.session_state:
    st.session_state.active_tab = "新建项目"

if "lesson_id" not in st.session_state:
    st.session_state.lesson_id = None

if "output_dir" not in st.session_state:
    st.session_state.output_dir = ""

if "current_step" not in st.session_state:
    st.session_state.current_step = 0

if "lessons" not in st.session_state:
    st.session_state.lessons = []

if "board_sections" not in st.session_state:
    st.session_state.board_sections = []

if "scripts" not in st.session_state:
    st.session_state.scripts = []

if "modified_board" not in st.session_state:
    st.session_state.modified_board = {}

if "modified_script" not in st.session_state:
    st.session_state.modified_script = {}

if "modified_prompt" not in st.session_state:
    st.session_state.modified_prompt = {}

if "generated_images" not in st.session_state:
    st.session_state.generated_images = []

if "generated_audios" not in st.session_state:
    st.session_state.generated_audios = []

if "final_video" not in st.session_state:
    st.session_state.final_video = ""

if "mode" not in st.session_state:
    st.session_state.mode = "auto"

if "progress" not in st.session_state:
    st.session_state.progress = {"step": 0, "message": "准备开始"}

if "llm_api_key" not in st.session_state:
    st.session_state.llm_api_key = ""

if "llm_base_url" not in st.session_state:
    st.session_state.llm_base_url = ""

if "llm_model" not in st.session_state:
    st.session_state.llm_model = ""

if "agnes_api_key" not in st.session_state:
    st.session_state.agnes_api_key = ""

if "agnes_base_url" not in st.session_state:
    st.session_state.agnes_base_url = ""

if "agnes_model" not in st.session_state:
    st.session_state.agnes_model = ""

if "selected_voice" not in st.session_state:
    st.session_state.selected_voice = ""

if "confirm_delete_project" not in st.session_state:
    st.session_state.confirm_delete_project = None

if "confirm_delete_name" not in st.session_state:
    st.session_state.confirm_delete_name = None

if "doc_parsed" not in st.session_state:
    st.session_state.doc_parsed = False

if "uploaded_doc" not in st.session_state:
    st.session_state.uploaded_doc = None

def save_project_state():
    if not st.session_state.lessons:
        print("❌ save_project_state: lessons为空，跳过保存")
        return
    
    if not st.session_state.output_dir:
        print("❌ save_project_state: output_dir为空，跳过保存")
        return
    
    lesson = st.session_state.lessons[0]
    project_dir = Path(st.session_state.output_dir)
    
    image_prompts_data = []
    if hasattr(st.session_state, 'image_prompts') and st.session_state.image_prompts:
        for p in st.session_state.image_prompts:
            if isinstance(p, dict):
                image_prompts_data.append(p)
            else:
                image_prompts_data.append({
                    "prompt_id": getattr(p, 'prompt_id', ''),
                    "board_section_id": getattr(p, 'board_section_id', ''),
                    "title": getattr(p, 'title', ''),
                    "prompt": getattr(p, 'prompt', ''),
                    "negative_prompt": getattr(p, 'negative_prompt', ''),
                    "style": getattr(p, 'style', '')
                })
    
    project_state = {
        "project_id": lesson.lesson_id,
        "title": lesson.title,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "current_step": st.session_state.current_step,
        "output_dir": str(project_dir),
        "lessons": [{"lesson_id": lesson.lesson_id, "title": lesson.title, 
                    "topic": getattr(lesson, 'topic', ''), "content": lesson.content, 
                    "estimated_duration": lesson.estimated_duration}],
        "lesson_full_content": getattr(st.session_state, 'lesson_full_content', ''),
        "board_sections": st.session_state.board_sections,
        "scripts": st.session_state.scripts,
        "modified_board": st.session_state.modified_board,
        "modified_script": st.session_state.modified_script,
        "modified_prompt": st.session_state.modified_prompt,
        "image_prompts": image_prompts_data,
        "generated_images": st.session_state.generated_images,
        "generated_audios": st.session_state.generated_audios,
        "final_video": st.session_state.final_video,
        "selected_voice": st.session_state.selected_voice
    }
    
    state_path = project_dir / "project_state.json"
    project_dir.mkdir(parents=True, exist_ok=True)
    
    try:
        with open(state_path, "w", encoding="utf-8") as f:
            json.dump(project_state, f, ensure_ascii=False, indent=2)
        
        print(f"✅ save_project_state: 保存成功")
        print(f"   - current_step: {st.session_state.current_step}")
        print(f"   - generated_images: {len(st.session_state.generated_images)} 张")
        print(f"   - generated_audios: {len(st.session_state.generated_audios)} 段")
        print(f"   - final_video: {st.session_state.final_video}")
        print(f"   - image_prompts: {len(image_prompts_data)} 个")
        print(f"   - 路径: {state_path}")
    except Exception as e:
        print(f"❌ save_project_state: 保存失败 - {e}")

def load_project_state(project_dir):
    state_path = Path(project_dir) / "project_state.json"
    if state_path.exists():
        with open(state_path, "r", encoding="utf-8") as f:
            state = json.load(f)
        st.session_state.output_dir = state["output_dir"]
        st.session_state.current_step = state["current_step"]
        # 恢复progress，确保进度条和进度消息正确显示
        st.session_state.progress = {
            "step": state["current_step"],
            "message": f"已加载项目，当前步骤 {state['current_step']}/7"
        }
        st.session_state.board_sections = state.get("board_sections", [])
        st.session_state.scripts = state.get("scripts", [])
        st.session_state.modified_board = state.get("modified_board", {})
        st.session_state.modified_script = state.get("modified_script", {})
        st.session_state.modified_prompt = state.get("modified_prompt", {})
        st.session_state.generated_images = state.get("generated_images", [])
        st.session_state.generated_audios = state.get("generated_audios", [])
        st.session_state.final_video = state.get("final_video", "")
        st.session_state.selected_voice = state.get("selected_voice", "")
        st.session_state.lesson_full_content = state.get("lesson_full_content", "")
        
        # 加载图片提示词，将字典转换为ImagePrompt对象
        image_prompts_data = state.get("image_prompts", [])
        from backend.image_prompt_generator import ImagePrompt
        image_prompts = []
        
        if image_prompts_data:
            for p in image_prompts_data:
                if isinstance(p, dict):
                    image_prompts.append(ImagePrompt(**p))
                else:
                    image_prompts.append(p)
        else:
            # 如果项目状态中没有image_prompts，尝试从文件系统读取
            prompts_json_path = Path(project_dir) / "image_prompts.json"
            if prompts_json_path.exists():
                with open(prompts_json_path, "r", encoding="utf-8") as f:
                    prompts_data = json.load(f)
                for p in prompts_data:
                    if isinstance(p, dict):
                        image_prompts.append(ImagePrompt(**p))
            else:
                # 如果也没有image_prompts.json，尝试从prompt_xxx.txt文件读取
                prompt_files = sorted(Path(project_dir).glob("prompt_*.txt"))
                for i, prompt_file in enumerate(prompt_files):
                    try:
                        with open(prompt_file, "r", encoding="utf-8") as f:
                            content = f.read()
                        prompt_text = ""
                        title = f"提示词 {i+1}"
                        lines = content.split('\n')
                        for line in lines:
                            if line.startswith("正向Prompt:"):
                                idx = content.find("正向Prompt:") + len("正向Prompt:")
                                end_idx = content.find("\n\nNegative Prompt:")
                                if end_idx == -1:
                                    end_idx = len(content)
                                prompt_text = content[idx:end_idx].strip()
                                break
                        
                        image_prompts.append(ImagePrompt(
                            prompt_id=f"prompt_{i:03d}",
                            board_section_id=f"section_{i+1:03d}",
                            title=title,
                            prompt=prompt_text,
                            negative_prompt="",
                            style=""
                        ))
                    except Exception as e:
                        pass
        
        # 如果仍然没有找到提示词，但有生成的图片和板书，重新生成提示词
        print(f"🔹 迁移检查: image_prompts={len(image_prompts)}, generated_images={len(st.session_state.generated_images)}, board_sections={len(st.session_state.board_sections)}, scripts={len(st.session_state.scripts)}")
        
        if not image_prompts and st.session_state.generated_images and st.session_state.board_sections and st.session_state.scripts:
            print("🔹 开始迁移：重新生成提示词")
            from backend.image_prompt_generator import ImagePromptGenerator
            
            lesson = st.session_state.lessons[0] if st.session_state.lessons else None
            if lesson:
                llm_settings = {
                    "api_key": st.session_state.llm_api_key,
                    "base_url": st.session_state.llm_base_url,
                    "model": st.session_state.llm_model
                }
                
                image_prompt_generator = ImagePromptGenerator(
                    api_key=llm_settings["api_key"],
                    base_url=llm_settings["base_url"],
                    model=llm_settings["model"]
                )
                
                try:
                    image_prompts = image_prompt_generator.generate_prompts(
                        getattr(lesson, 'title', ''),
                        st.session_state.board_sections,
                        st.session_state.scripts
                    )
                    print(f"🔹 迁移成功：生成了{len(image_prompts)}个提示词")
                    
                    output_dir = Path(st.session_state.output_dir)
                    image_prompt_generator.save_prompts(image_prompts, str(output_dir))
                    print(f"🔹 迁移提示词已保存到: {output_dir}")
                except Exception as e:
                    print(f"❌ 迁移失败: {e}")
                    # 如果迁移失败，从board_sections生成简单的提示词占位符
                    images_count = len(st.session_state.generated_images)
                    board_sections = st.session_state.board_sections
                    for i in range(images_count):
                        section_id = ""
                        title = f"提示词 {i+1}"
                        prompt_text = ""
                        
                        if i < len(board_sections):
                            section = board_sections[i]
                            section_id = section.get("section_id", f"section_{i+1:03d}")
                            title = section.get("title", title)
                            content = section.get("content", "")
                            prompt_text = content[:500]
                        
                        image_prompts.append(ImagePrompt(
                            prompt_id=f"prompt_{i:03d}",
                            board_section_id=section_id,
                            title=title,
                            prompt=prompt_text,
                            negative_prompt="",
                            style=""
                        ))
                    print(f"🔹 迁移降级：从板书生成了{len(image_prompts)}个占位符提示词")
        
        st.session_state.image_prompts = image_prompts
        
        lessons = []
        for lesson_data in state.get("lessons", []):
            lesson = type('Lesson', (), lesson_data)()
            # 确保topic属性存在
            if not hasattr(lesson, 'topic'):
                lesson.topic = ""
            lessons.append(lesson)
        st.session_state.lessons = lessons
        return True
    return False

def run_step(step, llm_settings, agnes_settings):
    if step == 1:
        with st.spinner("正在生成课程大纲..."):
            llm_client = LLMClient(llm_settings)
            lesson_manager = LessonManager(llm_client)
            
            title = st.session_state.lesson_title
            topic = st.session_state.lesson_topic
            duration = st.session_state.lesson_duration
            
            lesson = lesson_manager.create_lesson(title, topic, duration)
            
            if hasattr(st.session_state, 'lesson_full_content') and st.session_state.lesson_full_content:
                lesson.content = st.session_state.lesson_full_content
            
            st.session_state.lessons = [lesson]
            st.session_state.progress = {"step": 1, "message": "课程大纲已生成"}
        save_project_state()
        
    elif step == 2:
        with st.spinner("正在生成课件板书..."):
            llm_client = LLMClient(llm_settings)
            script_generator = ScriptGenerator(llm_client)
            
            lesson = st.session_state.lessons[0]
            board_sections = script_generator.generate_board_sections(lesson)
            st.session_state.board_sections = board_sections
            st.session_state.progress = {"step": 2, "message": "课件板书已生成"}
        save_project_state()
        
    elif step == 3:
        with st.spinner("正在生成讲解脚本..."):
            llm_client = LLMClient(llm_settings)
            script_generator = ScriptGenerator(llm_client)
            
            lesson = st.session_state.lessons[0]
            board_sections = st.session_state.board_sections
            scripts = script_generator.generate_scripts(lesson.title, board_sections)
            st.session_state.scripts = scripts
            st.session_state.progress = {"step": 3, "message": "讲解脚本已生成"}
        save_project_state()
        
    elif step == 4:
        with st.spinner("正在生成图片提示词..."):
            image_prompt_generator = ImagePromptGenerator()
            
            lesson = st.session_state.lessons[0]
            board_sections = st.session_state.board_sections
            scripts = st.session_state.scripts
            
            prompts = image_prompt_generator.generate_prompts(lesson.title, board_sections, scripts)
            st.session_state.image_prompts = prompts
            
            output_dir = Path(st.session_state.output_dir)
            image_prompt_generator.save_prompts(prompts, str(output_dir))
            
            st.session_state.progress = {"step": 4, "message": "图片提示词已生成"}
        save_project_state()
        
    elif step == 5:
        failed_images = st.session_state.get("failed_images", [])
        
        if failed_images:
            st.error(f"❌ 以下图片生成失败，已进入手动模式：")
            for idx, prompt_obj in failed_images:
                prompt_text = getattr(prompt_obj, 'prompt', prompt_obj) if not isinstance(prompt_obj, str) else prompt_obj
                st.write(f"图片 {idx+1}: {prompt_text[:50]}...")
            
            if st.button("🔄 重新生成失败的图片"):
                st.session_state.failed_images = []
                st.session_state.current_step = 5
                st.rerun()
            return
        else:
            with st.spinner("正在生成课件图片..."):
                agnes_client = AgnesClient(agnes_settings)
                
                prompts = st.session_state.image_prompts
                output_dir = Path(st.session_state.output_dir)
                images_dir = output_dir / "images"
                images_dir.mkdir(parents=True, exist_ok=True)
                
                # 使用字典存储，保留原始索引
                generated_images_dict = {}
                failed_list = []
                
                print(f"🔹 run_step(5): 开始生成图片, prompts数量={len(prompts)}, output_dir={output_dir}")
                
                for i, prompt_obj in enumerate(prompts):
                    prompt_text = getattr(prompt_obj, 'prompt', prompt_obj) if not isinstance(prompt_obj, str) else prompt_obj
                    img_path = agnes_client.generate_image(prompt_text, str(images_dir), i)
                    if img_path:
                        generated_images_dict[i] = str(Path(img_path).resolve())
                        print(f"   ✅ 图片{i+1}生成成功: {img_path}")
                    else:
                        failed_list.append((i, prompt_obj))
                        print(f"   ❌ 图片{i+1}生成失败")
                    
                    # 请求间隔
                    if i < len(prompts) - 1:
                        time.sleep(2)
                
                # 转换为列表，按索引排序，缺失的位置为空字符串
                generated_images = []
                for i in range(len(prompts)):
                    generated_images.append(generated_images_dict.get(i, ""))
                
                st.session_state.generated_images = generated_images
                print(f"🔹 run_step(5): 生成完成, generated_images数量={len([x for x in generated_images if x])}")
                
                if failed_list:
                    st.session_state.failed_images = failed_list
                    st.session_state.current_step = 5
                    st.error(f"❌ {len(failed_list)} 张图片经过3次重试仍生成失败，已切换为手动模式")
                    st.session_state.progress = {"step": 5, "message": f"图片生成失败({len(failed_list)}张)"}
                    save_project_state()
                    st.rerun()
                else:
                    st.session_state.progress = {"step": 5, "message": f"课件图片已生成（成功{len(generated_images)}/{len(prompts)}）"}
        save_project_state()
        
    elif step == 6:
        with st.spinner("正在生成语音..."):
            tts_client = TTSClient()
            
            scripts = st.session_state.scripts
            output_dir = Path(st.session_state.output_dir)
            audio_dir = output_dir / "audio"
            audio_dir.mkdir(parents=True, exist_ok=True)
            
            voice_path = st.session_state.selected_voice
            
            generated_audios = []
            for i, script in enumerate(scripts):
                text = script.get("text", script.get("content", ""))
                ref_text = ""
                
                voice_manager = VoiceManager()
                voices = voice_manager.get_voices()
                for v in voices:
                    if v.get("path") == voice_path:
                        ref_text = v.get("ref_text", "")
                        break
                
                audio_path = tts_client.generate_single_audio(
                    text, voice_path, str(audio_dir), i, ref_text
                )
                if audio_path:
                    generated_audios.append(str(Path(audio_path).resolve()))
                    st.session_state.progress = {"step": 6, "message": f"语音 {i+1}/{len(scripts)} 已生成"}
            
            st.session_state.generated_audios = generated_audios
            st.session_state.progress = {"step": 6, "message": "语音已生成"}
        save_project_state()
        
    elif step == 7:
        with st.spinner("正在合成视频..."):
            video_generator = VideoGenerator()
            
            images = st.session_state.generated_images
            audios = st.session_state.generated_audios
            output_dir = Path(st.session_state.output_dir)
            
            print(f"🔹 run_step(7): 开始合成视频, images数量={len(images)}, audios数量={len(audios)}, output_dir={output_dir}")
            
            final_video = video_generator.generate_video(images, audios, str(output_dir))
            if final_video:
                st.session_state.final_video = str(Path(final_video).resolve())
                st.session_state.progress = {"step": 7, "message": "视频合成完成"}
                print(f"   ✅ 视频合成成功: {final_video}")
            else:
                st.error("❌ 视频合成失败，请检查图片和音频文件")
                st.session_state.final_video = ""
                st.session_state.progress = {"step": 7, "message": "视频合成失败"}
                print(f"   ❌ 视频合成失败")
        save_project_state()

def regenerate_audio(index, llm_settings):
    tts_client = TTSClient()
    
    scripts = st.session_state.scripts
    output_dir = Path(st.session_state.output_dir)
    audio_dir = output_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    
    voice_path = st.session_state.selected_voice
    
    script = scripts[index]
    text = st.session_state.modified_script.get(index, script.get("text", script.get("content", "")))
    
    ref_text = ""
    voice_manager = VoiceManager()
    voices = voice_manager.get_voices()
    for v in voices:
        if v.get("path") == voice_path:
            ref_text = v.get("ref_text", "")
            break
    
    audio_path = tts_client.generate_single_audio(
        text, voice_path, str(audio_dir), index, ref_text
    )
    
    if audio_path:
        st.session_state.generated_audios[index] = audio_path
        save_project_state()
        st.success(f"语音 {index+1} 已重新生成")

def regenerate_image(index, agnes_settings):
    agnes_client = AgnesClient(agnes_settings)
    
    prompts = st.session_state.image_prompts
    output_dir = Path(st.session_state.output_dir)
    images_dir = output_dir / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    
    prompt = st.session_state.modified_prompt.get(index, prompts[index].prompt)
    
    img_path = agnes_client.generate_image(prompt, str(images_dir), index)
    
    if img_path:
        st.session_state.generated_images[index] = str(Path(img_path).resolve())
        save_project_state()
        st.success(f"图片 {index+1} 已重新生成")

def main():
    st.set_page_config(page_title="教学视频生成器", layout="wide")
    
    from backend.config_manager import ConfigManager
    config_mgr = ConfigManager()
    
    if not st.session_state.llm_api_key:
        llm_settings = config_mgr.get_llm_settings()
        st.session_state.llm_api_key = llm_settings.get("api_key", "")
        st.session_state.llm_base_url = llm_settings.get("base_url", "")
        st.session_state.llm_model = llm_settings.get("model", "")
    
    if not st.session_state.agnes_api_key:
        agnes_settings = config_mgr.get_agnes_settings()
        st.session_state.agnes_api_key = agnes_settings.get("api_key", "")
        st.session_state.agnes_base_url = agnes_settings.get("base_url", "")
        st.session_state.agnes_model = agnes_settings.get("model", "")
    
    st.title("🎬 教学视频生成器")
    
    st.session_state.active_tab = st.session_state.get("active_tab", "新建项目")
    
    tab1, tab2 = st.tabs(["新建项目", "历史项目"])
    
    with tab1:
        pass
        
        with st.sidebar:
            st.header("⚙️ API 设置")
            
            with st.expander("LLM 设置"):
                st.session_state.llm_api_key = st.text_input(
                    "LLM API Key",
                    value=st.session_state.llm_api_key,
                    type="password",
                    help="你的LLM服务商API密钥"
                )
                st.session_state.llm_base_url = st.text_input(
                    "LLM Base URL",
                    value=st.session_state.llm_base_url,
                    help="LLM服务地址"
                )
                st.session_state.llm_model = st.text_input(
                    "LLM Model",
                    value=st.session_state.llm_model,
                    help="使用的LLM模型名称"
                )
                
                col_llm_test, col_llm_save = st.columns(2)
                with col_llm_test:
                    if st.button("🔗 测试连接", key="test_llm"):
                        from backend.config_manager import ConfigManager
                        config_mgr = ConfigManager()
                        success, msg = config_mgr.test_llm_connection(
                            st.session_state.llm_api_key,
                            st.session_state.llm_base_url,
                            st.session_state.llm_model
                        )
                        if success:
                            st.success(msg)
                        else:
                            st.error(msg)
                with col_llm_save:
                    if st.button("💾 保存设置", key="save_llm"):
                        from backend.config_manager import ConfigManager
                        config_mgr = ConfigManager()
                        config_mgr.save_llm_settings({
                            "api_key": st.session_state.llm_api_key,
                            "base_url": st.session_state.llm_base_url,
                            "model": st.session_state.llm_model
                        })
                        st.success("✅ LLM设置已保存")
            
            with st.expander("Agnes AI 设置"):
                st.session_state.agnes_api_key = st.text_input(
                    "Agnes API Key",
                    value=st.session_state.agnes_api_key,
                    type="password",
                    help="你的Agnes AI API密钥"
                )
                st.session_state.agnes_base_url = st.text_input(
                    "Agnes Base URL",
                    value=st.session_state.agnes_base_url,
                    help="完整地址示例：https://apihub.agnes-ai.com/v1/images/generations   只输入到 /v1 也会自动补全"
                )
                st.caption("💡 完整格式：`https://apihub.agnes-ai.com/v1/images/generations`")
                st.caption("💡 简化格式：`https://apihub.agnes-ai.com/v1`（系统自动补全剩余路径）")
                st.session_state.agnes_model = st.text_input(
                    "Agnes Model ID",
                    value=st.session_state.agnes_model,
                    help="Agnes AI模型ID"
                )
                
                col_agnes_test, col_agnes_save = st.columns(2)
                with col_agnes_test:
                    if st.button("🔗 测试连接", key="test_agnes"):
                        if not st.session_state.agnes_api_key:
                            st.error("❌ 请先输入API Key")
                        elif not st.session_state.agnes_base_url:
                            st.error("❌ 请先输入Base URL")
                        else:
                            try:
                                from backend.image_generator import ImageGenerator
                                import io
                                
                                base_url = st.session_state.agnes_base_url
                                if "/images/generations" not in base_url:
                                    if base_url.endswith("/"):
                                        api_url = base_url + "images/generations"
                                    else:
                                        api_url = base_url + "/images/generations"
                                else:
                                    api_url = base_url
                                
                                with st.spinner("正在测试生成一张小图..."):
                                    generator = ImageGenerator(
                                        api_key=st.session_state.agnes_api_key,
                                        api_url=api_url,
                                        model=st.session_state.agnes_model
                                    )
                                    test_img = generator.generate("一个简单的测试图片，纯白色背景", size="256x256")
                                    
                                    if test_img:
                                        buf = io.BytesIO()
                                        test_img.save(buf, format='PNG')
                                        buf.seek(0)
                                        st.success("✅ Agnes AI连接成功！测试图片生成如下：")
                                        st.image(buf, caption="测试生成图片 (256x256)", width=200)
                                    else:
                                        st.error("❌ 图片生成失败，返回为空")
                            except Exception as e:
                                error_msg = str(e)
                                if "NameResolutionError" in error_msg or "getaddrinfo failed" in error_msg:
                                    st.error("❌ 域名解析失败，请检查Base URL是否正确")
                                elif "401" in error_msg:
                                    st.error("❌ API密钥无效（401错误）")
                                elif "403" in error_msg:
                                    st.error("❌ 无访问权限（403错误）")
                                elif "429" in error_msg:
                                    st.error("❌ 请求频率超限（429错误）")
                                else:
                                    st.error(f"❌ 连接失败: {error_msg[:200]}")
                with col_agnes_save:
                    if st.button("💾 保存设置", key="save_agnes"):
                        from backend.config_manager import ConfigManager
                        config_mgr = ConfigManager()
                        config_mgr.save_agnes_settings({
                            "api_key": st.session_state.agnes_api_key,
                            "base_url": st.session_state.agnes_base_url,
                            "model": st.session_state.agnes_model
                        })
                        st.success("✅ Agnes AI设置已保存")
            
            st.divider()
            
            st.header("🎤 声音模板管理")
            
            st.subheader("录音采集")
            
            prompts = [
                "大家好，欢迎来到我的课程，希望能给大家带来帮助。",
                "今天天气真不错，我们一起来学习新知识吧。",
                "这是一个语音样本，请按照正常语速朗读。",
                "你好，很高兴认识你，让我们开始今天的学习。",
                "大家好，我是你们的老师，今天我们学习新知识。",
                "欢迎收听本课程，希望大家能够有所收获。",
                "大家好，今天我要给大家讲解一个重要的知识点。",
                "你好，这是我的声音，请仔细聆听并模仿。"
            ]
            if "recording_prompt" not in st.session_state:
                import random
                st.session_state.recording_prompt = random.choice(prompts)
            
            import streamlit.components.v1 as components
            
            html_code = """
            <div id="recorder-container">
                <div style="padding:15px;background:#f0f8ff;border-radius:8px;margin-bottom:15px;">
                    <div style="font-size:14px;color:#666;margin-bottom:5px;">请对照以下内容进行录音：</div>
                    <div id="promptText" style="font-size:18px;font-weight:bold;color:#333;"></div>
                </div>
                
                <button id="recBtn" style="width:100%;padding:14px;font-size:18px;border-radius:10px;background:#4CAF50;color:white;border:none;cursor:pointer;font-weight:bold;transition:all 0.3s;">🎤 开始录音</button>
                
                <div id="statusDiv" style="margin-top:15px;text-align:center;">
                    <div id="statusText" style="font-size:14px;color:#666;">点击按钮开始录音</div>
                    <div id="timer" style="font-size:24px;font-weight:bold;color:#333;margin-top:5px;display:none;">00:00</div>
                </div>
                
                <canvas id="waveCanvas" width="300" height="80" style="width:100%;height:80px;margin-top:15px;border-radius:8px;background:#f5f5f5;display:none;"></canvas>
                
                <audio id="audioPlayer" controls style="width:100%;margin-top:15px;display:none;"></audio>
                
                <div id="downloadArea" style="margin-top:15px;display:none;">
                    <button id="downloadBtn" style="width:100%;padding:12px;font-size:16px;border-radius:8px;background:#2196F3;color:white;border:none;cursor:pointer;font-weight:bold;">💾 下载录音文件</button>
                </div>
            </div>
            
            <script>
            (function() {
                var promptText = document.getElementById('promptText');
                var btn = document.getElementById('recBtn');
                var statusText = document.getElementById('statusText');
                var timer = document.getElementById('timer');
                var canvas = document.getElementById('waveCanvas');
                var ctx = canvas.getContext('2d');
                var audioPlayer = document.getElementById('audioPlayer');
                var downloadArea = document.getElementById('downloadArea');
                var downloadBtn = document.getElementById('downloadBtn');
                
                var isRecording = false;
                var startTime;
                var timerInterval;
                var audioContext;
                var analyser;
                var dataArray;
                var animationId;
                var audioBlob = null;
                
                var recordingStream = null;
                var scriptProcessor = null;
                var recordedBuffers = [];
                
                var SAMPLE_RATE = 22050;
                
                var prompts = [
                    "大家好，欢迎来到我的课程，希望能给大家带来帮助。",
                    "今天天气真不错，我们一起来学习新知识吧。",
                    "这是一个语音样本，请按照正常语速朗读。",
                    "你好，很高兴认识你，让我们开始今天的学习。",
                    "大家好，我是你们的老师，今天我们学习新知识。",
                    "欢迎收听本课程，希望大家能够有所收获。",
                    "大家好，今天我要给大家讲解一个重要的知识点。",
                    "你好，这是我的声音，请仔细聆听并模仿。"
                ];
                promptText.textContent = prompts[Math.floor(Math.random() * prompts.length)];
                
                btn.onclick = function() {
                    if (!isRecording) {
                        startRecording();
                    } else {
                        stopRecording();
                    }
                };
                
                downloadBtn.onclick = function() {
                    if (audioBlob) {
                        var link = document.createElement('a');
                        link.href = URL.createObjectURL(audioBlob);
                        link.download = 'voice_sample.wav';
                        link.click();
                        statusText.textContent = '✅ 录音已保存，请在下方上传区域选择该文件';
                    }
                };
                
                async function startRecording() {
                    try {
                        recordingStream = await navigator.mediaDevices.getUserMedia({ 
                            audio: { 
                                sampleRate: SAMPLE_RATE,
                                channelCount: 1,
                                echoCancellation: true,
                                noiseSuppression: true
                            } 
                        });
                        
                        audioContext = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: SAMPLE_RATE });
                        
                        var source = audioContext.createMediaStreamSource(recordingStream);
                        
                        analyser = audioContext.createAnalyser();
                        analyser.fftSize = 256;
                        var bufferLength = analyser.frequencyBinCount;
                        dataArray = new Uint8Array(bufferLength);
                        
                        scriptProcessor = audioContext.createScriptProcessor(4096, 1, 1);
                        recordedBuffers = [];
                        
                        scriptProcessor.onaudioprocess = function(e) {
                            var channelData = e.inputBuffer.getChannelData(0);
                            recordedBuffers.push(new Float32Array(channelData));
                        };
                        
                        source.connect(analyser);
                        analyser.connect(scriptProcessor);
                        scriptProcessor.connect(audioContext.destination);
                        
                        isRecording = true;
                        startTime = Date.now();
                        
                        btn.textContent = '⏹️ 停止录音';
                        btn.style.background = '#e53935';
                        statusText.textContent = '🎙️ 正在录音...';
                        timer.style.display = 'block';
                        canvas.style.display = 'block';
                        
                        updateTimer();
                        drawWave();
                    } catch (err) {
                        statusText.textContent = '❌ 无法访问麦克风，请检查权限设置';
                        console.error(err);
                    }
                }
                
                function stopRecording() {
                    try {
                        isRecording = false;
                        
                        if (recordingStream) {
                            recordingStream.getTracks().forEach(function(track) { 
                                track.stop(); 
                            });
                            recordingStream = null;
                        }
                        
                        if (scriptProcessor) {
                            scriptProcessor.disconnect();
                            scriptProcessor = null;
                        }
                        
                        if (analyser) {
                            analyser.disconnect();
                        }
                        
                        cancelAnimationFrame(animationId);
                        clearInterval(timerInterval);
                        
                        if (recordedBuffers.length > 0) {
                            var totalLength = 0;
                            for (var i = 0; i < recordedBuffers.length; i++) {
                                totalLength += recordedBuffers[i].length;
                            }
                            
                            var audioData = new Float32Array(totalLength);
                            var offset = 0;
                            for (var i = 0; i < recordedBuffers.length; i++) {
                                audioData.set(recordedBuffers[i], offset);
                                offset += recordedBuffers[i].length;
                            }
                            
                            audioBlob = encodeWAV(audioData, SAMPLE_RATE);
                            var objectUrl = URL.createObjectURL(audioBlob);
                            audioPlayer.src = objectUrl;
                            audioPlayer.style.display = 'block';
                            downloadArea.style.display = 'block';
                            statusText.textContent = '录音完成！';
                        }
                        
                        if (audioContext) {
                            audioContext.close();
                            audioContext = null;
                        }
                    } catch (err) {
                        statusText.textContent = '❌ 录音处理失败';
                        console.error('Error stopping recording:', err);
                    }
                    
                    btn.textContent = '🎤 开始录音';
                    btn.style.background = '#4CAF50';
                }
                
                function encodeWAV(samples, sampleRate) {
                    var buffer = new ArrayBuffer(44 + samples.length * 2);
                    var view = new DataView(buffer);
                    
                    function writeString(view, offset, string) {
                        for (var i = 0; i < string.length; i++) {
                            view.setUint8(offset + i, string.charCodeAt(i));
                        }
                    }
                    
                    writeString(view, 0, 'RIFF');
                    view.setUint32(4, 36 + samples.length * 2, true);
                    writeString(view, 8, 'WAVE');
                    writeString(view, 12, 'fmt ');
                    view.setUint32(16, 16, true);
                    view.setUint16(20, 1, true);
                    view.setUint16(22, 1, true);
                    view.setUint32(24, sampleRate, true);
                    view.setUint32(28, sampleRate * 2, true);
                    view.setUint16(32, 2, true);
                    view.setUint16(34, 16, true);
                    writeString(view, 36, 'data');
                    view.setUint32(40, samples.length * 2, true);
                    
                    var offset = 44;
                    for (var i = 0; i < samples.length; i++) {
                        var s = Math.max(-1, Math.min(1, samples[i]));
                        view.setInt16(offset, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
                        offset += 2;
                    }
                    
                    return new Blob([view], { type: 'audio/wav' });
                }
                
                function updateTimer() {
                    timerInterval = setInterval(function() {
                        var elapsed = Date.now() - startTime;
                        var seconds = Math.floor(elapsed / 1000);
                        var minutes = Math.floor(seconds / 60);
                        seconds = seconds % 60;
                        timer.textContent = minutes.toString().padStart(2, '0') + ':' + seconds.toString().padStart(2, '0');
                        
                        if (seconds > 30) {
                            stopRecording();
                            statusText.textContent = '⚠️ 录音时长超过30秒，已自动停止';
                        }
                    }, 1000);
                }
                
                function drawWave() {
                    if (!isRecording || !analyser) return;
                    
                    try {
                        analyser.getByteFrequencyData(dataArray);
                        
                        ctx.clearRect(0, 0, canvas.width, canvas.height);
                        
                        var barWidth = (canvas.width / dataArray.length) * 2.5;
                        var barHeight;
                        var x = 0;
                        
                        for (var i = 0; i < dataArray.length; i++) {
                            barHeight = dataArray[i] / 2;
                            ctx.fillStyle = '#4CAF50';
                            ctx.fillRect(x, canvas.height - barHeight, barWidth, barHeight);
                            x += barWidth + 1;
                        }
                    } catch (err) {
                        console.error('Error drawing wave:', err);
                    }
                    
                    animationId = requestAnimationFrame(drawWave);
                }
            })();
            </script>
            """
            
            components.html(html_code, height=400)
            
            st.subheader("上传声音模板")
            uploaded_voice = st.file_uploader(
                "上传声音模板（WAV，3-30秒）",
                type=["wav"],
                key="voice_uploader"
            )
            
            if uploaded_voice:
                voice_name = st.text_input("声音名称", value="默认声音")
                voice_desc = st.text_area("声音描述", value="")
                ref_text = st.text_input("参考语音内容", value="", help="请输入您上传的参考录音中说的文字内容，这有助于提高语音合成质量")
                
                if st.button("保存声音模板"):
                    if not ref_text.strip():
                        st.error("❌ 请输入参考语音内容")
                    else:
                        try:
                            voice_manager = VoiceManager()
                            temp_path = f"data/uploads/{int(time.time())}.wav"
                            with open(temp_path, "wb") as f:
                                f.write(uploaded_voice.getbuffer())
                            
                            metadata = voice_manager.upload_voice(temp_path, voice_name, voice_desc, ref_text)
                            st.success(f"✅ 声音模板已保存：{voice_name}")
                            os.remove(temp_path)
                        except Exception as e:
                            st.error(f"保存失败: {str(e)}")
            
            st.divider()
            
            voice_manager = VoiceManager()
            voices = voice_manager.get_voices()
            
            if voices:
                st.subheader("选择声音模板")
                voice_options = {v["name"]: v["path"] for v in voices}
                selected_voice_name = st.selectbox(
                    "选择一个声音模板",
                    options=list(voice_options.keys()),
                    key="voice_selector"
                )
                st.session_state.selected_voice = voice_options[selected_voice_name]
            
            if st.session_state.selected_voice:
                st.audio(st.session_state.selected_voice)
            
            st.divider()
            
            st.subheader("删除声音模板")
            if voices:
                delete_voice_name = st.selectbox(
                    "选择要删除的声音模板",
                    options=[v["name"] for v in voices],
                    key="voice_delete_selector"
                )
                if st.button("删除声音模板"):
                    try:
                        voice_manager.delete_voice(delete_voice_name)
                        st.success(f"✅ 声音模板已删除：{delete_voice_name}")
                    except Exception as e:
                        st.error(f"删除失败: {str(e)}")
            
            st.divider()
            
            with st.expander("🎙️ F5-TTS 设置"):
                from backend.config_manager import ConfigManager
                config_mgr = ConfigManager()
                saved_tts_settings = config_mgr.get_tts_settings()
                
                default_model_path = saved_tts_settings.get("model_path", os.getenv("F5_TTS_MODEL_PATH", "models/f5tts/model_1250000.safetensors"))
                default_vocoder_path = saved_tts_settings.get("vocoder_path", os.getenv("F5_TTS_VOCODER_PATH", "models/vocos-mel-24khz"))
                default_speed = saved_tts_settings.get("speed", float(os.getenv("F5_TTS_SPEED", "1.0")))
                
                tts_model_path = st.text_input(
                    "模型文件路径",
                    value=default_model_path,
                    help="F5-TTS主模型文件路径 (.safetensors)"
                )
                tts_vocoder_path = st.text_input(
                    "Vocoder路径",
                    value=default_vocoder_path,
                    help="Vocos Vocoder模型目录路径"
                )
                tts_speed = st.slider(
                    "语速",
                    min_value=0.5,
                    max_value=2.0,
                    value=float(default_speed),
                    step=0.1,
                    help="语音合成速度，1.0为正常语速"
                )
                
                col_tts_status, col_tts_save = st.columns(2)
                with col_tts_status:
                    if st.button("🔍 检查状态", key="check_tts"):
                        try:
                            tts_client = TTSClient()
                            model_info = tts_client.check_model_files()
                            device_info = tts_client.get_device_info()
                            
                            if model_info["model_exists"]:
                                st.success("✅ 主模型已找到")
                            else:
                                st.error("❌ 主模型未找到")
                                st.caption(f"路径: {model_info['model_path']}")
                            
                            if model_info["vocoder_exists"]:
                                st.success("✅ Vocoder已找到")
                            else:
                                st.error("❌ Vocoder未找到")
                                st.caption(f"路径: {model_info['vocoder_path']}")
                            
                            st.info(f"💻 运行设备: {device_info['device'].upper()}")
                            st.info(f"⚡ NFE步数: {device_info['nfe_step']}")
                        except Exception as e:
                            st.error(f"❌ 检查失败: {str(e)[:200]}")
                with col_tts_save:
                    if st.button("💾 保存设置", key="save_tts"):
                        from backend.config_manager import ConfigManager
                        config_mgr = ConfigManager()
                        config_mgr.save_tts_settings({
                            "model_path": tts_model_path,
                            "vocoder_path": tts_vocoder_path,
                            "speed": tts_speed
                        })
                        st.success("✅ TTS设置已保存")
                
                st.caption("💡 模型下载地址: https://hf-mirror.com/SWivid/F5-TTS")
            
            with st.expander("🧪 TTS 测试"):
                st.caption("在生成视频前先测试语音合成是否正常")
                
                if not st.session_state.selected_voice:
                    st.warning("⚠️ 请先选择声音模板")
                else:
                    test_text = st.text_area(
                        "测试文本",
                        value="大家好，欢迎来到今天的课程，我们一起来学习新知识。",
                        height=100,
                        key="tts_test_text"
                    )
                    
                    voice_manager = VoiceManager()
                    voices = voice_manager.get_voices()
                    test_ref_text = ""
                    for v in voices:
                        if v.get("path") == st.session_state.selected_voice:
                            test_ref_text = v.get("ref_text", "")
                            break
                    
                    if test_ref_text:
                        st.info(f"📝 参考文本: {test_ref_text}")
                    else:
                        st.warning("⚠️ 当前声音模板没有参考文本，可能导致合成无声")
                    
                    if st.button("🔊 生成测试音频", key="test_tts_btn"):
                        if not test_ref_text.strip():
                            st.error("❌ 请先为声音模板设置参考语音内容")
                        else:
                            with st.spinner("正在生成测试音频..."):
                                try:
                                    tts_client = TTSClient()
                                    test_output_dir = Path("data/temp/tts_test")
                                    test_output_dir.mkdir(parents=True, exist_ok=True)
                                    test_output_path = str(test_output_dir / "test_output.wav")
                                    
                                    audio_path = tts_client.generate_single_audio(
                                        test_text,
                                        st.session_state.selected_voice,
                                        str(test_output_dir),
                                        999,
                                        test_ref_text,
                                        tts_speed
                                    )
                                    
                                    if audio_path and os.path.exists(audio_path):
                                        file_size = os.path.getsize(audio_path) / 1024
                                        st.success(f"✅ 测试音频生成成功！({file_size:.1f} KB)")
                                        st.audio(audio_path)
                                    else:
                                        st.error("❌ 音频生成失败，请检查配置")
                                except Exception as e:
                                    st.error(f"❌ 测试失败: {str(e)[:300]}")
        
        if st.session_state.lessons:
            lesson = st.session_state.lessons[0]
            st.subheader(f"📝 {lesson.title}")
            st.write(f"**主题**: {lesson.topic}")
            st.write(f"**预计时长**: {lesson.estimated_duration}分钟")
            
            progress = st.session_state.progress
            st.progress(progress["step"] / 7)
            st.write(f"当前进度: {progress['message']}")
            
            if st.button("🆕 新建项目（清空当前）", key="new_project_btn"):
                st.session_state.lessons = []
                st.session_state.board_sections = []
                st.session_state.scripts = []
                st.session_state.image_prompts = []
                st.session_state.generated_images = []
                st.session_state.generated_audios = []
                st.session_state.final_video = ""
                st.session_state.lesson_id = None
                st.session_state.output_dir = ""
                st.session_state.current_step = 0
                st.session_state.mode = "auto"
                st.session_state.progress = {"step": 0, "message": "准备开始"}
                st.session_state.lesson_title = ""
                st.session_state.lesson_topic = ""
                st.session_state.lesson_full_content = ""
                st.session_state.lesson_duration = 15
                st.session_state.doc_parsed = False
                st.session_state.uploaded_doc = None
                st.session_state.failed_images = []
                st.rerun()
            
            if st.session_state.current_step >= 2:
                st.subheader("📊 课件板书")
                for i, section in enumerate(st.session_state.board_sections):
                    st.markdown(f"### {section.get('title', '')}")
                    st.text_area(
                        f"板书内容 {i+1}",
                        value=st.session_state.modified_board.get(i, section.get('content', '')),
                        key=f"board_{i}",
                        height=200
                    )
                    if st.session_state.modified_board.get(i) != section.get('content', ''):
                        st.session_state.modified_board[i] = st.session_state[f"board_{i}"]
            
            if st.session_state.current_step >= 3:
                st.subheader("📜 讲解脚本")
                for i, script in enumerate(st.session_state.scripts):
                    st.markdown(f"### 脚本 {i+1}")
                    st.text_area(
                        f"脚本内容 {i+1}",
                        value=st.session_state.modified_script.get(i, script.get('text', script.get('content', ''))),
                        key=f"script_{i}",
                        height=150
                    )
                    if st.session_state.modified_script.get(i) != script.get('text', script.get('content', '')):
                        st.session_state.modified_script[i] = st.session_state[f"script_{i}"]
            
            if st.session_state.current_step >= 4:
                st.subheader("🎨 图片提示词")
                for i, prompt_obj in enumerate(st.session_state.image_prompts):
                    st.markdown(f"### 提示词 {i+1}")
                    st.text_area(
                        f"图片提示词 {i+1}",
                        value=st.session_state.modified_prompt.get(i, prompt_obj.prompt),
                        key=f"prompt_{i}",
                        height=120
                    )
                    if st.session_state.modified_prompt.get(i) != prompt_obj.prompt:
                        st.session_state.modified_prompt[i] = st.session_state[f"prompt_{i}"]
            
            if st.session_state.current_step >= 5:
                st.subheader("🖼️ 生成的图片")
                prompts_count = len(st.session_state.image_prompts)
                generated_images = st.session_state.generated_images
                
                for i in range(prompts_count):
                    img_path = generated_images[i] if i < len(generated_images) else ""
                    if img_path and os.path.exists(img_path):
                        st.image(img_path, caption=f"图片 {i+1}")
                    else:
                        st.write(f"图片 {i+1}: ❌ 未生成")
                    
                    prompt_text = st.session_state.modified_prompt.get(i, st.session_state.image_prompts[i].prompt)
                    st.text_input(
                        f"图片提示词 {i+1}",
                        value=prompt_text,
                        key=f"prompt_img_{i}"
                    )
                    if st.session_state.modified_prompt.get(i) != st.session_state.image_prompts[i].prompt:
                        st.session_state.modified_prompt[i] = st.session_state[f"prompt_img_{i}"]
                    if st.button(f"重新生成图片 {i+1}", key=f"regenerate_image_{i}"):
                        regenerate_image(i, {
                            "api_key": st.session_state.agnes_api_key,
                            "base_url": st.session_state.agnes_base_url
                        })
            
            if st.session_state.current_step >= 6:
                st.subheader("🔊 生成的语音")
                for i, audio_path in enumerate(st.session_state.generated_audios):
                    if os.path.exists(audio_path):
                        st.audio(audio_path, format="audio/wav")
                        if st.button(f"重新生成语音 {i+1}", key=f"regenerate_audio_{i}"):
                            regenerate_audio(i, {
                                "api_key": st.session_state.llm_api_key,
                                "base_url": st.session_state.llm_base_url,
                                "model": st.session_state.llm_model
                            })
            
            if st.session_state.final_video and os.path.exists(st.session_state.final_video):
                st.subheader("🎬 最终视频")
                st.video(st.session_state.final_video)
                
                col_download, col_regen = st.columns(2)
                with col_download:
                    with open(st.session_state.final_video, "rb") as f:
                        video_bytes = f.read()
                    st.download_button(
                        "下载视频",
                        video_bytes,
                        file_name=f"{lesson.title}.mp4",
                        mime="video/mp4",
                        key="download_video"
                    )
                with col_regen:
                    if st.button("🔄 重新合成视频", key="regenerate_video"):
                        run_step(7, {
                            "api_key": st.session_state.llm_api_key,
                            "base_url": st.session_state.llm_base_url,
                            "model": st.session_state.llm_model
                        }, {
                            "api_key": st.session_state.agnes_api_key,
                            "base_url": st.session_state.agnes_base_url
                        })
                        st.rerun()
            
            if st.session_state.mode == "auto":
                if st.session_state.current_step < 7:
                    if st.button("继续自动生成"):
                        for step in range(st.session_state.current_step + 1, 8):
                            run_step(step, {
                                "api_key": st.session_state.llm_api_key,
                                "base_url": st.session_state.llm_base_url,
                                "model": st.session_state.llm_model
                            }, {
                                "api_key": st.session_state.agnes_api_key,
                                "base_url": st.session_state.agnes_base_url
                            })
                            st.session_state.current_step = step
                        st.rerun()
            else:
                steps = [
                    (1, "生成课程大纲"),
                    (2, "生成课件板书"),
                    (3, "生成讲解脚本"),
                    (4, "生成图片提示词"),
                    (5, "生成课件图片"),
                    (6, "生成语音"),
                    (7, "合成视频")
                ]
                
                for step_num, step_name in steps:
                    if step_num > st.session_state.current_step:
                        if st.button(f"执行: {step_name}"):
                            run_step(step_num, {
                                "api_key": st.session_state.llm_api_key,
                                "base_url": st.session_state.llm_base_url,
                                "model": st.session_state.llm_model
                            }, {
                                "api_key": st.session_state.agnes_api_key,
                                "base_url": st.session_state.agnes_base_url
                            })
                            st.session_state.current_step = step_num
                            st.rerun()
        
        else:
            st.subheader("📋 新建课程")
            
            uploaded_files = st.file_uploader(
                "上传课程文档（支持TXT、Markdown、Word、PPT、HTML，可多选）",
                type=["txt", "md", "docx", "pptx", "html"],
                key="doc_uploader",
                accept_multiple_files=True
            )
            
            if uploaded_files:
                st.info(f"已上传 {len(uploaded_files)} 个文件，点击'批量生成'后按顺序处理")
                
                if "uploaded_files_queue" not in st.session_state:
                    st.session_state.uploaded_files_queue = []
                
                parsed_docs = []
                
                for uploaded_file in uploaded_files:
                    try:
                        from backend.document_parser import DocumentParser
                        
                        temp_dir = Path("data/uploads")
                        temp_dir.mkdir(parents=True, exist_ok=True)
                        temp_path = temp_dir / f"upload_{int(time.time())}_{uploaded_file.name}"
                        
                        with open(temp_path, "wb") as f:
                            f.write(uploaded_file.getbuffer())
                        
                        parser = DocumentParser()
                        doc = parser.parse(str(temp_path))
                        
                        st.success(f"✅ 文档解析成功：{doc.title}")
                        st.write(f"共解析出 {len(doc.sections)} 个章节")
                        
                        full_content = parser.get_plain_text(doc)
                        lesson_topic_preview = full_content[:300] + "..." if len(full_content) > 300 else full_content
                        
                        from backend.course_divider import CourseDivider
                        divider = CourseDivider()
                        lessons = divider.divide_course(doc, max_lesson_duration=900)
                        lesson_duration = max(5, min(60, lessons[0].estimated_duration // 60)) if lessons else 15
                        
                        parsed_docs.append({
                            "title": doc.title,
                            "topic": lesson_topic_preview,
                            "full_content": full_content,
                            "duration": lesson_duration,
                            "file_name": uploaded_file.name
                        })
                        
                        with st.expander(f"查看文档内容 - {doc.title}"):
                            for section in doc.sections[:5]:
                                st.markdown(f"**{section.title}**")
                                st.write(section.content[:200] + "..." if len(section.content) > 200 else section.content)
                                if section.subsections:
                                    for sub in section.subsections[:3]:
                                        st.write(f"  - {sub.title}")
                        
                    except Exception as e:
                        st.error(f"文档解析失败 {uploaded_file.name}：{str(e)}")
                
                st.session_state.uploaded_files_queue = parsed_docs
                st.session_state.doc_parsed = len(parsed_docs) > 0
                
                if len(parsed_docs) > 0:
                    first_doc = parsed_docs[0]
                    st.session_state.lesson_title = first_doc["title"]
                    st.session_state.lesson_topic = first_doc["topic"]
                    st.session_state.lesson_full_content = first_doc["full_content"]
                    st.session_state.lesson_duration = first_doc["duration"]
            
            if st.button("🆕 新建课程（清空当前项目）"):
                st.session_state.lessons = []
                st.session_state.board_sections = []
                st.session_state.scripts = []
                st.session_state.image_prompts = []
                st.session_state.generated_images = []
                st.session_state.generated_audios = []
                st.session_state.final_video = ""
                st.session_state.lesson_id = None
                st.session_state.output_dir = ""
                st.session_state.current_step = 0
                st.session_state.mode = "auto"
                st.session_state.progress = {"step": 0, "message": "准备开始"}
                st.session_state.lesson_title = ""
                st.session_state.lesson_topic = ""
                st.session_state.lesson_full_content = ""
                st.session_state.lesson_duration = 15
                st.session_state.doc_parsed = False
                st.session_state.uploaded_doc = None
                st.session_state.failed_images = []
                st.rerun()
            
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🚀 开始自动生成"):
                    if not st.session_state.lesson_title:
                        st.error("请先上传文档")
                    elif not st.session_state.lesson_topic:
                        st.error("文档解析失败，请检查文件格式")
                    elif not st.session_state.selected_voice:
                        st.error("请选择一个声音模板")
                    else:
                        lesson_id = f"lesson_{int(time.time())}"
                        output_dir = Path(f"output/{lesson_id}")
                        output_dir.mkdir(parents=True, exist_ok=True)
                        st.session_state.output_dir = str(output_dir)
                        st.session_state.lesson_id = lesson_id
                        st.session_state.current_step = 0
                        st.session_state.mode = "auto"
                        st.session_state.current_queue_index = 0
                        
                        for step in range(1, 8):
                            run_step(step, {
                                "api_key": st.session_state.llm_api_key,
                                "base_url": st.session_state.llm_base_url,
                                "model": st.session_state.llm_model
                            }, {
                                "api_key": st.session_state.agnes_api_key,
                                "base_url": st.session_state.agnes_base_url
                            })
                            st.session_state.current_step = step
                            
                            # 如果有队列且当前是最后一步，处理下一个文档
                            if step == 7 and "uploaded_files_queue" in st.session_state:
                                queue = st.session_state.uploaded_files_queue
                                if st.session_state.current_queue_index < len(queue) - 1:
                                    st.session_state.current_queue_index += 1
                                    next_doc = queue[st.session_state.current_queue_index]
                                    st.session_state.lesson_title = next_doc["title"]
                                    st.session_state.lesson_topic = next_doc["topic"]
                                    st.session_state.lesson_full_content = next_doc["full_content"]
                                    st.session_state.lesson_duration = next_doc["duration"]
                                    
                                    lesson_id = f"lesson_{int(time.time())}"
                                    output_dir = Path(f"output/{lesson_id}")
                                    output_dir.mkdir(parents=True, exist_ok=True)
                                    st.session_state.output_dir = str(output_dir)
                                    st.session_state.lesson_id = lesson_id
                                    st.session_state.current_step = 0
                                    
                                    for step2 in range(1, 8):
                                        run_step(step2, {
                                            "api_key": st.session_state.llm_api_key,
                                            "base_url": st.session_state.llm_base_url,
                                            "model": st.session_state.llm_model
                                        }, {
                                            "api_key": st.session_state.agnes_api_key,
                                            "base_url": st.session_state.agnes_base_url
                                        })
                                        st.session_state.current_step = step2
                        st.rerun()
            
            with col2:
                if st.button("⚙️ 手动分步生成"):
                    if not st.session_state.lesson_title:
                        st.error("请先上传文档")
                    elif not st.session_state.lesson_topic:
                        st.error("文档解析失败，请检查文件格式")
                    elif not st.session_state.selected_voice:
                        st.error("请选择一个声音模板")
                    else:
                        lesson_id = f"lesson_{int(time.time())}"
                        output_dir = Path(f"output/{lesson_id}")
                        output_dir.mkdir(parents=True, exist_ok=True)
                        st.session_state.output_dir = str(output_dir)
                        st.session_state.lesson_id = lesson_id
                        st.session_state.current_step = 0
                        st.session_state.mode = "manual"
                        run_step(1, {
                            "api_key": st.session_state.llm_api_key,
                            "base_url": st.session_state.llm_base_url,
                            "model": st.session_state.llm_model
                        }, {
                            "api_key": st.session_state.agnes_api_key,
                            "base_url": st.session_state.agnes_base_url
                        })
                        st.session_state.current_step = 1
                        st.rerun()
    
    with tab2:
        st.subheader("📂 历史项目")
        
        output_dir = Path("output")
        if output_dir.exists():
            projects = []
            for item in output_dir.iterdir():
                if item.is_dir():
                    state_path = item / "project_state.json"
                    if state_path.exists():
                        with open(state_path, "r", encoding="utf-8") as f:
                            state = json.load(f)
                        projects.append({
                            "name": state.get("title", "未命名项目"),
                            "id": state.get("project_id", item.name),
                            "path": str(item),
                            "step": state.get("current_step", 0),
                            "created_at": state.get("created_at", ""),
                            "video": state.get("final_video", "")
                        })
            
            if projects:
                for project in projects:
                    with st.expander(f"{project['name']} ({project['id']})"):
                        st.write(f"**创建时间**: {project['created_at']}")
                        st.write(f"**当前进度**: 步骤 {project['step']}/7")
                        
                        step_names = {
                            0: "未开始",
                            1: "课程大纲",
                            2: "课件板书",
                            3: "讲解脚本",
                            4: "图片提示词",
                            5: "课件图片",
                            6: "语音",
                            7: "视频合成完成"
                        }
                        st.write(f"**状态**: {step_names.get(project['step'], '未知')}")
                        
                        if project['video'] and os.path.exists(project['video']):
                            st.video(project['video'])
                            with open(project['video'], "rb") as f:
                                video_bytes = f.read()
                            st.download_button(
                                "下载视频",
                                video_bytes,
                                file_name=f"{project['name']}.mp4",
                                mime="video/mp4",
                                key=f"download_{project['id']}"
                            )
                        
                        col_edit, col_delete = st.columns(2)
                        with col_edit:
                            if project['step'] < 7:
                                if st.button(f"继续编辑", key=f"continue_{project['id']}"):
                                    load_project_state(project['path'])
                                    st.session_state.active_tab = "新建项目"
                                    st.rerun()
                            else:
                                if st.button(f"查看/修改", key=f"edit_{project['id']}"):
                                    load_project_state(project['path'])
                                    st.session_state.active_tab = "新建项目"
                                    st.rerun()
                        with col_delete:
                            if st.button(f"删除", key=f"delete_{project['id']}"):
                                st.session_state.confirm_delete_project = project['path']
                                st.session_state.confirm_delete_name = project['name']
                                st.rerun()
            
            # 删除确认弹窗
            if "confirm_delete_project" in st.session_state and st.session_state.confirm_delete_project:
                st.warning(f"⚠️ 确定要删除项目 '{st.session_state.confirm_delete_name}' 吗？此操作不可撤销！")
                col_confirm, col_cancel = st.columns(2)
                with col_confirm:
                    if st.button("确认删除", key="confirm_delete_yes"):
                        try:
                            import shutil
                            project_path = st.session_state.confirm_delete_project
                            project_name = st.session_state.confirm_delete_name
                            shutil.rmtree(project_path)
                            st.success(f"✅ 项目 '{project_name}' 已删除")
                        except Exception as e:
                            st.error(f"❌ 删除失败: {str(e)}")
                        finally:
                            st.session_state.confirm_delete_project = None
                            st.session_state.confirm_delete_name = None
                            st.rerun()
                with col_cancel:
                    if st.button("取消", key="confirm_delete_no"):
                        st.session_state.confirm_delete_project = None
                        st.session_state.confirm_delete_name = None
                        st.rerun()
            else:
                st.write("暂无历史项目")
        else:
            st.write("暂无历史项目")

if __name__ == "__main__":
    main()