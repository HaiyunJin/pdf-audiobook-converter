"""Text preprocessing for TTS conversion"""

import re
import logging

logger = logging.getLogger(__name__)


class TextPreprocessor:
    """Preprocesses text for optimal TTS conversion"""
    
    @staticmethod
    def prepare_chapter_text(chapter_title: str, chapter_content: str, include_title: bool = True) -> str:
        """
        Prepare chapter text for TTS conversion
        
        Args:
            chapter_title: Title of the chapter
            chapter_content: Content of the chapter
            include_title: Whether to include the chapter title at the beginning
            
        Returns:
            Preprocessed text ready for TTS
        """
        # Remove duplicate chapter title from content if it appears at the start
        content = chapter_content.strip()
        
        # Extract just the title text without chapter number (e.g., "由衷的给予" from "第一章 由衷的给予")
        title_parts = chapter_title.split(None, 1)  # Split on first whitespace
        if len(title_parts) > 1:
            title_text = title_parts[1]  # Get the part after "第X章"
            # Remove title if it appears at the very beginning of content
            if content.startswith(title_text):
                content = content[len(title_text):].lstrip()
        
        parts = []
        
        # Add chapter title if requested
        if include_title:
            # Add the title with a pause after it
            parts.append(f"{chapter_title}。")  # Add period for natural pause
        
        # Preprocess the content
        processed_content = TextPreprocessor.normalize_line_breaks(content)
        parts.append(processed_content)
        
        return "\n\n".join(parts)
    
    @staticmethod
    def normalize_line_breaks(text: str) -> str:
        """
        Normalize line breaks to avoid unnecessary pauses in TTS
        
        Rules:
        - Keep paragraph breaks (double line breaks) with additional pause
        - Remove single line breaks within paragraphs (join lines)
        - Preserve breaks after punctuation marks
        
        Args:
            text: Raw text with line breaks
            
        Returns:
            Text with normalized line breaks
        """
        if not text:
            return text
        
        # Split into paragraphs (separated by blank lines)
        paragraphs = re.split(r'\n\s*\n', text)
        
        processed_paragraphs = []
        
        for paragraph in paragraphs:
            if not paragraph.strip():
                continue
            
            # Process each paragraph
            processed = TextPreprocessor._process_paragraph(paragraph)
            if processed:
                processed_paragraphs.append(processed)
        
        # Join paragraphs with a pause marker for TTS
        # Using a comma followed by space creates a natural pause between paragraphs
        return "，\n\n".join(processed_paragraphs)
    
    @staticmethod
    def _process_paragraph(paragraph: str) -> str:
        """
        Process a single paragraph to remove unnecessary line breaks
        
        Args:
            paragraph: Single paragraph text
            
        Returns:
            Processed paragraph
        """
        # Split into lines
        lines = paragraph.split('\n')
        
        # Join lines intelligently
        result = []
        current_sentence = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            # Check if this line is a special element that should stand alone
            # Attribution lines (starting with —— or ending with specific patterns)
            is_attribution = line.startswith('——') or line.startswith('—')
            
            # Check if previous line ended with sentence-ending punctuation or special markers
            if current_sentence:
                last_line = current_sentence[-1]
                last_char = last_line[-1] if last_line else ''
                
                # Chinese and English sentence-ending punctuation
                sentence_endings = {'。', '！', '？', '；', '.', '!', '?', ';', ':', '：'}
                
                # Check if last line was an attribution or title
                last_was_attribution = last_line.startswith('——') or last_line.startswith('—')
                
                if last_char in sentence_endings or last_was_attribution or is_attribution:
                    # Previous line ended with punctuation or was special, start new sentence
                    result.append(''.join(current_sentence))
                    current_sentence = [line]
                else:
                    # Continue current sentence (no line break pause)
                    current_sentence.append(line)
            else:
                current_sentence.append(line)
        
        # Add remaining sentence
        if current_sentence:
            result.append(''.join(current_sentence))
        
        # Join sentences with space (TTS will handle pauses based on punctuation)
        return ' '.join(result)
    
    @staticmethod
    def clean_for_tts(text: str) -> str:
        """
        Additional cleaning for TTS
        
        Args:
            text: Text to clean
            
        Returns:
            Cleaned text
        """
        if not text:
            return text
        
        # Remove excessive whitespace
        text = re.sub(r' +', ' ', text)
        
        # Remove tabs
        text = text.replace('\t', ' ')
        
        # Normalize quotes
        text = text.replace('"', '"').replace('"', '"')
        text = text.replace(''', "'").replace(''', "'")
        
        # Remove zero-width spaces and other invisible characters
        text = re.sub(r'[\u200b-\u200f\ufeff]', '', text)
        
        return text.strip()
