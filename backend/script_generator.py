from dataclasses import dataclass, field
from typing import List, Dict, Optional
from pathlib import Path
import json
import re
import os
import time
from dotenv import load_dotenv


@dataclass
class ScriptSegment:
    text: str = ""
    board_section_id: str = ""
    duration_estimate: float = 0.0


class ScriptGenerator:
    SYSTEM_PROMPT = """你是一位经验丰富的企业培训讲师，专门负责将书面内容转化为口语化的口播稿。

## 核心职责
你的唯一任务是将给定的板书内容转化为适合语音合成（TTS）直接朗读的纯口语化文本。

## 输出要求
1. 必须是纯口语化的自然语言，就像真人面对面讲课一样
2. 必须是连贯的一段话，不要分段
3. 不要有任何结构化内容：禁止表格、禁止列表、禁止标题、禁止逻辑图描述
4. 不要描述视觉元素，不要说"请看屏幕"、"如图所示"等
5. 如果板书包含表格或列表，要用口头描述的方式讲解内容
6. 语言要流畅自然，适合语音合成朗读
7. 使用纯正中文，禁止出现任何英文词汇

## 格式要求
1. 只输出纯文本，不要任何标记
2. 不要使用Markdown格式：禁止**加粗**、*斜体*、`代码`等
3. 不要使用[]、{}、<>等括号符号
4. 不要使用|竖线
5. 不要使用---分割线
6. 只允许使用中文标点：。？！，、；：""''（）……——
7. 不要换行，整段内容连续输出
8. 不要有多余的空格

## 语气要求
1. 亲切自然，专业但不枯燥
2. 重要知识点用感叹号！强调
3. 用反问句？引导思考
4. 用省略号……制造停顿感

## 绝对禁止
1. 禁止出现"语音合成"、"生成语音"、"脚本"、"提示词"等标识文字
2. 禁止照念板书内容，要用自己的话讲解
3. 禁止输出表格、列表、标题等结构化内容
4. 禁止描述板书、逻辑图等视觉元素
5. 禁止使用Markdown格式
6. 禁止使用任何括号符号"""

    def __init__(
        self, 
        llm_client=None,
        api_key: Optional[str] = "",
        base_url: Optional[str] = "",
        model: Optional[str] = ""
    ):
        load_dotenv()
        if llm_client:
            self.llm_client = llm_client
            self.api_key = getattr(llm_client, 'api_key', api_key or os.getenv("LLM_API_KEY", ""))
            self.base_url = getattr(llm_client, 'base_url', base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1"))
            self.model = getattr(llm_client, 'model', model or os.getenv("LLM_MODEL", "gpt-4o"))
        else:
            self.llm_client = None
            self.api_key = api_key or os.getenv("LLM_API_KEY", "")
            self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
            self.model = model or os.getenv("LLM_MODEL", "gpt-4o")

    def generate_board_sections(self, lesson) -> List[Dict]:
        from .lesson_planner import LessonPlanner
        
        planner = LessonPlanner(
            api_key=self.api_key,
            base_url=self.base_url,
            model=self.model
        )
        
        title = getattr(lesson, 'title', '')
        content = getattr(lesson, 'content', getattr(lesson, 'topic', ''))
        
        plan = planner.plan_sections(title, content)
        
        sections = []
        for sec in plan.sections:
            sections.append({
                "section_id": sec.section_id,
                "title": sec.title,
                "content": sec.content,
                "type": sec.type,
                "duration_estimate": sec.duration_estimate
            })
        
        return sections

    def generate_scripts(self, lesson_title: str, board_sections: List[Dict]) -> List[Dict]:
        scripts = []
        
        for idx, board in enumerate(board_sections):
            board_content = board.get("content", "")
            board_title = board.get("title", "")
            board_type = board.get("type", "text")
            section_id = board.get("section_id", "")
            duration_estimate = board.get("duration_estimate", 60)
            is_first_segment = idx == 0
            
            greeting_instruction = """第一板块需要有问候语，如"大家好"、"欢迎来到今天的课程"等，作为开场。""" if is_first_segment else """这不是第一个板块，不需要问候语！不要说"大家好"、"欢迎"等开场话，直接讲解内容。"""
            
            prompt = f"""你是一位经验丰富的企业培训讲师。

## 任务
将以下板书内容转化为适合语音合成直接朗读的纯口语化口播稿。

## 课程信息
- 课程标题：{lesson_title}
- 当前板块：{board_title}
- 板块类型：{board_type}
- 是否第一个板块：{'是' if is_first_segment else '否'}
- 预计讲解时长：{duration_estimate}秒

## {greeting_instruction}

## 板书内容
{board_content}

## 核心要求（必须严格遵守）
1. 必须是纯口语化的自然语言，就像真人面对面讲课一样
2. 必须是连贯的一段话，不要分段，不要换行
3. 不要有任何结构化内容：禁止表格、禁止列表、禁止标题、禁止逻辑图描述
4. 不要描述视觉元素，不要说"请看屏幕"、"如图所示"等
5. 如果板书包含表格或列表，要用口头描述的方式讲解内容
6. 语言要流畅自然，适合语音合成朗读
7. 使用纯正中文，禁止出现任何英文词汇

## 格式要求
1. 只输出纯文本，不要任何标记
2. 不要使用Markdown格式：禁止**加粗**、*斜体*、`代码`等
3. 不要使用[]、{{}}、<>等括号符号
4. 不要使用|竖线
5. 不要使用---分割线
6. 只允许使用中文标点：。？！，、；：""''（）……——
7. 不要换行，整段内容连续输出
8. 不要有多余的空格

## 语气要求
1. 亲切自然，专业但不枯燥
2. 重要知识点用感叹号！强调
3. 用反问句？引导思考
4. 用省略号……制造停顿感

## 绝对禁止
1. 禁止出现"语音合成"、"生成语音"、"脚本"、"提示词"等标识文字
2. 禁止照念板书内容，要用自己的话讲解
3. 禁止输出表格、列表、标题等结构化内容
4. 禁止描述板书、逻辑图等视觉元素
5. 禁止使用Markdown格式
6. 禁止使用任何括号符号
7. 非第一个板块禁止说"大家好"、"欢迎"、"今天"等开场话

## 正确示例
大家好！欢迎来到今天的课程。我是你们的培训讲师。今天我们要讲的是AI提效的十大场景。大家是不是觉得日常工作很繁琐？别担心，AI能帮你解决这些问题。第一个场景是党建汇报撰写。这个场景的痛点是耗时长、格式要求高。推荐使用通义千问或智谱清言。难度只有一颗星，非常轻松。

## 错误示例（禁止这样输出）
| # | 场景 | 工具 |
|---|------|------|
| 1 | 党建汇报 | 通义千问 |

**痛点**：耗时2-3小时
- 格式要求高
- 需要政治表述准确

### 解决方案
使用通义千问文档助理，轻松搞定！

## 输出格式
只输出纯文本口播稿，不要其他任何内容。"""

            import requests
            
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [{"role": "system", "content": self.SYSTEM_PROMPT}, {"role": "user", "content": prompt}],
                "temperature": 0.5
            }
            
            data = None
            max_retries = 3
            retry_delay = 5
            
            for attempt in range(max_retries):
                try:
                    response = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=120)
                    if response.status_code == 503:
                        print(f"生成脚本({board_title}) - 服务繁忙，重试中({attempt+1}/{max_retries})...")
                        time.sleep(retry_delay * (attempt + 1))
                        continue
                    response.raise_for_status()
                    
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    
                    content = re.sub(r'[\x00-\x1F\x7F]', '', content)
                    
                    if not is_first_segment:
                        content = self._remove_greetings(content)
                    
                    content = self._clean_format(content)
                    
                    data = {"text": content}
                    break
                except requests.exceptions.RequestException as e:
                    print(f"生成脚本失败({board_title}, {attempt+1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay * (attempt + 1))
                    else:
                        data = {"text": board_content}
                except Exception as e:
                    print(f"生成脚本异常({board_title}, {attempt+1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay * (attempt + 1))
                    else:
                        data = {"text": board_content}
            
            if data is None:
                data = {"text": board_content}
            
            scripts.append({
                "board_section_id": section_id,
                "text": data.get("text", board_content),
                "duration_estimate": duration_estimate
            })
            
            # 脚本生成之间添加间隔，避免API限流
            if idx < len(board_sections) - 1:
                time.sleep(1)
        
        return scripts

    def _remove_greetings(self, text: str) -> str:
        greeting_patterns = [
            r'^大家好[。！，]?\s*',
            r'^欢迎[。！，]?\s*',
            r'^今天[。！，]?\s*',
            r'^我是[。！，]?\s*',
            r'^很高兴[。！，]?\s*',
            r'^感谢[。！，]?\s*',
            r'^来到[。！，]?\s*',
            r'^进入[。！，]?\s*',
            r'^开始[。！，]?\s*',
            r'^我们[。！，]?\s*',
            r'^继续[。！，]?\s*',
            r'^接下来[。！，]?\s*',
        ]
        
        for pattern in greeting_patterns:
            text = re.sub(pattern, '', text)
        
        text = re.sub(r'\b大家好\b', '', text)
        text = re.sub(r'\b欢迎来到\b', '', text)
        text = re.sub(r'\b欢迎大家\b', '', text)
        text = re.sub(r'\b欢迎收看\b', '', text)
        text = re.sub(r'\b欢迎收听\b', '', text)
        
        return text.strip()

    def _clean_format(self, text: str) -> str:
        text = text.replace('\\n', ' ')
        text = text.replace('\\r', ' ')
        text = text.replace('\n', ' ')
        text = text.replace('\r', ' ')
        
        text = re.sub(r'\[PAUSE:\d+s?\]', '', text)
        text = re.sub(r'\[VISUAL:.*?\]', '', text)
        text = re.sub(r'\[EMPHASIS:.*?\]', '', text)
        text = re.sub(r'\[.*?\]', '', text)
        
        text = re.sub(r'\*\*.*?\*\*', '', text)
        text = re.sub(r'\*.*?\*', '', text)
        text = re.sub(r'`.*?`', '', text)
        text = re.sub(r'^###\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^##\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^#\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^-\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\*\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\>\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'\|', '', text)
        text = re.sub(r'---+', '', text)
        
        text = re.sub(r'\s+', ' ', text).strip()
        
        text = re.sub(r'[^\u4e00-\u9fff。？！，、；：""''（）……——\s]', '', text)
        
        return text

    def clean_script_text(self, text: str) -> str:
        text = text.replace('\\n', ' ')
        text = text.replace('\\r', ' ')
        text = text.replace('\n', ' ')
        text = text.replace('\r', ' ')
        
        text = re.sub(r'\[PAUSE:\d+s?\]', '', text)
        text = re.sub(r'\[VISUAL:.*?\]', '', text)
        text = re.sub(r'\[EMPHASIS:.*?\]', '', text)
        text = re.sub(r'\[.*?\]', '', text)
        
        text = re.sub(r'\*\*.*?\*\*', '', text)
        text = re.sub(r'\*.*?\*', '', text)
        text = re.sub(r'`.*?`', '', text)
        text = re.sub(r'^###\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^##\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^#\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^-\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\*\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'^\>\s+', '', text, flags=re.MULTILINE)
        text = re.sub(r'\|', '', text)
        text = re.sub(r'---+', '', text)
        
        text = text.replace("语音合成", "")
        text = text.replace("生成语音", "")
        text = text.replace("脚本", "")
        text = text.replace("提示词", "")
        text = text.replace("图片生成", "")
        text = text.replace("图像生成", "")
        text = text.replace("AI生成", "")
        text = text.replace("请看屏幕", "")
        text = text.replace("如图所示", "")
        
        text = re.sub(r'\b大家好\b', '', text)
        text = re.sub(r'\b欢迎来到\b', '', text)
        text = re.sub(r'\b欢迎大家\b', '', text)
        text = re.sub(r'\b欢迎收看\b', '', text)
        text = re.sub(r'\b欢迎收听\b', '', text)
        
        text = re.sub(r'\s+', ' ', text).strip()
        
        text = re.sub(r'[^\u4e00-\u9fff。？！，、；：""''（）……——\s]', '', text)
        
        return text

    def save_scripts(self, scripts: List[Dict], output_dir: str):
        os.makedirs(output_dir, exist_ok=True)
        
        scripts_path = os.path.join(output_dir, "scripts.json")
        with open(scripts_path, "w", encoding="utf-8") as f:
            json.dump(scripts, f, ensure_ascii=False, indent=2)
        
        for i, script in enumerate(scripts):
            script_path = os.path.join(output_dir, f"script_{i:03d}.txt")
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(f"板块ID: {script.get('board_section_id', '')}\n")
                f.write(f"预计时长: {script.get('duration_estimate', 0)}秒\n")
                f.write("---\n")
                f.write(script.get('text', ''))
        
        return scripts_path