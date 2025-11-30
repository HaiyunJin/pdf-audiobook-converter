# PDF to Audiobook Converter

A Python-based tool that converts PDF documents into high-quality audiobooks with intelligent chapter detection and natural Chinese text-to-speech.

## Features

- 📚 **Intelligent Chapter Detection**: Automatically detects chapters using multiple strategies (bookmarks, text patterns, or page splits)
- 🎙️ **High-Quality TTS**: Uses Microsoft Edge TTS for natural-sounding Chinese speech
- 🎧 **M4B Support**: Creates audiobook files with embedded chapter navigation
- 🔧 **Extensible Architecture**: Pluggable TTS engines and chapter detection strategies
- 🇨🇳 **Chinese Language Optimized**: Excellent support for Chinese PDFs with proper text processing
- ⚙️ **Configurable**: Customize voice, speed, and output format

## Installation

### Prerequisites

- Python 3.10 or higher
- ffmpeg (for M4B creation)

### Install ffmpeg

**macOS:**
```bash
brew install ffmpeg
```

**Ubuntu/Debian:**
```bash
sudo apt-get install ffmpeg
```

**Windows:**
Download from [ffmpeg.org](https://ffmpeg.org/download.html)

### Install Python Dependencies

```bash
pip install -r requirements.txt
```

## Quick Start

### Command Line Interface

```bash
python -m src.cli input.pdf output_directory
```

### Python API

```python
from pathlib import Path
from src.models import ConversionConfig
from src.audiobook_generator import AudiobookGenerator

# Configure conversion
config = ConversionConfig(
    pdf_path=Path("input.pdf"),
    output_dir=Path("output"),
    tts_engine="edge",
    voice="zh-CN-YunjianNeural",  # Male voice
    speech_rate=1.0,  # Normal speed
    chapter_strategy="pattern",  # Auto-detect chapters
    create_m4b=True,
    keep_mp3_files=True
)

# Generate audiobook
generator = AudiobookGenerator(config)
generator.convert()
```

## Configuration Options

### TTS Settings

- **voice**: Voice ID (e.g., `zh-CN-YunjianNeural`, `zh-CN-XiaoxiaoNeural`)
- **speech_rate**: Speed multiplier (0.5-2.0, default: 1.0)
- **speech_pitch**: Pitch adjustment in Hz
- **speech_volume**: Volume level (0.0-2.0)

### Chapter Detection

- **pattern**: Detect chapters by text patterns (第X章, Chapter X)
- **bookmark**: Use PDF bookmarks/table of contents
- **page**: Split by page count

### Output Options

- **create_m4b**: Create M4B audiobook file (default: True)
- **keep_mp3_files**: Keep individual chapter MP3s (default: True)
- **overwrite_existing**: Overwrite existing files (default: False)

## Available Voices

### Male Voices
- `zh-CN-YunxiNeural` - Yunxi (云希)
- `zh-CN-YunjianNeural` - Yunjian (云健) ⭐ Recommended
- `zh-CN-YunyangNeural` - Yunyang (云扬)

### Female Voices
- `zh-CN-XiaoxiaoNeural` - Xiaoxiao (晓晓)
- `zh-CN-XiaoyiNeural` - Xiaoyi (晓伊)
- `zh-CN-XiaohanNeural` - Xiaohan (晓涵)
- And 9 more...

## Architecture

The system uses a modular architecture with pluggable components:

```
┌─────────────────────────────────────────┐
│      Audiobook Generator (Orchestrator)  │
└───────┬─────────────────────────┬────────┘
        │                         │
        ▼                         ▼
┌───────────────┐         ┌──────────────┐
│ PDF Processor │         │Audio Packager│
└───────┬───────┘         └──────────────┘
        │
        ▼
┌─────────────────────────────────────────┐
│    Chapter Detection Strategy            │
│  ┌──────────┐ ┌──────────┐ ┌─────────┐ │
│  │Bookmark  │ │ Pattern  │ │  Page   │ │
│  └──────────┘ └──────────┘ └─────────┘ │
└─────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────┐
│         TTS Engine Strategy              │
│  ┌──────────┐ ┌──────────┐             │
│  │Edge TTS  │ │ pyttsx3  │             │
│  └──────────┘ └──────────┘             │
└─────────────────────────────────────────┘
```

## Text Processing Features

- **Chapter Title Reading**: Announces chapter titles at the beginning
- **Smart Line Break Handling**: Removes unnecessary pauses at line breaks
- **Paragraph Detection**: Natural pauses between paragraphs
- **Attribution Handling**: Proper breaks after author attributions
- **Page Break Normalization**: Seamless flow across page boundaries

## Project Structure

```
pdf-audiobook-converter/
├── src/
│   ├── audiobook_generator.py    # Main orchestrator
│   ├── pdf_processor.py          # PDF text extraction
│   ├── text_filter.py            # Header/footer filtering
│   ├── text_preprocessor.py      # Text normalization for TTS
│   ├── audio_packager.py         # MP3/M4B generation
│   ├── models.py                 # Data models
│   ├── interfaces.py             # Abstract interfaces
│   ├── exceptions.py             # Custom exceptions
│   ├── utils.py                  # Utilities
│   ├── cli.py                    # Command-line interface
│   ├── tts/
│   │   ├── edge_tts_engine.py   # Edge TTS implementation
│   │   └── pyttsx3_engine.py    # pyttsx3 implementation
│   └── chapter_detection/
│       ├── bookmark_detector.py  # Bookmark-based detection
│       ├── pattern_detector.py   # Pattern-based detection
│       └── page_split_detector.py # Page-split detection
├── requirements.txt
├── setup.py
└── README.md
```

## Development

### Adding Custom TTS Engines

Implement the `ITTSEngine` interface:

```python
from src.interfaces import ITTSEngine, TTSConfig

class CustomTTSEngine(ITTSEngine):
    def initialize(self, config: TTSConfig) -> None:
        # Initialize your TTS engine
        pass
    
    def text_to_speech(self, text: str, output_path: Path) -> bool:
        # Convert text to speech
        pass
    
    # Implement other required methods...
```

### Adding Custom Chapter Detectors

Implement the `IChapterDetector` interface:

```python
from src.interfaces import IChapterDetector, Chapter

class CustomChapterDetector(IChapterDetector):
    def detect_chapters(self, pdf_path: Path, extracted_text: str,
                       pdf_metadata: Dict[str, Any]) -> List[Chapter]:
        # Detect chapters in your custom way
        pass
    
    def get_strategy_name(self) -> str:
        return "Custom Detection"
```

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

- Built with [pdfplumber](https://github.com/jsvine/pdfplumber) for PDF processing
- Uses [edge-tts](https://github.com/rany2/edge-tts) for high-quality Chinese TTS
- Audio processing with [pydub](https://github.com/jiaaro/pydub) and ffmpeg
