"""Data models for audiobook conversion"""

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List
import json
from datetime import datetime


@dataclass
class ConversionConfig:
    """Main configuration for audiobook conversion"""
    
    # Input/Output
    pdf_path: Path
    output_dir: Path
    
    # TTS Settings
    tts_engine: str = "edge"  # "edge" or "pyttsx3"
    voice: str = "zh-CN-XiaoxiaoNeural"  # Default Chinese voice
    speech_rate: float = 1.0
    speech_pitch: float = 0.0
    speech_volume: float = 1.0
    
    # Text Filtering
    remove_headers: bool = True
    remove_footers: bool = True
    remove_page_numbers: bool = True
    header_patterns: Optional[List[str]] = None
    footer_patterns: Optional[List[str]] = None
    
    # Chapter Detection
    chapter_strategy: str = "bookmark"  # "bookmark", "pattern", or "page"
    pages_per_chapter: int = 10
    custom_patterns: Optional[List[str]] = None
    
    # Output Options
    create_m4b: bool = True
    keep_mp3_files: bool = True
    overwrite_existing: bool = False
    
    # Audio Format
    audio_bitrate: str = "64k"
    audio_format: str = "mp3"


@dataclass
class ChapterMetadata:
    """Metadata for a single chapter"""
    chapter_number: int
    title: str
    audio_file: str
    duration_seconds: float
    start_time: float  # For M4B timestamp
    end_time: float
    source_pages: tuple[int, int]  # (start_page, end_page)


@dataclass
class AudiobookMetadata:
    """Complete audiobook metadata"""
    title: str
    source_pdf: str
    creation_date: str
    total_duration: float
    chapters: List[ChapterMetadata]
    tts_engine: str
    voice_used: str
    
    def to_json(self) -> str:
        """Serialize to JSON"""
        data = asdict(self)
        return json.dumps(data, indent=2, ensure_ascii=False)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'AudiobookMetadata':
        """Deserialize from JSON"""
        data = json.loads(json_str)
        # Convert chapter dicts back to ChapterMetadata objects
        chapters = [ChapterMetadata(**ch) for ch in data['chapters']]
        data['chapters'] = chapters
        return cls(**data)
    
    def save_to_file(self, file_path: Path) -> None:
        """Save metadata to JSON file"""
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())
    
    @classmethod
    def load_from_file(cls, file_path: Path) -> 'AudiobookMetadata':
        """Load metadata from JSON file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return cls.from_json(f.read())
