"""Chapter detection using text pattern analysis"""

import re
from pathlib import Path
from typing import List, Dict, Any, Optional
import logging
from collections import Counter

from src.interfaces import IChapterDetector, Chapter
from src.pdf_processor import PDFProcessor

logger = logging.getLogger(__name__)


class PatternChapterDetector(IChapterDetector):
    """
    Detects chapters using text pattern analysis
    - Looks for common chapter markers (第X章, Chapter X, etc.)
    - Identifies heading patterns
    - Filters out TOC entries
    """
    
    def __init__(self, patterns: Optional[List[str]] = None):
        self.patterns = patterns or self._default_chinese_patterns()
    
    def _default_chinese_patterns(self) -> List[str]:
        """Default patterns for Chinese and English chapter markers"""
        return [
            r'第[一二三四五六七八九十百千\d]+章',  # 第X章
            r'第[一二三四五六七八九十百千\d]+节',  # 第X节
            r'Chapter\s+\d+',
            r'CHAPTER\s+\d+',
            r'第\s*\d+\s*章',  # 第 1 章 (with spaces)
        ]
    
    def _identify_toc_pages(self, pdf_path: Path) -> List[int]:
        """
        Identify pages that are likely Table of Contents
        
        Returns:
            List of page numbers that appear to be TOC
        """
        processor = PDFProcessor()
        pages = processor.extract_text_by_page(pdf_path)
        
        toc_pages = []
        
        for page_num, page_text in enumerate(pages, start=1):
            if not page_text or len(page_text) < 50:
                continue
            
            # Count chapter markers on this page
            chapter_count = 0
            for pattern in self.patterns:
                matches = re.findall(pattern, page_text)
                chapter_count += len(matches)
            
            # If page has 3+ chapter markers, it's likely TOC
            if chapter_count >= 3:
                toc_pages.append(page_num)
                logger.debug(f"Page {page_num} identified as TOC ({chapter_count} chapter markers)")
        
        return toc_pages
    
    def detect_chapters(
        self,
        pdf_path: Path,
        extracted_text: str,
        pdf_metadata: Dict[str, Any]
    ) -> List[Chapter]:
        """
        Detect chapters using text patterns
        
        Args:
            pdf_path: Path to PDF file
            extracted_text: Full extracted text
            pdf_metadata: PDF metadata including page count
            
        Returns:
            List of Chapter objects
        """
        # First, identify TOC pages to skip
        toc_pages = self._identify_toc_pages(pdf_path)
        if toc_pages:
            logger.info(f"Identified TOC pages: {toc_pages}")
        
        # Get page-by-page text to map chapters to pages
        processor = PDFProcessor()
        pages = processor.extract_text_by_page(pdf_path)
        
        # Find chapter markers with their page numbers
        chapter_positions = []
        cumulative_chars = 0
        
        for page_num, page_text in enumerate(pages, start=1):
            # Skip TOC pages
            if page_num in toc_pages:
                cumulative_chars += len(page_text) + 2  # +2 for page separator
                continue
            
            if not page_text:
                cumulative_chars += 2
                continue
            
            lines = page_text.split('\n')
            
            for line in lines:
                line_stripped = line.strip()
                if not line_stripped:
                    continue
                
                # Check if line matches any chapter pattern
                for pattern in self.patterns:
                    match = re.search(pattern, line_stripped)
                    if match:
                        # Check if this is a standalone chapter heading
                        # Requirements:
                        # 1. Line should be relatively short (< 50 chars)
                        # 2. Chapter marker must be at the START of the line (position 0)
                        # 3. Should not contain sentence punctuation before the marker
                        
                        if len(line_stripped) > 50:
                            # Too long, likely a paragraph
                            continue
                        
                        # Chapter marker must be at the very beginning
                        if match.start() != 0:
                            # Not at start, likely in a sentence
                            logger.debug(f"Skipping paragraph mention on page {page_num}: {line_stripped[:50]}")
                            continue
                        
                        # Check if there's sentence-ending punctuation BEFORE the chapter marker
                        # (which would indicate it's part of a sentence, not a heading)
                        text_before_match = line_stripped[:match.start()]
                        if any(indicator in text_before_match for indicator in ['。', '！', '？']):
                            # Has sentence-ending punctuation before chapter marker
                            logger.debug(f"Skipping sentence on page {page_num}: {line_stripped[:50]}")
                            continue
                        
                        chapter_positions.append({
                            'page': page_num,
                            'title': line_stripped,
                            'text_position': cumulative_chars,
                            'page_text_length': len(page_text)
                        })
                        logger.debug(f"Found chapter on page {page_num}: {line_stripped}")
                        break
            
            cumulative_chars += len(page_text) + 2
        
        if not chapter_positions:
            logger.warning("No chapter patterns found in text")
            return []
        
        # Filter out remaining TOC-like entries and paragraph mentions
        filtered_positions = []
        
        for idx, pos in enumerate(chapter_positions):
            # Calculate content length until next chapter
            if idx < len(chapter_positions) - 1:
                content_length = chapter_positions[idx + 1]['text_position'] - pos['text_position']
            else:
                content_length = len(extracted_text) - pos['text_position']
            
            # Skip if content is too short (likely TOC or paragraph mention)
            # Require at least 500 characters to allow shorter chapters
            if content_length < 500:
                logger.debug(f"Skipping short entry: {pos['title']} (only {content_length} chars)")
                continue
            
            filtered_positions.append(pos)
        
        if not filtered_positions:
            logger.warning("All chapter markers appear to be TOC entries or paragraph mentions")
            return []
        
        # Create Chapter objects
        chapters = []
        page_count = pdf_metadata.get('page_count', 1)
        
        for idx, pos in enumerate(filtered_positions):
            chapter_num = idx + 1
            title = pos['title']
            start_page = pos['page']
            
            # Determine end page
            if idx < len(filtered_positions) - 1:
                end_page = filtered_positions[idx + 1]['page'] - 1
            else:
                end_page = page_count
            
            # Extract chapter text
            start_char = pos['text_position']
            if idx < len(filtered_positions) - 1:
                end_char = filtered_positions[idx + 1]['text_position']
                chapter_text = extracted_text[start_char:end_char]
            else:
                chapter_text = extracted_text[start_char:]
            
            chapter = Chapter(
                number=chapter_num,
                title=title,
                start_page=start_page,
                end_page=end_page,
                text_content=chapter_text.strip()
            )
            chapters.append(chapter)
        
        logger.info(f"Detected {len(chapters)} real chapters (filtered {len(chapter_positions) - len(filtered_positions)} TOC/paragraph entries)")
        return chapters
    
    def get_strategy_name(self) -> str:
        """Return human-readable strategy name"""
        return "Pattern Detection"
