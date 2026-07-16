from dataclasses import dataclass, field
from typing import List, Dict, Optional
from pathlib import Path
import json
import re
import os
from dotenv import load_dotenv


@dataclass
class VisualElement:
    type: str = "title"
    content: str = ""
    timing_start: float = 0.0
    timing_duration: float = 5.0
    animation: str = "appear"


@dataclass
class VisualPlan:
    lesson_id: str = ""
    visuals: List[VisualElement] = field(default_factory=list)


class VisualPlanner:
    STYLE_INSTRUCTION = "flat illustration, minimalist design, educational infographic, clean composition, no shadows, no 3D, limited color palette, Chinese text only"

    def __init__(self, config: Optional[Dict] = None):
        load_dotenv()
        self.config = config or {}

    def plan_visuals(self, lesson_id: str, script_segments) -> VisualPlan:
        visual_elements = []
        current_time = 0.0

        for segment in script_segments:
            current_time += segment.pause_before

            visual_cues = []
            if segment.visual_cue:
                visual_cues.append(segment.visual_cue)

            text = segment.text
            visual_matches = re.findall(r'\[VISUAL:\s*(.*?)\]', text)
            visual_cues.extend(visual_matches)

            for cue in visual_cues:
                visual_type = self._infer_visual_type(cue)
                element = VisualElement(
                    type=visual_type,
                    content=cue,
                    timing_start=current_time,
                    timing_duration=segment.duration_estimate,
                    animation="appear"
                )
                visual_elements.append(element)

            current_time += segment.duration_estimate

        if not visual_elements and script_segments:
            first_segment = script_segments[0]
            element = VisualElement(
                type="title",
                content=f"课程标题：{lesson_id}",
                timing_start=0.0,
                timing_duration=first_segment.duration_estimate,
                animation="appear"
            )
            visual_elements.append(element)

        return VisualPlan(lesson_id=lesson_id, visuals=visual_elements)

    def _infer_visual_type(self, cue: str) -> str:
        cue_lower = cue.lower()

        if any(keyword in cue_lower for keyword in ["标题", "封面", "开始"]):
            return "title"
        elif any(keyword in cue_lower for keyword in ["列表", "要点", "步骤"]):
            return "list"
        elif any(keyword in cue_lower for keyword in ["流程", "步骤", "顺序", "工作流"]):
            return "flowchart"
        elif any(keyword in cue_lower for keyword in ["关系", "概念", "模型", "架构"]):
            return "concept_map"
        elif any(keyword in cue_lower for keyword in ["对比", "表格", "比较"]):
            return "table"
        else:
            return "handdrawn"

    def generate_visual_prompts(self, visual_plan: VisualPlan) -> List[Dict]:
        prompts = []
        for visual in visual_plan.visuals:
            scene_desc = self._convert_to_scene_description(visual)
            full_prompt = f"{self.STYLE_INSTRUCTION}, {scene_desc}"
            
            prompts.append({
                "visual_id": f"{visual_plan.lesson_id}_{visual.timing_start:.1f}",
                "type": visual.type,
                "prompt": full_prompt,
                "start_time": visual.timing_start,
                "duration": visual.timing_duration
            })
        return prompts

    def _convert_to_scene_description(self, visual: VisualElement) -> str:
        content = visual.content
        
        if visual.type == "title":
            title_text = re.sub(r'[标题封面课程]', '', content).strip()
            title_text = title_text.replace('&', '与').replace('AI', '人工智能')
            return f"large centered title '{title_text}', clean background, simple geometric decorations around"
        
        elif visual.type == "list":
            items = re.split(r'[\n，。、]', content)[:5]
            items = [i.strip() for i in items if i.strip()]
            items_str = ", ".join(items)
            return f"bulleted list with {len(items)} items: {items_str}, each item numbered or dotted, clear hierarchy"
        
        elif visual.type == "flowchart":
            return f"flowchart showing steps of {content}, rectangular boxes, arrows connecting, decision diamonds, logical flow"
        
        elif visual.type == "concept_map":
            concepts = re.split(r'[\n，。、]', content)[:4]
            concepts_str = ", ".join([c.strip() for c in concepts if c.strip()])
            return f"concept map showing relationships between {concepts_str}, circular or square nodes, connecting lines labeled"
        
        elif visual.type == "table":
            return f"comparison table for {content}, rows and columns, clear data labels, headers highlighted"
        
        else:
            keywords = re.split(r'[\n，。、]', content)[:3]
            keywords_str = ", ".join([k.strip() for k in keywords if k.strip()])
            return f"simple diagram illustrating {keywords_str}, icons and short text labels, clean layout"
