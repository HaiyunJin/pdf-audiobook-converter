"""Audio packaging - MP3 generation and M4B merging"""

import logging
from pathlib import Path
from typing import List, Optional
import subprocess
import json

from src.interfaces import Chapter
from src.models import ChapterMetadata, AudiobookMetadata, ConversionConfig
from src.utils import sanitize_filename
from src.exceptions import FileSystemError

logger = logging.getLogger(__name__)


class AudioPackager:
    """Handles audio file generation and packaging"""
    
    def __init__(self, config: ConversionConfig):
        self.config = config
        self.output_dir = config.output_dir
        
    def create_output_directory(self) -> None:
        """Create output directory if it doesn't exist"""
        try:
            self.output_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"Output directory ready: {self.output_dir}")
        except Exception as e:
            raise FileSystemError(f"Failed to create output directory: {e}")
    
    def generate_chapter_filename(self, chapter: Chapter) -> str:
        """
        Generate filename for a chapter audio file
        
        Args:
            chapter: Chapter object
            
        Returns:
            Filename string (e.g., "01_chapter_title.mp3")
        """
        # Sanitize chapter title
        safe_title = sanitize_filename(chapter.title)
        
        # Format: 01_title.mp3, 02_title.mp3, etc.
        filename = f"{chapter.number:02d}_{safe_title}.mp3"
        
        return filename
    
    def get_chapter_audio_path(self, chapter: Chapter) -> Path:
        """Get full path for chapter audio file"""
        filename = self.generate_chapter_filename(chapter)
        return self.output_dir / filename
    
    def should_generate_audio(self, audio_path: Path) -> bool:
        """
        Check if audio should be generated based on overwrite settings
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            True if should generate, False if should skip
        """
        if not audio_path.exists():
            return True
        
        if self.config.overwrite_existing:
            logger.info(f"Overwriting existing file: {audio_path.name}")
            return True
        else:
            logger.info(f"Skipping existing file: {audio_path.name}")
            return False
    
    def get_audio_duration(self, audio_path: Path) -> float:
        """
        Get duration of audio file in seconds using ffprobe
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Duration in seconds, or 0.0 if cannot determine
        """
        try:
            # Try using ffprobe
            result = subprocess.run(
                [
                    'ffprobe',
                    '-v', 'error',
                    '-show_entries', 'format=duration',
                    '-of', 'default=noprint_wrappers=1:nokey=1',
                    str(audio_path)
                ],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                duration = float(result.stdout.strip())
                return duration
        except (subprocess.TimeoutExpired, FileNotFoundError, ValueError) as e:
            logger.warning(f"Could not get duration for {audio_path.name}: {e}")
        
        # Fallback: estimate based on file size (rough approximation)
        # Assume ~8KB per second for 64kbps MP3
        try:
            file_size = audio_path.stat().st_size
            estimated_duration = file_size / 8000  # bytes per second
            logger.debug(f"Estimated duration for {audio_path.name}: {estimated_duration:.1f}s")
            return estimated_duration
        except Exception:
            return 0.0
    
    def create_metadata(
        self,
        chapters: List[Chapter],
        chapter_files: List[Path],
        pdf_name: str,
        tts_engine: str,
        voice: str
    ) -> AudiobookMetadata:
        """
        Create audiobook metadata from chapters and audio files
        
        Args:
            chapters: List of Chapter objects
            chapter_files: List of paths to generated audio files
            pdf_name: Name of source PDF
            tts_engine: TTS engine used
            voice: Voice used
            
        Returns:
            AudiobookMetadata object
        """
        chapter_metadata_list = []
        cumulative_time = 0.0
        
        for chapter, audio_file in zip(chapters, chapter_files):
            if not audio_file.exists():
                logger.warning(f"Audio file not found for chapter {chapter.number}: {audio_file}")
                continue
            
            duration = self.get_audio_duration(audio_file)
            
            chapter_meta = ChapterMetadata(
                chapter_number=chapter.number,
                title=chapter.title,
                audio_file=audio_file.name,
                duration_seconds=duration,
                start_time=cumulative_time,
                end_time=cumulative_time + duration,
                source_pages=(chapter.start_page, chapter.end_page)
            )
            
            chapter_metadata_list.append(chapter_meta)
            cumulative_time += duration
        
        from datetime import datetime
        
        metadata = AudiobookMetadata(
            title=pdf_name,
            source_pdf=pdf_name,
            creation_date=datetime.now().isoformat(),
            total_duration=cumulative_time,
            chapters=chapter_metadata_list,
            tts_engine=tts_engine,
            voice_used=voice
        )
        
        return metadata
    
    def save_metadata(self, metadata: AudiobookMetadata) -> Path:
        """
        Save metadata to JSON file
        
        Args:
            metadata: AudiobookMetadata object
            
        Returns:
            Path to saved metadata file
        """
        metadata_path = self.output_dir / "audiobook_metadata.json"
        
        try:
            metadata.save_to_file(metadata_path)
            logger.info(f"Metadata saved to: {metadata_path}")
            return metadata_path
        except Exception as e:
            raise FileSystemError(f"Failed to save metadata: {e}")
    
    def check_ffmpeg_available(self) -> bool:
        """Check if ffmpeg is available"""
        try:
            result = subprocess.run(
                ['ffmpeg', '-version'],
                capture_output=True,
                timeout=5
            )
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False
    
    def merge_to_m4b(
        self,
        chapter_files: List[Path],
        metadata: AudiobookMetadata,
        output_filename: str = "audiobook.m4b"
    ) -> Optional[Path]:
        """
        Merge MP3 chapters into M4B audiobook with chapter markers
        
        Args:
            chapter_files: List of MP3 file paths
            metadata: AudiobookMetadata with chapter information
            output_filename: Name for output M4B file
            
        Returns:
            Path to M4B file if successful, None otherwise
        """
        if not self.check_ffmpeg_available():
            logger.error("ffmpeg not found. Please install ffmpeg to create M4B files.")
            logger.info("Install: brew install ffmpeg (macOS) or apt-get install ffmpeg (Linux)")
            return None
        
        m4b_path = self.output_dir / output_filename
        
        try:
            # Create concat file for ffmpeg
            concat_file = self.output_dir / "concat_list.txt"
            with open(concat_file, 'w', encoding='utf-8') as f:
                for chapter_file in chapter_files:
                    if chapter_file.exists():
                        # Use relative path or absolute path
                        f.write(f"file '{chapter_file.absolute()}'\n")
            
            # Create metadata file for chapters
            metadata_file = self.output_dir / "ffmpeg_metadata.txt"
            with open(metadata_file, 'w', encoding='utf-8') as f:
                f.write(";FFMETADATA1\n")
                for chapter_meta in metadata.chapters:
                    f.write("[CHAPTER]\n")
                    f.write("TIMEBASE=1/1000\n")
                    f.write(f"START={int(chapter_meta.start_time * 1000)}\n")
                    f.write(f"END={int(chapter_meta.end_time * 1000)}\n")
                    f.write(f"title={chapter_meta.title}\n")
            
            # Run ffmpeg to merge
            logger.info("Merging MP3 files to M4B...")
            result = subprocess.run(
                [
                    'ffmpeg',
                    '-f', 'concat',
                    '-safe', '0',
                    '-i', str(concat_file),
                    '-i', str(metadata_file),
                    '-map_metadata', '1',
                    '-c:a', 'aac',
                    '-b:a', self.config.audio_bitrate,
                    '-f', 'mp4',
                    '-y',  # Overwrite output file
                    str(m4b_path)
                ],
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            # Clean up temporary files
            concat_file.unlink(missing_ok=True)
            metadata_file.unlink(missing_ok=True)
            
            if result.returncode == 0 and m4b_path.exists():
                logger.info(f"M4B created successfully: {m4b_path}")
                logger.info(f"M4B size: {m4b_path.stat().st_size:,} bytes")
                return m4b_path
            else:
                logger.error(f"ffmpeg failed: {result.stderr}")
                return None
                
        except subprocess.TimeoutExpired:
            logger.error("M4B creation timed out")
            return None
        except Exception as e:
            logger.error(f"Failed to create M4B: {e}")
            return None
    
    def cleanup_mp3_files(self, chapter_files: List[Path]) -> None:
        """
        Remove MP3 files after M4B creation
        
        Args:
            chapter_files: List of MP3 file paths to remove
        """
        removed_count = 0
        for mp3_file in chapter_files:
            try:
                if mp3_file.exists():
                    mp3_file.unlink()
                    removed_count += 1
            except Exception as e:
                logger.warning(f"Could not remove {mp3_file.name}: {e}")
        
        logger.info(f"Removed {removed_count} intermediate MP3 files")
