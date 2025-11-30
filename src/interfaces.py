"""Core interfaces for TTS engines and chapter detection strategies"""

from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from pathlib import Path
from dataclasses import dataclass


@dataclass
class TTSConfig:
    """Configuration for TTS engine"""
    voice: str
    rate: float = 1.0  # Speech rate multiplier (1.0 = normal)
    pitch: float = 0.0  # Pitch adjustment
    volume: float = 1.0  # Volume level (0.0 to 1.0)
    language: str = "zh-CN"  # Language code


class ITTSEngine(ABC):
    """Interface for text-to-speech engines"""
    
    @abstractmethod
    def initialize(self, config: TTSConfig) -> None:
        """Initialize the TTS engine with configuration"""
        pass
    
    @abstractmethod
    def text_to_speech(self, text: str, output_path: Path) -> bool:
        """
        Convert text to speech and save to file
        Returns True on success, False on failure
        """
        pass
    
    @abstractmethod
    def get_supported_voices(self) -> List[str]:
        """Return list of available voice identifiers"""
        pass
    
    @abstractmethod
    def validate_config(self, config: TTSConfig) -> tuple[bool, Optional[str]]:
        """
        Validate configuration
        Returns (is_valid, error_message)
        """
        pass
    
    @abstractmethod
    def cleanup(self) -> None:
        """Clean up resources"""
        pass


@dataclass
class Chapter:
    """Represents a chapter in the document"""
    number: int
    title: str
    start_page: int
    end_page: int
    text_content: str


class IChapterDetector(ABC):
    """Interface for chapter detection strategies"""
    
    @abstractmethod
    def detect_chapters(
        self, 
        pdf_path: Path, 
        extracted_text: str,
        pdf_metadata: Dict[str, Any]
    ) -> List[Chapter]:
        """
        Detect chapters in the PDF
        Returns list of Chapter objects
        """
        pass
    
    @abstractmethod
    def get_strategy_name(self) -> str:
        """Return human-readable strategy name"""
        pass
