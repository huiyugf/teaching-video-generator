from dataclasses import dataclass, field
from typing import List, Dict, Optional
from pathlib import Path
from .document_parser import DocumentStructure, Section


@dataclass
class LessonPlan:
    lesson_id: str = ""
    title: str = ""
    source_sections: List[str] = field(default_factory=list)
    estimated_duration: int = 0
    key_points: List[str] = field(default_factory=list)
    content: str = ""


class CourseDivider:
    def __init__(self):
        self.max_lesson_duration = 1200
        self.min_lesson_duration = 180

    def divide_course(
        self,
        document: DocumentStructure,
        target_lesson_count: Optional[int] = None,
        max_lesson_duration: int = 1200
    ) -> List[LessonPlan]:
        self.max_lesson_duration = max_lesson_duration

        all_sections = self._flatten_sections(document.sections)
        if not all_sections:
            return []

        if target_lesson_count and target_lesson_count > 0:
            return self._divide_by_count(all_sections, target_lesson_count)

        return self._divide_by_duration(all_sections)

    def _flatten_sections(self, sections: List[Section]) -> List[Dict]:
        flattened = []

        def _flatten(sec_list: List[Section], parent_id: str = ""):
            for i, section in enumerate(sec_list):
                sec_id = f"{parent_id}_{i}" if parent_id else f"section_{i}"
                flattened.append({
                    "id": sec_id,
                    "level": section.level,
                    "title": section.title,
                    "content": section.content,
                    "order": section.order,
                    "parent_id": parent_id
                })
                if section.subsections:
                    _flatten(section.subsections, sec_id)

        _flatten(sections)
        return sorted(flattened, key=lambda x: x["order"])

    def _estimate_duration(self, content: str) -> int:
        chinese_chars = sum(1 for c in content if '\u4e00' <= c <= '\u9fff')
        english_words = len(content.split())
        total_units = chinese_chars + english_words * 0.5
        minutes = total_units / 150
        return int(minutes * 60)

    def _divide_by_count(self, sections: List[Dict], target_count: int) -> List[LessonPlan]:
        if target_count >= len(sections):
            return self._create_lessons_from_sections(sections)

        lessons = []
        lessons_per_section = len(sections) / target_count
        current_lesson_sections = []
        current_duration = 0

        for i, section in enumerate(sections):
            current_lesson_sections.append(section)
            current_duration += self._estimate_duration(section["content"])

            if len(current_lesson_sections) >= lessons_per_section or i == len(sections) - 1:
                if current_lesson_sections:
                    lessons.append(self._create_lesson(current_lesson_sections, len(lessons)))
                    current_lesson_sections = []
                    current_duration = 0

        if len(lessons) != target_count:
            lessons = self._adjust_lesson_count(lessons, target_count)

        return lessons

    def _divide_by_duration(self, sections: List[Dict]) -> List[LessonPlan]:
        lessons = []
        current_lesson_sections = []
        current_duration = 0
        section_index = 0

        while section_index < len(sections):
            section = sections[section_index]
            section_duration = self._estimate_duration(section["content"])

            if current_duration + section_duration <= self.max_lesson_duration or not current_lesson_sections:
                current_lesson_sections.append(section)
                current_duration += section_duration
                section_index += 1
            else:
                if current_lesson_sections:
                    lessons.append(self._create_lesson(current_lesson_sections, len(lessons)))
                    current_lesson_sections = []
                    current_duration = 0

        if current_lesson_sections:
            lessons.append(self._create_lesson(current_lesson_sections, len(lessons)))

        lessons = self._merge_short_lessons(lessons)

        return lessons

    def _create_lessons_from_sections(self, sections: List[Dict]) -> List[LessonPlan]:
        lessons = []
        for i, section in enumerate(sections):
            lesson = LessonPlan(
                lesson_id=f"lesson_{i + 1:03d}",
                title=section["title"],
                source_sections=[section["id"]],
                estimated_duration=self._estimate_duration(section["content"]),
                key_points=[section["title"]],
                content=section["content"]
            )
            lessons.append(lesson)
        return lessons

    def _create_lesson(self, sections: List[Dict], lesson_index: int) -> LessonPlan:
        titles = [s["title"] for s in sections]
        contents = [s["content"] for s in sections]

        lesson_title = titles[0] if titles else f"课程 {lesson_index + 1}"
        if len(titles) > 1:
            lesson_title = f"{lesson_title} - {titles[-1]}"

        total_content = "\n\n".join(contents)
        estimated_duration = sum(self._estimate_duration(s["content"]) for s in sections)

        return LessonPlan(
            lesson_id=f"lesson_{lesson_index + 1:03d}",
            title=lesson_title,
            source_sections=[s["id"] for s in sections],
            estimated_duration=estimated_duration,
            key_points=titles,
            content=total_content
        )

    def _adjust_lesson_count(self, lessons: List[LessonPlan], target_count: int) -> List[LessonPlan]:
        if len(lessons) < target_count:
            new_lessons = []
            for lesson in lessons:
                if len(new_lessons) + 1 < target_count and lesson.estimated_duration > 300:
                    half_duration = lesson.estimated_duration // 2
                    new_lessons.append(LessonPlan(
                        lesson_id=lesson.lesson_id + "_a",
                        title=lesson.title + " (上)",
                        source_sections=lesson.source_sections[:len(lesson.source_sections) // 2],
                        estimated_duration=half_duration,
                        key_points=lesson.key_points[:len(lesson.key_points) // 2],
                        content=lesson.content[:len(lesson.content) // 2]
                    ))
                    new_lessons.append(LessonPlan(
                        lesson_id=lesson.lesson_id + "_b",
                        title=lesson.title + " (下)",
                        source_sections=lesson.source_sections[len(lesson.source_sections) // 2:],
                        estimated_duration=lesson.estimated_duration - half_duration,
                        key_points=lesson.key_points[len(lesson.key_points) // 2:],
                        content=lesson.content[len(lesson.content) // 2:]
                    ))
                else:
                    new_lessons.append(lesson)
            return new_lessons[:target_count]

        while len(lessons) > target_count:
            lessons[-2] = LessonPlan(
                lesson_id=lessons[-2].lesson_id,
                title=lessons[-2].title,
                source_sections=lessons[-2].source_sections + lessons[-1].source_sections,
                estimated_duration=lessons[-2].estimated_duration + lessons[-1].estimated_duration,
                key_points=lessons[-2].key_points + lessons[-1].key_points,
                content=lessons[-2].content + "\n\n" + lessons[-1].content
            )
            lessons.pop()

        return lessons

    def _merge_short_lessons(self, lessons: List[LessonPlan]) -> List[LessonPlan]:
        if len(lessons) <= 1:
            return lessons

        merged = [lessons[0]]

        for i in range(1, len(lessons)):
            if merged[-1].estimated_duration + lessons[i].estimated_duration <= self.max_lesson_duration:
                merged[-1] = LessonPlan(
                    lesson_id=merged[-1].lesson_id,
                    title=merged[-1].title,
                    source_sections=merged[-1].source_sections + lessons[i].source_sections,
                    estimated_duration=merged[-1].estimated_duration + lessons[i].estimated_duration,
                    key_points=merged[-1].key_points + lessons[i].key_points,
                    content=merged[-1].content + "\n\n" + lessons[i].content
                )
            else:
                merged.append(lessons[i])

        return merged