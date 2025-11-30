"""PDF text extraction and processing"""

import pdfplumber
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging

from src.exceptions import PDFExtractionError

logger = logging.getLogger(__name__)


class PDFProcessor:
    """Handles PDF text extraction and metadata retrieval"""
    
    def __init__(self):
        self.pdf_path: Optional[Path] = None
        self.pdf = None
        
    def extract_text(self, pdf_path: Path) -> str:
        """
        Extract all readable text from PDF
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Extracted text content
            
        Raises:
            PDFExtractionError: If PDF cannot be read or processed
        """
        self.pdf_path = pdf_path
        
        # Validate file exists
        if not pdf_path.exists():
            raise PDFExtractionError(f"PDF file not found: {pdf_path}")
        
        if not pdf_path.is_file():
            raise PDFExtractionError(f"Path is not a file: {pdf_path}")
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                self.pdf = pdf
                text_parts = []
                
                for page_num, page in enumerate(pdf.pages, start=1):
                    try:
                        # Extract text from page
                        page_text = page.extract_text()
                        
                        if page_text:
                            text_parts.append(page_text)
                        else:
                            logger.warning(f"No text extracted from page {page_num}")
                            
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num}: {e}")
                        # Continue with other pages
                        continue
                
                if not text_parts:
                    raise PDFExtractionError(f"No text could be extracted from PDF: {pdf_path}")
                
                # Join all pages with single newline to avoid artificial paragraph breaks
                # Text should flow continuously across pages
                full_text = "\n".join(text_parts)
                
                logger.info(f"Successfully extracted {len(full_text)} characters from {len(text_parts)} pages")
                return full_text
                
        except pdfplumber.pdfminer.pdfparser.PDFSyntaxError as e:
            raise PDFExtractionError(f"Invalid PDF format: {e}")
        except Exception as e:
            if isinstance(e, PDFExtractionError):
                raise
            raise PDFExtractionError(f"Failed to extract text from PDF: {e}")
    
    def extract_metadata(self, pdf_path: Path) -> Dict[str, Any]:
        """
        Extract metadata from PDF
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Dictionary containing PDF metadata
            
        Raises:
            PDFExtractionError: If PDF cannot be read
        """
        if not pdf_path.exists():
            raise PDFExtractionError(f"PDF file not found: {pdf_path}")
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                metadata = {
                    'page_count': len(pdf.pages),
                    'pdf_metadata': pdf.metadata or {},
                }
                
                # Try to extract outline/bookmarks
                try:
                    # pdfplumber doesn't directly expose outlines, we'll handle this
                    # in the chapter detection strategies
                    metadata['has_outline'] = False
                except Exception:
                    metadata['has_outline'] = False
                
                logger.info(f"Extracted metadata: {metadata['page_count']} pages")
                return metadata
                
        except Exception as e:
            raise PDFExtractionError(f"Failed to extract metadata from PDF: {e}")
    
    def extract_text_by_page(self, pdf_path: Path) -> List[str]:
        """
        Extract text from PDF, returning a list of text per page
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            List of text strings, one per page
            
        Raises:
            PDFExtractionError: If PDF cannot be read
        """
        if not pdf_path.exists():
            raise PDFExtractionError(f"PDF file not found: {pdf_path}")
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                pages_text = []
                
                for page_num, page in enumerate(pdf.pages, start=1):
                    try:
                        page_text = page.extract_text() or ""
                        pages_text.append(page_text)
                    except Exception as e:
                        logger.warning(f"Error extracting text from page {page_num}: {e}")
                        pages_text.append("")  # Add empty string for failed pages
                
                logger.info(f"Extracted text from {len(pages_text)} pages")
                return pages_text
                
        except Exception as e:
            raise PDFExtractionError(f"Failed to extract text by page from PDF: {e}")
    
    def get_page_count(self, pdf_path: Path) -> int:
        """
        Get the number of pages in the PDF
        
        Args:
            pdf_path: Path to the PDF file
            
        Returns:
            Number of pages
            
        Raises:
            PDFExtractionError: If PDF cannot be read
        """
        if not pdf_path.exists():
            raise PDFExtractionError(f"PDF file not found: {pdf_path}")
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                return len(pdf.pages)
        except Exception as e:
            raise PDFExtractionError(f"Failed to get page count from PDF: {e}")
