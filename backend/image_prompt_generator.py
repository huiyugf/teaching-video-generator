from typing import List, Dict, Optional
from dataclasses import dataclass, field
import os
import re
import requests
import time
from dotenv import load_dotenv
import json


@dataclass
class ImagePrompt:
    prompt_id: str = ""
    board_section_id: str = ""
    title: str = ""
    prompt: str = ""
    negative_prompt: str = ""
    style: str = ""


class ImagePromptGenerator:
    GLOBAL_STYLE = """专业课件/培训文档配套矢量逻辑示意图，极简黑白扁平化纯线稿，零多余装饰元素"""
    GLOBAL_NEGATIVE_PROMPT = """彩色，渐变，阴影，3D效果，花纹，插画，图标，装饰图形，手写字体，模糊，低质量，英文文字，水印，杂乱，深色背景，复杂纹理，卡通风格，漫画风格"""

    def __init__(self, api_key: str = "", base_url: str = "", model: str = ""):
        load_dotenv()
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o")

    def _determine_chart_type(self, section_type: str) -> str:
        type_map = {
            "title": "树形层级结构图",
            "table": "多行对比表格示意图",
            "list": "分类嵌套清单结构图",
            "diagram": "自上而下垂直流程链路图",
            "chart": "自上而下垂直流程链路图",
        }
        return type_map.get(section_type, "分类嵌套清单结构图")

    def _extract_key_content(self, board_content: str) -> str:
        lines = board_content.strip().split('\n')
        key_lines = []
        for line in lines[:20]:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('```'):
                key_lines.append(line)
        return ' '.join(key_lines)[:500]

    def generate_prompts(self, lesson_title: str, board_sections: List[Dict], scripts: List[Dict]) -> List[ImagePrompt]:
        prompts = []
        
        for i, (board, script) in enumerate(zip(board_sections, scripts), 1):
            board_content = board.get("content", "")
            script_text = script.get("text", "")
            section_type = board.get("type", "text")
            section_title = board.get("title", "")
            section_id = board.get("section_id", "")
            
            if i == 1:
                chart_type = "标题页"
                key_content = lesson_title
                
                prompt = f"""你是一位专业的AI图像生成提示词工程师，擅长根据教学板书生成高质量的图像提示词。

## 任务
为以下教学板块生成一份专业的图像生成提示词，严格按照指定模板格式输出。

## 提示词模板（必须严格遵循）
专业课件/培训文档配套标题页，极简黑白扁平化纯线稿，零多余装饰元素 强制视觉规范，全部严格执行： 1. 背景：纯色纯白色底色，无纹理、渐变、阴影、3D立体效果、花纹、插画、图标 2. 文字：标准无衬线黑体，居中显示，字号大而清晰，图内所有文字一字不差照搬提供的原文，不简化、不删减、不改写，文字清晰无扭曲模糊 3. 色彩：全程黑白单色，无彩色色块、填充、渐变、高亮 4. 排版：标题居中对齐，无其他元素 5. 风格：商务通用技术简图，仅文字，无手绘、卡通、写实、艺术化美化效果 6. 画质：高清干净矢量图，无噪点，适配PPT、讲义、教材插入 禁止额外添加图案、特效、装饰图形、额外注释、美化元素 需要显示的标题内容： 【{key_content}】

## 板块信息
- 课程标题：{lesson_title}
- 板块标题：{section_title}
- 板块类型：标题页

## 提示词生成规则
1. 严格按照上述模板格式输出prompt，不要改动模板结构
2. 标题页只显示课程标题，居中，无其他元素
3. 保持prompt简洁，只包含必要的结构化文字，不添加修饰性描述
4. negative_prompt保持统一：彩色，渐变，阴影，3D效果，花纹，插画，图标，装饰图形，手写字体，模糊，低质量

## 输出格式
{{
  "prompt": "完整的提示词，严格按照模板格式",
  "negative_prompt": "彩色，渐变，阴影，3D效果，花纹，插画，图标，装饰图形，手写字体，模糊，低质量，英文文字，水印，杂乱",
  "style": "专业课件/培训文档配套标题页，极简黑白扁平化纯线稿，零多余装饰元素"
}}

只返回JSON，不要其他任何内容。"""
            else:
                key_content = self._extract_key_content(board_content)
                
                prompt = f"""用户给到你一段教学内容，内容如下：
【{board_content}】
请根据教学内容按以下规则生成一段生图的 prompt：
基础画面固定设定：横版 16:9，课堂教学黑板板书，深墨绿色黑板纹理底色，纯白色粉笔手写字体，带轻微粉笔飞白手绘质感，柔和教室顶光光影，8K 超高清，画面干净整洁无多余涂鸦、污渍、花哨装饰，商务 IT 技术教学风格，图文分区排版、留白充足，结构层次分明，写实粉笔黑板效果。
画布边界约束（非常重要）：
① 所有内容必须严格控制在画布内部，左右边距至少留出画面宽度的5%，上下边距至少留出画面高度的5%；
② 文字内容不要紧贴边缘，确保四周有适当留白；
③ 如果内容过多无法在一页内完整展示，只保留最重要的核心内容，精简次要信息；
④ 禁止内容超出画布边界，禁止文字被截断或显示不全。
图文结构矫正核心规则（解决文本符号绘图错位问题）：
① 原文内使用缩进、竖线、横线、├ └ ─等文本符号绘制的树形 / 层级结构图，AI 绘图极易出现线条错位、分支歪斜、层级错乱，生成 prompt 时禁止直接照搬文本符号描述，改用标准化规整树形架构语言重新梳理层级逻辑，明确上下级从属关系，保证分支左右对称、层级对齐、布局工整；
② 完整梳理所有父子分支条目，清晰写明一级总节点、每一条二级分支名称，杜绝分支漏画、线条交叉、高低错位；
③ 表格内容统一规整行列，严格区分表头与各行内容，描述时标注行列数量，防止表格宽窄失衡、文字错位、单元格扭曲；
内容拆分填充规则：
① 顶部区域：提取原文一级章节标题，描述为顶部居中大号加粗粉笔标题；
② 中间主体区域：识别原文排版形式（规整树形层级图 / 两栏对比表格 / 三列术语对照表 / 纯文字讲解），完整梳理、重新规范描述图表全部条目，所有表格、分支线条统一为白色粉笔手绘细线，仅用极淡浅灰粉笔阴影区分层级；
③ 边角总结区域：原文有简短核心总结就描述右下角手绘粉笔圆角方框放置总结文字，无总结则删除该句。
末尾强制约束固定追加：所有文字清晰可读不扭曲残缺，树形结构左右对称、层级对齐无线条交叉错位，表格行列规整无单元格变形，仅黑白粉笔色调，不出现卡通、二次元、厚涂插画风格，内容不拥挤堆叠，所有内容在画布边界内完整显示无裁剪。
输出要求：
1. 必须使用中文生成完整的生图prompt，禁止使用任何英文词汇；
2. 图片中显示的所有文字内容必须与原文中文内容完全一致，不得翻译或改写；
3. 只输出最终拼接完成的完整生图prompt，不要额外解释、分段说明、分析内容；
4. 输出的prompt必须直接可用于图片生成API，不需要JSON格式包装。"""

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "model": self.model,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.3
            }
            
            data = None
            max_retries = 3
            retry_delay = 5
            
            for attempt in range(max_retries):
                try:
                    response = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=120)
                    if response.status_code == 503:
                        print(f"生成提示词{i} - 服务繁忙，重试中({attempt+1}/{max_retries})...")
                        time.sleep(retry_delay * (attempt + 1))
                        continue
                    response.raise_for_status()
                    
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    
                    if i == 1:
                        try:
                            data = json.loads(content)
                        except:
                            json_match = re.search(r'\{[\s\S]*\}', content)
                            if json_match:
                                data = json.loads(json_match.group())
                            else:
                                data = {"prompt": f"{section_title}", "negative_prompt": "", "style": ""}
                    else:
                        data = {"prompt": content.strip(), "negative_prompt": "", "style": ""}
                    break
                except requests.exceptions.RequestException as e:
                    print(f"生成提示词{i}失败({attempt+1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay * (attempt + 1))
                    else:
                        data = {"prompt": f"{section_title}", "negative_prompt": "", "style": ""}
                except Exception as e:
                    print(f"生成提示词{i}异常({attempt+1}/{max_retries}): {e}")
                    if attempt < max_retries - 1:
                        time.sleep(retry_delay * (attempt + 1))
                    else:
                        data = {"prompt": f"{section_title}", "negative_prompt": "", "style": ""}
            
            if data is None:
                data = {"prompt": f"{section_title}", "negative_prompt": "", "style": ""}
            
            if i == 1:
                prompt_text = data.get("prompt", f"{section_title}")
                negative_prompt = data.get("negative_prompt", self.GLOBAL_NEGATIVE_PROMPT)
                style = data.get("style", self.GLOBAL_STYLE)
            else:
                prompt_text = data.get("prompt", f"{section_title}")
                if not isinstance(prompt_text, str):
                    prompt_text = str(prompt_text)
                negative_prompt = "彩色，渐变，阴影，3D效果，花纹，插画，图标，装饰图形，卡通风格，二次元风格，厚涂插画，低质量，模糊，文字扭曲，线条交叉，单元格变形，涂鸦，污渍，花哨装饰"
                style = "课堂教学黑板板书，深墨绿色黑板纹理底色，纯白色粉笔手写字体，商务IT技术教学风格"
            
            image_prompt = ImagePrompt(
                prompt_id=f"prompt_{i:03d}",
                board_section_id=section_id,
                title=section_title,
                prompt=prompt_text,
                negative_prompt=negative_prompt,
                style=style
            )
            prompts.append(image_prompt)
            
            # 请求间隔，避免API限流
            if i < len(board_sections) - 1:
                time.sleep(1)
        
        return prompts

    def save_prompts(self, prompts: List[ImagePrompt], output_dir: str):
        os.makedirs(output_dir, exist_ok=True)
        
        prompts_data = [
            {
                "prompt_id": p.prompt_id,
                "board_section_id": p.board_section_id,
                "title": p.title,
                "prompt": p.prompt,
                "negative_prompt": p.negative_prompt,
                "style": p.style
            }
            for p in prompts
        ]
        
        prompts_path = os.path.join(output_dir, "image_prompts.json")
        with open(prompts_path, "w", encoding="utf-8") as f:
            json.dump(prompts_data, f, ensure_ascii=False, indent=2)
        
        for i, prompt in enumerate(prompts):
            prompt_path = os.path.join(output_dir, f"prompt_{i:03d}.txt")
            with open(prompt_path, "w", encoding="utf-8") as f:
                f.write(f"板块ID: {prompt.board_section_id}\n")
                f.write(f"标题: {prompt.title}\n")
                f.write(f"风格: {prompt.style}\n")
                f.write("---\n")
                f.write(f"正向Prompt:\n{prompt.prompt}\n")
                f.write(f"\nNegative Prompt:\n{prompt.negative_prompt}\n")
        
        return prompts_path