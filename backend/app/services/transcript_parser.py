import re
import os
from typing import List, Dict, Any, Tuple
import docx

class TranscriptParser:
    """Parses various transcript formats (TXT, VTT, SRT, DOCX) into structured segments."""

    @staticmethod
    def parse_file(file_path: str, file_format: str) -> Tuple[str, List[Dict[str, Any]]]:
        format_lower = file_format.lower().replace(".", "")
        if format_lower == "txt":
            return TranscriptParser.parse_txt(file_path)
        elif format_lower == "vtt":
            return TranscriptParser.parse_vtt(file_path)
        elif format_lower == "srt":
            return TranscriptParser.parse_srt(file_path)
        elif format_lower == "docx":
            return TranscriptParser.parse_docx(file_path)
        else:
            raise ValueError(f"Unsupported transcript format: {file_format}")

    @staticmethod
    def parse_txt(file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()

        lines = raw_text.splitlines()
        segments = []
        current_speaker = "Unknown"
        current_time = "00:00:00"
        current_buffer = []

        # Patterns like:
        # [00:01:23] John Doe: Hello team
        # John Doe (00:01:23): Hello team
        # John Doe: Hello team
        # [00:01:23] Hello team
        pattern_timed_speaker = re.compile(
            r"^(?:\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s+)?([A-Za-z0-9\s._'-]+?)(?:\s*\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?)?:\s*(.*)$"
        )

        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue

            match = pattern_timed_speaker.match(line_str)
            if match:
                time_pre, speaker_candidate, time_post, content = match.groups()
                # If speaker candidate is too long, it might just be regular text with a colon
                if len(speaker_candidate.strip()) <= 40 and not speaker_candidate.strip().lower().startswith("http"):
                    if current_buffer:
                        segments.append({
                            "segment_order": len(segments) + 1,
                            "speaker": current_speaker,
                            "start_time": current_time,
                            "end_time": None,
                            "timestamp_str": current_time,
                            "content": " ".join(current_buffer)
                        })
                        current_buffer = []

                    timestamp = time_pre or time_post or current_time
                    current_speaker = speaker_candidate.strip()
                    current_time = timestamp if timestamp else current_time
                    if content.strip():
                        current_buffer.append(content.strip())
                    continue

            current_buffer.append(line_str)

        if current_buffer:
            segments.append({
                "segment_order": len(segments) + 1,
                "speaker": current_speaker,
                "start_time": current_time,
                "end_time": None,
                "timestamp_str": current_time,
                "content": " ".join(current_buffer)
            })

        # If no speakers or timestamps matched, split by paragraphs
        if not segments and raw_text.strip():
            paragraphs = [p.strip() for p in raw_text.split("\n\n") if p.strip()]
            for i, p in enumerate(paragraphs):
                segments.append({
                    "segment_order": i + 1,
                    "speaker": "Speaker",
                    "start_time": f"00:{i:02d}:00",
                    "end_time": None,
                    "timestamp_str": f"00:{i:02d}:00",
                    "content": p
                })

        return raw_text, segments

    @staticmethod
    def parse_vtt(file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()

        lines = raw_text.splitlines()
        segments = []
        i = 0
        n = len(lines)
        time_pattern = re.compile(r"(\d{2}:\d{2}(?::\d{2})?(?:\.\d{3})?)\s*-->\s*(\d{2}:\d{2}(?::\d{2})?(?:\.\d{3})?)")
        voice_pattern = re.compile(r"<v\s+([^>]+)>(.*)")

        while i < n:
            line = lines[i].strip()
            if not line or line.startswith("WEBVTT") or line.startswith("NOTE"):
                i += 1
                continue

            time_match = time_pattern.search(line)
            if time_match:
                start_time = time_match.group(1).split(".")[0]
                end_time = time_match.group(2).split(".")[0]
                i += 1

                content_lines = []
                speaker = "Unknown"

                while i < n and lines[i].strip():
                    text_line = lines[i].strip()
                    v_match = voice_pattern.match(text_line)
                    if v_match:
                        speaker = v_match.group(1)
                        content_lines.append(v_match.group(2).replace("</v>", ""))
                    else:
                        # Check for Speaker: Text
                        spk_match = re.match(r"^([A-Za-z0-9\s._'-]+):\s*(.*)", text_line)
                        if spk_match and len(spk_match.group(1)) <= 40:
                            speaker = spk_match.group(1)
                            content_lines.append(spk_match.group(2))
                        else:
                            content_lines.append(text_line)
                    i += 1

                content = " ".join(content_lines).strip()
                if content:
                    segments.append({
                        "segment_order": len(segments) + 1,
                        "speaker": speaker,
                        "start_time": start_time,
                        "end_time": end_time,
                        "timestamp_str": start_time,
                        "content": content
                    })
            else:
                i += 1

        return raw_text, segments

    @staticmethod
    def parse_srt(file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_text = f.read()

        lines = raw_text.splitlines()
        segments = []
        i = 0
        n = len(lines)
        time_pattern = re.compile(r"(\d{2}:\d{2}:\d{2}(?:,\d{3})?)\s*-->\s*(\d{2}:\d{2}:\d{2}(?:,\d{3})?)")

        while i < n:
            line = lines[i].strip()
            if not line:
                i += 1
                continue

            # SRT block can start with sequence number
            if line.isdigit() and i + 1 < n and "-->" in lines[i + 1]:
                i += 1
                line = lines[i].strip()

            time_match = time_pattern.search(line)
            if time_match:
                start_time = time_match.group(1).split(",")[0]
                end_time = time_match.group(2).split(",")[0]
                i += 1

                content_lines = []
                speaker = "Unknown"

                while i < n and lines[i].strip():
                    text_line = lines[i].strip()
                    spk_match = re.match(r"^([A-Za-z0-9\s._'-]+):\s*(.*)", text_line)
                    if spk_match and len(spk_match.group(1)) <= 40:
                        speaker = spk_match.group(1)
                        content_lines.append(spk_match.group(2))
                    else:
                        content_lines.append(text_line)
                    i += 1

                content = " ".join(content_lines).strip()
                if content:
                    segments.append({
                        "segment_order": len(segments) + 1,
                        "speaker": speaker,
                        "start_time": start_time,
                        "end_time": end_time,
                        "timestamp_str": start_time,
                        "content": content
                    })
            else:
                i += 1

        return raw_text, segments

    @staticmethod
    def parse_docx(file_path: str) -> Tuple[str, List[Dict[str, Any]]]:
        doc = docx.Document(file_path)
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        raw_text = "\n\n".join(paragraphs)

        segments = []
        pattern_timed_speaker = re.compile(
            r"^(?:\[?(\d{1,2}:\d{2}(?::\d{2})?)\]?\s+)?([A-Za-z0-9\s._'-]+?)(?:\s*\(?(\d{1,2}:\d{2}(?::\d{2})?)\)?)?:\s*(.*)$"
        )

        for i, text in enumerate(paragraphs):
            text_str = text.strip()
            match = pattern_timed_speaker.match(text_str)
            if match:
                time_pre, spk, time_post, content = match.groups()
                timestamp = time_pre or time_post or f"00:{i:02d}:00"
                segments.append({
                    "segment_order": len(segments) + 1,
                    "speaker": spk.strip(),
                    "start_time": timestamp,
                    "end_time": None,
                    "timestamp_str": timestamp,
                    "content": content.strip()
                })
            else:
                segments.append({
                    "segment_order": len(segments) + 1,
                    "speaker": "Speaker",
                    "start_time": f"00:{i:02d}:00",
                    "end_time": None,
                    "timestamp_str": f"00:{i:02d}:00",
                    "content": text_str
                })

        return raw_text, segments
