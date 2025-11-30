"""Custom exceptions for audiobook generation"""


class AudiobookError(Exception):
    """Base exception for audiobook generation"""
    pass


class PDFExtractionError(AudiobookError):
    """Fatal: PDF cannot be processed"""
    pass


class ChapterConversionError(AudiobookError):
    """Recoverable: Single chapter failed"""
    
    def __init__(self, chapter_num: int, reason: str):
        self.chapter_num = chapter_num
        self.reason = reason
        super().__init__(f"Chapter {chapter_num} conversion failed: {reason}")


class TTSEngineError(AudiobookError):
    """Fatal: TTS engine cannot initialize"""
    pass


class ConfigurationError(AudiobookError):
    """Configuration validation failed"""
    pass


class FileSystemError(AudiobookError):
    """File system operation failed"""
    pass
