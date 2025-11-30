"""Chapter detection by splitting pages into equal chunks"""

from pathlib import Path
from typing import List, Dict, Any
import logging

from src.interfaces import IChapterDetector, Chapter

logger = logging.getLogger(__name__)


class PageSplitDetector(IChapterDetector):
    """
    Simple fallback: splits by page count
    Used when no other structure is available
    """
    
    def __init__(self, pages_per_chapter: int = 10):
        self.pages_per_chapter = pages_per_chapter
    
    def detect_chapters(
        self,
        pdf_path: Path,
        extracted_text: str,
        pdf_metadata: Dict[str, Any]
    ) -> List[Chapter]:
        """
        Detect chapters by splitting pages into equal chunks
        
        Args:
            pdf_path: Path to PDF file
            extracted_text: Full extracted text
            pdf_metadata: PDF metadata including page count
            
        Returns:
            List of Chapter objects
        """
        page_count = pdf_metadata.get('page_count', 1)
        
        if page_count == 0:
            logger.warning("PDF has 0 pages, cannot create chapters")
            return []
        
        chapters = []
        chapter_num = 1
        
        # Calculate how many chapters we'll have
        num_chapters = (page_count + self.pages_per_chapter - 1) // self.pages_per_chapter
        
        # Estimate characters per page for text splitting
        chars_per_page = len(extracted_text) / page_count if page_count > 0 else len(extracted_text)
        
        for start_page in range(1, page_count + 1, self.pages_per_chapter):
            end_page = min(start_page + self.pages_per_chapter - 1, page_count)
            
            # Calculate text positions
            start_char = int((start_page - 1) * chars_per_page)
            end_char = int(end_page * chars_per_page)
            
            # Extract chapter text
            chapter_text = extracted_text[start_char:end_char].strip()
            
            # Create chapter title
            if num_chapters == 1:
                title = "Complete Document"
            else:
                title = f"Pages {start_page}-{end_page}"
            
            chapter = Chapter(
                number=chapter_num,
                title=title,
                start_page=start_page,
                end_page=end_page,
                text_content=chapter_text
            )
            chapters.append(chapter)
            chapter_num += 1
        
        logger.info(f"Created {len(chapters)} chapters by page splitting ({self.pages_per_chapter} pages per chapter)")
        return chapters
    
    def get_strategy_name(self) -> str:
        """Return human-readable strategy name"""
        return f"Page Split ({self.pages_per_chapter} pages/chapter)"
