from dataclasses import dataclass, field
from typing import List, Dict, Optional
import re
import librosa
import numpy as np


@dataclass
class TimedVisual:
    image_path: str = ""
    start_time: float = 0.0
    duration: float = 5.0


class SyncEngine:
    def __init__(self):
        self.silence_threshold = 0.01
        self.silence_duration_threshold = 0.3

    def sync_with_script_annotation(
        self,
        script_segments,
        audio_path: str,
        visuals: List[Dict]
    ) -> List[TimedVisual]:
        timed_visuals = []
        current_time = 0.0
        visual_index = 0

        for seg in script_segments:
            if seg.pause_before > 0:
                if visual_index < len(visuals):
                    tv = TimedVisual(
                        image_path=visuals[visual_index].get("visual_id", ""),
                        start_time=current_time,
                        duration=seg.pause_before + seg.duration_estimate
                    )
                    timed_visuals.append(tv)
                    visual_index += 1

                current_time += seg.pause_before + seg.duration_estimate
            else:
                text = seg.text
                duration = seg.duration_estimate

                if text.endswith(("。", "！", "？", "；")):
                    if visual_index < len(visuals):
                        tv = TimedVisual(
                            image_path=visuals[visual_index].get("visual_id", ""),
                            start_time=current_time,
                            duration=duration + 0.5
                        )
                        timed_visuals.append(tv)
                        visual_index += 1

                current_time += duration

        for i in range(visual_index, len(visuals)):
            tv = TimedVisual(
                image_path=visuals[i].get("visual_id", ""),
                start_time=current_time,
                duration=visuals[i].get("duration", 5.0)
            )
            timed_visuals.append(tv)
            current_time += tv.duration

        return timed_visuals

    def detect_silence_segments(self, audio_path: str) -> List[tuple]:
        try:
            y, sr = librosa.load(audio_path, sr=None)
            silence_segments = librosa.effects.split(
                y,
                top_db=20,
                frame_length=512,
                hop_length=256
            )

            silences = []
            for i in range(len(silence_segments) - 1):
                end_of_speech = silence_segments[i][1] / sr
                start_of_next = silence_segments[i + 1][0] / sr
                silence_duration = start_of_next - end_of_speech

                if silence_duration >= self.silence_duration_threshold:
                    silences.append((end_of_speech, start_of_next))

            return silences

        except Exception as e:
            print(f"检测静音段失败: {e}")
            return []

    def sync_with_silence_detection(
        self,
        audio_path: str,
        visuals: List[Dict]
    ) -> List[TimedVisual]:
        silence_segments = self.detect_silence_segments(audio_path)

        if not silence_segments:
            return self._fallback_sync(visuals, audio_path)

        timed_visuals = []
        visual_index = 0
        current_time = 0.0

        for silence_start, silence_end in silence_segments:
            if visual_index < len(visuals):
                tv = TimedVisual(
                    image_path=visuals[visual_index].get("visual_id", ""),
                    start_time=current_time,
                    duration=silence_start - current_time
                )
                timed_visuals.append(tv)
                visual_index += 1

            current_time = silence_end

        if visual_index < len(visuals):
            tv = TimedVisual(
                image_path=visuals[visual_index].get("visual_id", ""),
                start_time=current_time,
                duration=visuals[visual_index].get("duration", 5.0)
            )
            timed_visuals.append(tv)

        return timed_visuals

    def _fallback_sync(self, visuals: List[Dict], audio_path: str) -> List[TimedVisual]:
        try:
            y, sr = librosa.load(audio_path, sr=None)
            total_duration = len(y) / sr
        except:
            total_duration = sum(v.get("duration", 5.0) for v in visuals)

        timed_visuals = []
        if visuals:
            duration_per_visual = total_duration / len(visuals)
            current_time = 0.0

            for i, visual in enumerate(visuals):
                tv = TimedVisual(
                    image_path=visual.get("visual_id", ""),
                    start_time=current_time,
                    duration=min(duration_per_visual, visual.get("duration", duration_per_visual))
                )
                timed_visuals.append(tv)
                current_time += tv.duration

        return timed_visuals

    def optimize_timing(self, timed_visuals: List[TimedVisual], audio_path: str) -> List[TimedVisual]:
        silence_segments = self.detect_silence_segments(audio_path)

        if not silence_segments:
            return timed_visuals

        optimized = []
        for tv in timed_visuals:
            best_silence = None
            min_diff = float('inf')

            for silence_start, silence_end in silence_segments:
                mid_point = (silence_start + silence_end) / 2
                diff = abs(mid_point - tv.start_time)

                if diff < min_diff and diff < 1.0:
                    min_diff = diff
                    best_silence = (silence_start, silence_end)

            if best_silence:
                tv.start_time = best_silence[0]
                tv.duration = max(tv.duration, best_silence[1] - best_silence[0])

            optimized.append(tv)

        return optimized