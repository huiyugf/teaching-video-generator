from typing import List, Dict, Optional
from dataclasses import dataclass, field
import os
import time
from dotenv import load_dotenv
import json


@dataclass
class BoardSection:
    section_id: str = ""
    title: str = ""
    content: str = ""
    type: str = "text"
    duration_estimate: float = 60.0


@dataclass
class LessonPlan:
    lesson_id: str = ""
    title: str = ""
    sections: List[BoardSection] = field(default_factory=list)
    total_duration: float = 0.0


class LessonPlanner:
    def __init__(self, api_key: str = "", base_url: str = "", model: str = ""):
        load_dotenv()
        self.api_key = api_key or os.getenv("LLM_API_KEY", "")
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
        self.model = model or os.getenv("LLM_MODEL", "gpt-4o")

    def plan_sections(self, lesson_title: str, lesson_content: str) -> LessonPlan:
        prompt = f"""你是一位专业的课程规划师，擅长将培训文档规划成清晰的教学板块。

## 任务
将以下培训内容规划成多个教学板块，每个板块对应一个标准板书页面。

## 课程标题
{lesson_title}

## 课程内容
{lesson_content}

## 板书格式要求（非常重要）
每个板块的板书内容必须遵循以下规则：
1. **能用表格的必须用表格**：涉及对比、数据、参数、分类等内容时，必须使用Markdown表格
2. **能用图表的必须用图表**：涉及流程、关系、层级、趋势等内容时，用文字描述图表结构（如流程图节点、关系图等）
3. **能用列表的必须用列表**：涉及要点、步骤、特征等内容时，使用有序或无序列表
4. **内容必须精炼**：去除冗余，保留核心信息，不超过300字
5. **不扭曲原意**：准确表达原文意思，不添加无关内容
6. **避免冗长文字**：用简洁的方式呈现

## 板块类型说明
- "title": 标题页，只包含课程标题和副标题
- "table": 表格展示，适合数据对比、参数说明
- "chart": 图表展示，适合流程、关系、层级
- "list": 列表要点，适合要点罗列、步骤说明
- "diagram": 示意图，适合抽象概念的可视化表达
- "text": 纯文字讲解，适合复杂概念的深入解释

## 输出格式
{{
  "sections": [
    {{
      "section_id": "section_001",
      "title": "板块标题",
      "content": "标准板书内容（表格用markdown表格，图表用文字描述结构，列表用markdown列表）",
      "type": "table/chart/list/diagram/text/title",
      "duration_estimate": 60
    }}
  ]
}}

## 重要要求
1. 将内容分成5-15个板块，每个板块聚焦一个核心知识点
2. 预估每个板块的讲解时长（秒），根据内容复杂度合理分配
3. 第一个板块必须是"title"类型的标题页
4. 只返回JSON，不要其他任何内容"""

        import requests
        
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
                    print(f"课程规划 - 服务繁忙，重试中({attempt+1}/{max_retries})...")
                    time.sleep(retry_delay * (attempt + 1))
                    continue
                response.raise_for_status()
                
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                
                try:
                    data = json.loads(content)
                except:
                    import re
                    json_match = re.search(r'\{[\s\S]*\}', content)
                    if json_match:
                        data = json.loads(json_match.group())
                    else:
                        raise ValueError("无法解析LLM返回的JSON")
                break
            except requests.exceptions.RequestException as e:
                print(f"课程规划失败({attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (attempt + 1))
                else:
                    raise
            except Exception as e:
                print(f"课程规划异常({attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(retry_delay * (attempt + 1))
                else:
                    raise
        
        sections = []
        total_duration = 0.0
        
        for i, sec in enumerate(data.get("sections", []), 1):
            section = BoardSection(
                section_id=sec.get("section_id", f"section_{i:03d}"),
                title=sec.get("title", f"板块{i}"),
                content=sec.get("content", ""),
                type=sec.get("type", "text"),
                duration_estimate=sec.get("duration_estimate", 60)
            )
            sections.append(section)
            total_duration += section.duration_estimate
        
        return LessonPlan(
            lesson_id=lesson_title.replace(" ", "_").replace("&", "_"),
            title=lesson_title,
            sections=sections,
            total_duration=total_duration
        )

    def save_plan(self, lesson_plan: LessonPlan, output_dir: str):
        os.makedirs(output_dir, exist_ok=True)
        
        plan_data = {
            "lesson_id": lesson_plan.lesson_id,
            "title": lesson_plan.title,
            "total_duration": lesson_plan.total_duration,
            "sections": [
                {
                    "section_id": sec.section_id,
                    "title": sec.title,
                    "content": sec.content,
                    "type": sec.type,
                    "duration_estimate": sec.duration_estimate
                }
                for sec in lesson_plan.sections
            ]
        }
        
        plan_path = os.path.join(output_dir, "lesson_plan.json")
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(plan_data, f, ensure_ascii=False, indent=2)
        
        for i, sec in enumerate(lesson_plan.sections):
            board_path = os.path.join(output_dir, f"board_{i:03d}.md")
            with open(board_path, "w", encoding="utf-8") as f:
                f.write(f"# {sec.title}\n\n")
                f.write(f"## 类型: {sec.type}\n\n")
                f.write(f"## 预计时长: {sec.duration_estimate}秒\n\n")
                f.write("---\n\n")
                f.write(sec.content)
        
        return plan_path