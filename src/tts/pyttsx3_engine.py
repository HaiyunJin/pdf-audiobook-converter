"""pyttsx3 TTS engine implementation (offline fallback)"""

import pyttsx3
from pathlib import Path
from typing import List, Optional
import logging

from src.interfaces import ITTSEngine, TTSConfig
from src.exceptions import TTSEngineError

logger = logging.getLogger(__name__)


class Pyttsx3Engine(ITTSEngine):
    """
    Implementation using pyttsx3 (offline)
    - Completely offline
    - Uses system TTS
    - Fallback option
    """
    
    def __init__(self):
        self.engine: Optional[pyttsx3.Engine] = None
        self.config: Optional[TTSConfig] = None
    
    def initialize(self, config: TTSConfig) -> None:
        """Initialize the TTS engine with configuration"""
        is_valid, error_msg = self.validate_config(config)
        if not is_valid:
            raise TTSEngineError(f"Invalid configuration: {error_msg}")
        
        try:
            self.engine = pyttsx3.init()
            self.config = config
            
            # Set voice if specified
            if config.voice:
                voices = self.engine.getProperty('voices')
                voice_found = False
                
                for voice in voices:
                    if config.voice in voice.id or config.voice in voice.name:
                        self.engine.setProperty('voice', voice.id)
                        voice_found = True
                        break
                
                if not voice_found:
                    logger.warning(f"Voice '{config.voice}' not found, using default")
            
            # Set rate (words per minute)
            # pyttsx3 uses absolute WPM, not multiplier
            # Default is usually around 200 WPM
            base_rate = 200
            target_rate = int(base_rate * config.rate)
            self.engine.setProperty('rate', target_rate)
            
            # Set volume (0.0 to 1.0)
            self.engine.setProperty('volume', min(1.0, config.volume))
            
            logger.info(f"Initialized pyttsx3 TTS with rate: {target_rate} WPM")
            
        except Exception as e:
            raise TTSEngineError(f"Failed to initialize pyttsx3: {e}")
    
    def text_to_speech(self, text: str, output_path: Path) -> bool:
        """
        Convert text to speech and save to file
        
        Args:
            text: Text to convert
            output_path: Path to save audio file
            
        Returns:
            True on success, False on failure
        """
        if not self.engine:
            logger.error("TTS engine not initialized")
            return False
        
        if not text or not text.strip():
            logger.warning("Empty text provided for TTS")
            return False
        
        try:
            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save to file
            self.engine.save_to_file(text, str(output_path))
            self.engine.runAndWait()
            
            logger.info(f"Successfully generated audio: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"TTS conversion failed: {e}")
            return False
    
    def get_supported_voices(self) -> List[str]:
        """Return list of available voice identifiers"""
        try:
            if not self.engine:
                # Initialize temporarily to get voices
                temp_engine = pyttsx3.init()
                voices = temp_engine.getProperty('voices')
                temp_engine.stop()
            else:
                voices = self.engine.getProperty('voices')
            
            return [voice.id for voice in voices]
            
        except Exception as e:
            logger.error(f"Failed to get supported voices: {e}")
            return []
    
    def validate_config(self, config: TTSConfig) -> tuple[bool, Optional[str]]:
        """
        Validate configuration
        
        Returns:
            (is_valid, error_message)
        """
        if config.rate <= 0:
            return False, "Rate must be positive"
        
        if config.volume < 0 or config.volume > 1:
            return False, "Volume must be between 0 and 1"
        
        return True, None
    
    def cleanup(self) -> None:
        """Clean up resources"""
        if self.engine:
            try:
                self.engine.stop()
            except Exception as e:
                logger.warning(f"Error stopping engine: {e}")
            self.engine = None
        
        self.config = None
        logger.info("pyttsx3 engine cleaned up")
