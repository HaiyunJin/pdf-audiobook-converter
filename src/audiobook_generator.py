"""Main orchestrator for audiobook generation"""

import logging
from pathlib import Path
from typing import List, Optional, Dict, Any
import time

from src.models import ConversionConfig
from src.interfaces import ITTSEngine, IChapterDetector, Chapter, TTSConfig
from src.pdf_processor import PDFProcessor
from src.text_filter import TextFilter
from src.text_preprocessor import TextPreprocessor
from src.audio_packager import AudioPackager
from src.exceptions import (
    AudiobookError,
    PDFExtractionError,
    TTSEngineError,
    ConfigurationError,
    ChapterConversionError
)

# Import TTS engines
from src.tts.edge_tts_engine import EdgeTTSEngine
from src.tts.pyttsx3_engine import Pyttsx3Engine

# Import chapter detectors
from src.chapter_detection.bookmark_detector import BookmarkChapterDetector
from src.chapter_detection.pattern_detector import PatternChapterDetector
from src.chapter_detection.page_split_detector import PageSplitDetector

logger = logging.getLogger(__name__)


class AudiobookGenerator:
    """Main orchestrator for PDF to audiobook conversion"""
    
    def __init__(self, config: ConversionConfig):
        self.config = config
        self.pdf_processor = PDFProcessor()
        self.text_filter = TextFilter(config)
        self.text_preprocessor = TextPreprocessor()
        self.audio_packager = AudioPackager(config)
        
        self.tts_engine: Optional[ITTSEngine] = None
        self.chapter_detector: Optional[IChapterDetector] = None
        
        self.failed_chapters: List[tuple[int, str]] = []
        self.successful_chapters: List[int] = []
        
    def validate_config(self) -> None:
        """Validate configuration before processing"""
        if not self.config.pdf_path.exists():
            raise ConfigurationError(f"PDF file not found: {self.config.pdf_path}")
        
        if not self.config.pdf_path.is_file():
            raise ConfigurationError(f"Path is not a file: {self.config.pdf_path}")
        
        # Validate TTS engine selection
        if self.config.tts_engine not in ["edge", "pyttsx3"]:
            raise ConfigurationError(f"Invalid TTS engine: {self.config.tts_engine}")
        
        # Validate chapter strategy
        if self.config.chapter_strategy not in ["bookmark", "pattern", "page"]:
            raise ConfigurationError(f"Invalid chapter strategy: {self.config.chapter_strategy}")
        
        logger.info("Configuration validated successfully")
    
    def initialize_tts_engine(self) -> None:
        """Initialize the selected TTS engine"""
        logger.info(f"Initializing TTS engine: {self.config.tts_engine}")
        
        # Create TTS config
        tts_config = TTSConfig(
            voice=self.config.voice,
            rate=self.config.speech_rate,
            pitch=self.config.speech_pitch,
            volume=self.config.speech_volume,
            language="zh-CN"
        )
        
        # Select and initialize engine
        try:
            if self.config.tts_engine == "edge":
                self.tts_engine = EdgeTTSEngine()
            elif self.config.tts_engine == "pyttsx3":
                self.tts_engine = Pyttsx3Engine()
            else:
                raise TTSEngineError(f"Unknown TTS engine: {self.config.tts_engine}")
            
            self.tts_engine.initialize(tts_config)
            logger.info(f"TTS engine initialized: {self.config.tts_engine}")
            
        except Exception as e:
            raise TTSEngineError(f"Failed to initialize TTS engine: {e}")
    
    def initialize_chapter_detector(self) -> None:
        """Initialize the selected chapter detection strategy"""
        logger.info(f"Initializing chapter detector: {self.config.chapter_strategy}")
        
        try:
            if self.config.chapter_strategy == "bookmark":
                self.chapter_detector = BookmarkChapterDetector()
            elif self.config.chapter_strategy == "pattern":
                patterns = self.config.custom_patterns
                self.chapter_detector = PatternChapterDetector(patterns)
            elif self.config.chapter_strategy == "page":
                self.chapter_detector = PageSplitDetector(self.config.pages_per_chapter)
            else:
                raise ConfigurationError(f"Unknown chapter strategy: {self.config.chapter_strategy}")
            
            logger.info(f"Chapter detector initialized: {self.chapter_detector.get_strategy_name()}")
            
        except Exception as e:
            raise ConfigurationError(f"Failed to initialize chapter detector: {e}")
    
    def extract_and_filter_text(self) -> tuple[str, Dict[str, Any]]:
        """Extract and filter text from PDF"""
        logger.info(f"Extracting text from: {self.config.pdf_path.name}")
        
        try:
            # Extract RAW text (for chapter detection)
            raw_text = self.pdf_processor.extract_text(self.config.pdf_path)
            
            # Extract metadata
            metadata = self.pdf_processor.extract_metadata(self.config.pdf_path)
            
            # Note: We return raw text here for chapter detection
            # Filtering will be applied later to individual chapters if needed
            logger.info(f"Text extraction complete: {len(raw_text)} characters")
            return raw_text, metadata
            
        except Exception as e:
            raise PDFExtractionError(f"Failed to extract text from PDF: {e}")
    
    def detect_chapters(self, text: str, metadata: Dict[str, Any]) -> List[Chapter]:
        """Detect chapters in the PDF"""
        logger.info("Detecting chapters...")
        
        try:
            chapters = self.chapter_detector.detect_chapters(
                self.config.pdf_path,
                text,
                metadata
            )
            
            if not chapters:
                logger.warning("No chapters detected, falling back to page split")
                # Fallback to page split
                fallback_detector = PageSplitDetector(self.config.pages_per_chapter)
                chapters = fallback_detector.detect_chapters(
                    self.config.pdf_path,
                    text,
                    metadata
                )
            
            logger.info(f"Detected {len(chapters)} chapters")
            return chapters
            
        except Exception as e:
            logger.error(f"Chapter detection failed: {e}")
            # Last resort fallback
            logger.info("Using fallback: single chapter for entire document")
            return [Chapter(
                number=1,
                title="Complete Document",
                start_page=1,
                end_page=metadata.get('page_count', 1),
                text_content=text
            )]
    
    def convert_chapter_to_audio(self, chapter: Chapter) -> Optional[Path]:
        """
        Convert a single chapter to audio
        
        Returns:
            Path to audio file if successful, None otherwise
        """
        audio_path = self.audio_packager.get_chapter_audio_path(chapter)
        
        # Check if should generate
        if not self.audio_packager.should_generate_audio(audio_path):
            return audio_path if audio_path.exists() else None
        
        logger.info(f"Converting chapter {chapter.number}: {chapter.title}")
        
        try:
            # Preprocess text: add chapter title and normalize line breaks
            processed_text = self.text_preprocessor.prepare_chapter_text(
                chapter.title,
                chapter.text_content,
                include_title=True  # Read chapter title at the beginning
            )
            
            # Additional cleaning for TTS
            processed_text = self.text_preprocessor.clean_for_tts(processed_text)
            
            # Generate audio
            success = self.tts_engine.text_to_speech(processed_text, audio_path)
            
            if success and audio_path.exists():
                logger.info(f"✓ Chapter {chapter.number} complete: {audio_path.name}")
                return audio_path
            else:
                logger.error(f"✗ Chapter {chapter.number} failed: audio not generated")
                return None
                
        except Exception as e:
            logger.error(f"✗ Chapter {chapter.number} failed: {e}")
            return None
    
    def convert_chapters_to_audio(self, chapters: List[Chapter]) -> List[Path]:
        """
        Convert all chapters to audio files
        
        Returns:
            List of paths to successfully generated audio files
        """
        logger.info(f"Converting {len(chapters)} chapters to audio...")
        
        audio_files = []
        
        for i, chapter in enumerate(chapters, 1):
            # Progress update
            progress = (i / len(chapters)) * 100
            logger.info(f"Progress: {progress:.1f}% ({i}/{len(chapters)})")
            
            try:
                audio_path = self.convert_chapter_to_audio(chapter)
                
                if audio_path:
                    audio_files.append(audio_path)
                    self.successful_chapters.append(chapter.number)
                else:
                    self.failed_chapters.append((chapter.number, "Audio generation failed"))
                    
            except Exception as e:
                error_msg = str(e)
                self.failed_chapters.append((chapter.number, error_msg))
                logger.error(f"Chapter {chapter.number} conversion error: {error_msg}")
                # Continue with next chapter
                continue
        
        logger.info(f"Audio conversion complete: {len(audio_files)}/{len(chapters)} successful")
        return audio_files
    
    def generate_summary(self, start_time: float, chapters: List[Chapter], audio_files: List[Path]) -> str:
        """Generate conversion summary"""
        elapsed_time = time.time() - start_time
        
        summary = [
            "\n" + "="*60,
            "Audiobook Generation Summary",
            "="*60,
            f"Source PDF: {self.config.pdf_path.name}",
            f"Output Directory: {self.config.output_dir}",
            f"Processing Time: {elapsed_time:.1f} seconds",
            "",
            f"Total Chapters: {len(chapters)}",
            f"Successful: {len(self.successful_chapters)}",
            f"Failed: {len(self.failed_chapters)}",
        ]
        
        if self.failed_chapters:
            summary.append("\nFailed Chapters:")
            for chapter_num, reason in self.failed_chapters:
                summary.append(f"  - Chapter {chapter_num}: {reason}")
        
        if audio_files:
            total_size = sum(f.stat().st_size for f in audio_files if f.exists())
            summary.append(f"\nTotal Audio Size: {total_size:,} bytes ({total_size/1024/1024:.1f} MB)")
        
        summary.append("="*60)
        
        return "\n".join(summary)
    
    def convert(self) -> bool:
        """
        Main conversion method
        
        Returns:
            True if conversion completed (even with some failures), False if fatal error
        """
        start_time = time.time()
        
        try:
            # Validate configuration
            logger.info("Starting audiobook generation...")
            self.validate_config()
            
            # Create output directory
            self.audio_packager.create_output_directory()
            
            # Initialize TTS engine
            self.initialize_tts_engine()
            
            # Initialize chapter detector
            self.initialize_chapter_detector()
            
            # Extract and filter text
            text, metadata = self.extract_and_filter_text()
            
            # Detect chapters
            chapters = self.detect_chapters(text, metadata)
            logger.info(f"Total chapters to convert: {len(chapters)}")
            
            # Convert chapters to audio
            audio_files = self.convert_chapters_to_audio(chapters)
            
            if not audio_files:
                logger.error("No audio files were generated")
                return False
            
            # Create metadata
            logger.info("Generating metadata...")
            metadata_obj = self.audio_packager.create_metadata(
                chapters=chapters,
                chapter_files=audio_files,
                pdf_name=self.config.pdf_path.stem,
                tts_engine=self.config.tts_engine,
                voice=self.config.voice
            )
            
            # Save metadata
            self.audio_packager.save_metadata(metadata_obj)
            
            # Create M4B if requested
            if self.config.create_m4b:
                logger.info("Creating M4B audiobook...")
                m4b_path = self.audio_packager.merge_to_m4b(
                    audio_files,
                    metadata_obj,
                    f"{self.config.pdf_path.stem}.m4b"
                )
                
                if m4b_path:
                    logger.info(f"M4B created: {m4b_path}")
                    
                    # Clean up MP3 files if requested
                    if not self.config.keep_mp3_files:
                        logger.info("Cleaning up intermediate MP3 files...")
                        self.audio_packager.cleanup_mp3_files(audio_files)
                else:
                    logger.warning("M4B creation failed, keeping MP3 files")
            
            # Print summary
            summary = self.generate_summary(start_time, chapters, audio_files)
            print(summary)
            logger.info("Audiobook generation complete!")
            
            return True
            
        except (PDFExtractionError, TTSEngineError, ConfigurationError) as e:
            logger.error(f"Fatal error: {e}")
            return False
            
        except Exception as e:
            logger.error(f"Unexpected error: {e}", exc_info=True)
            return False
            
        finally:
            # Cleanup TTS engine
            if self.tts_engine:
                self.tts_engine.cleanup()
