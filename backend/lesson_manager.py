from dataclasses import dataclass, field
from typing import List, Optional
import time


@dataclass
class Lesson:
    lesson_id: str = ""
    title: str = ""
    topic: str = ""
    content: str = ""
    estimated_duration: float = 0.0


class LessonManager:
    def __init__(self, llm_client=None):
        self.llm_client = llm_client

    def create_lesson(self, title: str, topic: str, duration: float) -> Lesson:
        lesson_id = f"lesson_{int(time.time())}"
        return Lesson(
            lesson_id=lesson_id,
            title=title,
            topic=topic,
            content=topic,
            estimated_duration=duration
        )
