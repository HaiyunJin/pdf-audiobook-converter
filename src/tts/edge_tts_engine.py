"""Microsoft Edge TTS engine implementation"""

import asyncio
import edge_tts
from pathlib import Path
from typing import List, Optional
import logging

from src.interfaces import ITTSEngine, TTSConfig
from src.exceptions import TTSEngineError

logger = logging.getLogger(__name__)


class EdgeTTSEngine(ITTSEngine):
    """
    Implementation using Microsoft Edge TTS
    - Free, no API key required
    - High-quality neural voices
    - Excellent Chinese language support
    """
    
    def __init__(self):
        self.config: Optional[TTSConfig] = None
        self._voices_cache: Optional[List[str]] = None
    
    def initialize(self, config: TTSConfig) -> None:
        """Initialize the TTS engine with configuration"""
        is_valid, error_msg = self.validate_config(config)
        if not is_valid:
            raise TTSEngineError(f"Invalid configuration: {error_msg}")
        
        self.config = config
        logger.info(f"Initialized Edge TTS with voice: {config.voice}")
    
    def text_to_speech(self, text: str, output_path: Path) -> bool:
        """
        Convert text to speech and save to file
        
        Args:
            text: Text to convert
            output_path: Path to save audio file
            
        Returns:
            True on success, False on failure
        """
        if not self.config:
            logger.error("TTS engine not initialized")
            return False
        
        if not text or not text.strip():
            logger.warning("Empty text provided for TTS")
            return False
        
        try:
            # Run async TTS in sync context
            asyncio.run(self._async_text_to_speech(text, output_path))
            logger.info(f"Successfully generated audio: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"TTS conversion failed: {e}")
            return False
    
    async def _async_text_to_speech(self, text: str, output_path: Path) -> None:
        """Async implementation of text to speech"""
        # Create communicate object
        rate_str = self._format_rate(self.config.rate)
        volume_str = self._format_volume(self.config.volume)
        pitch_str = self._format_pitch(self.config.pitch)
        
        communicate = edge_tts.Communicate(
            text,
            self.config.voice,
            rate=rate_str,
            volume=volume_str,
            pitch=pitch_str
        )
        
        # Save to file
        await communicate.save(str(output_path))
    
    def _format_rate(self, rate: float) -> str:
        """Format rate for Edge TTS (e.g., '+50%' or '-25%')"""
        if rate == 1.0:
            return "+0%"
        
        percentage = int((rate - 1.0) * 100)
        sign = "+" if percentage >= 0 else ""
        return f"{sign}{percentage}%"
    
    def _format_volume(self, volume: float) -> str:
        """Format volume for Edge TTS (e.g., '+50%' or '-25%')"""
        if volume == 1.0:
            return "+0%"
        
        percentage = int((volume - 1.0) * 100)
        sign = "+" if percentage >= 0 else ""
        return f"{sign}{percentage}%"
    
    def _format_pitch(self, pitch: float) -> str:
        """Format pitch for Edge TTS (e.g., '+5Hz' or '-10Hz')"""
        if pitch == 0.0:
            return "+0Hz"
        
        sign = "+" if pitch >= 0 else ""
        return f"{sign}{int(pitch)}Hz"
    
    def get_supported_voices(self) -> List[str]:
        """Return list of available voice identifiers"""
        if self._voices_cache:
            return self._voices_cache
        
        try:
            # Get voices synchronously
            voices = asyncio.run(edge_tts.list_voices())
            voice_ids = [v['ShortName'] for v in voices]
            self._voices_cache = voice_ids
            return voice_ids
            
        except Exception as e:
            logger.error(f"Failed to get supported voices: {e}")
            # Return some common Chinese voices as fallback
            return [
                "zh-CN-XiaoxiaoNeural",
                "zh-CN-YunxiNeural",
                "zh-CN-YunjianNeural",
                "zh-CN-XiaoyiNeural",
            ]
    
    def validate_config(self, config: TTSConfig) -> tuple[bool, Optional[str]]:
        """
        Validate configuration
        
        Returns:
            (is_valid, error_message)
        """
        if not config.voice:
            return False, "Voice must be specified"
        
        if config.rate <= 0:
            return False, "Rate must be positive"
        
        if config.volume < 0 or config.volume > 2:
            return False, "Volume must be between 0 and 2"
        
        # Note: We don't validate if voice exists in supported voices
        # because that requires an async call and might fail
        # The actual TTS call will fail if voice is invalid
        
        return True, None
    
    def cleanup(self) -> None:
        """Clean up resources"""
        self.config = None
        self._voices_cache = None
        logger.info("Edge TTS engine cleaned up")
