"""Text filtering to remove headers, footers, and page numbers"""

import re
from typing import List, Optional, Tuple
from collections import Counter
import logging

from src.models import ConversionConfig

logger = logging.getLogger(__name__)


class TextFilter:
    """Filters unwanted text from PDF extraction"""
    
    def __init__(self, config: ConversionConfig):
        self.config = config
        self.header_patterns = config.header_patterns or self._default_header_patterns()
        self.footer_patterns = config.footer_patterns or self._default_footer_patterns()
        
    def _default_header_patterns(self) -> List[str]:
        """Common header patterns"""
        return [
            r'^第\s*\d+\s*页',  # Page X in Chinese
            r'^Page\s+\d+',
            r'^\d+\s*$',  # Standalone page numbers
            # Note: We don't filter chapter titles (第X章) as they are content, not headers
        ]
    
    def _default_footer_patterns(self) -> List[str]:
        """Common footer patterns"""
        return [
            r'\d+\s*$',  # Page numbers at end
            r'第\s*\d+\s*页\s*$',
            r'Page\s+\d+\s*$',
        ]
    
    def _matches_patterns(self, line: str, patterns: List[str]) -> bool:
        """Check if line matches any of the given patterns"""
        line = line.strip()
        for pattern in patterns:
            if re.search(pattern, line, re.IGNORECASE):
                return True
        return False
    
    def filter_page_text(self, text: str, page_num: int) -> str:
        """
        Remove headers, footers, and page numbers from a page
        
        Args:
            text: Text content of the page
            page_num: Page number (1-indexed)
            
        Returns:
            Filtered text
        """
        if not text:
            return text
        
        lines = text.split('\n')
        filtered_lines = []
        
        for i, line in enumerate(lines):
            # Skip empty lines at start/end
            if not line.strip():
                filtered_lines.append(line)
                continue
            
            # Skip if matches header pattern (first few lines)
            # Only check first line to avoid removing chapter content
            if self.config.remove_headers and i == 0:
                if self._matches_patterns(line, self.header_patterns):
                    logger.debug(f"Filtered header on page {page_num}: {line[:50]}")
                    continue
            
            # Skip if matches footer pattern (last few lines)
            if self.config.remove_footers and i >= len(lines) - 3:
                if self._matches_patterns(line, self.footer_patterns):
                    logger.debug(f"Filtered footer on page {page_num}: {line[:50]}")
                    continue
            
            # Skip if line is just the page number
            if self.config.remove_page_numbers:
                stripped = line.strip()
                if stripped == str(page_num) or stripped == f"- {page_num} -":
                    logger.debug(f"Filtered page number on page {page_num}: {line}")
                    continue
            
            filtered_lines.append(line)
        
        return '\n'.join(filtered_lines)
    
    def filter_pages(self, pages: List[str]) -> List[str]:
        """
        Filter text from multiple pages
        
        Args:
            pages: List of page texts
            
        Returns:
            List of filtered page texts
        """
        # Note: Repetitive element detection disabled to avoid removing chapter content
        # The default patterns are sufficient for most cases
        
        # Filter each page
        filtered_pages = []
        for page_num, page_text in enumerate(pages, start=1):
            filtered_text = self.filter_page_text(page_text, page_num)
            filtered_pages.append(filtered_text)
        
        return filtered_pages
    
    def detect_repetitive_elements(
        self, 
        pages: List[str], 
        threshold: float = 0.7
    ) -> Tuple[List[str], List[str]]:
        """
        Analyze multiple pages to detect repetitive headers/footers
        
        Args:
            pages: List of page texts
            threshold: Minimum fraction of pages that must contain the element
            
        Returns:
            Tuple of (header_patterns, footer_patterns)
        """
        if len(pages) < 3:
            return [], []
        
        # Collect first and last lines from each page
        first_lines = []
        last_lines = []
        
        for page_text in pages:
            if not page_text:
                continue
            lines = [l.strip() for l in page_text.split('\n') if l.strip()]
            if lines:
                first_lines.append(lines[0])
                last_lines.append(lines[-1])
        
        # Find repetitive first lines (headers)
        header_patterns = []
        if first_lines:
            line_counts = Counter(first_lines)
            min_occurrences = int(len(first_lines) * threshold)
            
            for line, count in line_counts.items():
                if count >= min_occurrences and len(line) < 100:
                    # Escape special regex characters
                    escaped = re.escape(line)
                    header_patterns.append(f"^{escaped}")
        
        # Find repetitive last lines (footers)
        footer_patterns = []
        if last_lines:
            line_counts = Counter(last_lines)
            min_occurrences = int(len(last_lines) * threshold)
            
            for line, count in line_counts.items():
                if count >= min_occurrences and len(line) < 100:
                    # Escape special regex characters
                    escaped = re.escape(line)
                    footer_patterns.append(f"{escaped}$")
        
        return header_patterns, footer_patterns
    
    def clean_text(self, text: str) -> str:
        """
        Clean text by removing excessive whitespace
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        # Remove multiple consecutive blank lines
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)
        
        # Remove trailing whitespace from lines
        lines = [line.rstrip() for line in text.split('\n')]
        text = '\n'.join(lines)
        
        # Remove leading/trailing whitespace
        text = text.strip()
        
        return text
