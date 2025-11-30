"""Command-line interface for PDF to Audiobook Converter"""

import argparse
import logging
import sys
from pathlib import Path

from src.models import ConversionConfig
from src.audiobook_generator import AudiobookGenerator


def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """Main CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Convert PDF documents to audiobooks with chapter navigation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic conversion with default settings
  %(prog)s book.pdf -o output/

  # Use male voice with custom settings
  %(prog)s book.pdf -o output/ --voice zh-CN-YunxiNeural --rate 1.2

  # Pattern-based chapter detection
  %(prog)s book.pdf -o output/ --chapter-strategy pattern

  # Generate only MP3 files (no M4B)
  %(prog)s book.pdf -o output/ --no-m4b

  # Use offline TTS engine
  %(prog)s book.pdf -o output/ --tts-engine pyttsx3

Popular Chinese Voices:
  Female: zh-CN-XiaoxiaoNeural, zh-CN-XiaoyiNeural, zh-CN-XiaohanNeural
  Male: zh-CN-YunxiNeural, zh-CN-YunjianNeural, zh-CN-YunyangNeural
        """
    )
    
    # Required arguments
    parser.add_argument(
        'pdf_path',
        type=Path,
        help='Path to PDF file to convert'
    )
    
    parser.add_argument(
        '-o', '--output-dir',
        type=Path,
        required=True,
        help='Output directory for audio files'
    )
    
    # TTS settings
    tts_group = parser.add_argument_group('TTS Settings')
    tts_group.add_argument(
        '--tts-engine',
        choices=['edge', 'pyttsx3'],
        default='edge',
        help='TTS engine to use (default: edge)'
    )
    tts_group.add_argument(
        '--voice',
        default='zh-CN-XiaoxiaoNeural',
        help='Voice to use for TTS (default: zh-CN-XiaoxiaoNeural)'
    )
    tts_group.add_argument(
        '--rate',
        type=float,
        default=1.0,
        help='Speech rate multiplier (default: 1.0)'
    )
    tts_group.add_argument(
        '--pitch',
        type=float,
        default=0.0,
        help='Pitch adjustment in Hz (default: 0.0)'
    )
    tts_group.add_argument(
        '--volume',
        type=float,
        default=1.0,
        help='Volume level 0.0-1.0 (default: 1.0)'
    )
    
    # Text filtering
    filter_group = parser.add_argument_group('Text Filtering')
    filter_group.add_argument(
        '--no-filter-headers',
        action='store_true',
        help='Do not remove headers'
    )
    filter_group.add_argument(
        '--no-filter-footers',
        action='store_true',
        help='Do not remove footers'
    )
    filter_group.add_argument(
        '--no-filter-page-numbers',
        action='store_true',
        help='Do not remove page numbers'
    )
    
    # Chapter detection
    chapter_group = parser.add_argument_group('Chapter Detection')
    chapter_group.add_argument(
        '--chapter-strategy',
        choices=['bookmark', 'pattern', 'page'],
        default='pattern',
        help='Chapter detection strategy (default: pattern)'
    )
    chapter_group.add_argument(
        '--pages-per-chapter',
        type=int,
        default=10,
        help='Pages per chapter for page split strategy (default: 10)'
    )
    
    # Output options
    output_group = parser.add_argument_group('Output Options')
    output_group.add_argument(
        '--no-m4b',
        action='store_true',
        help='Do not create M4B audiobook file'
    )
    output_group.add_argument(
        '--no-keep-mp3',
        action='store_true',
        help='Remove MP3 files after M4B creation'
    )
    output_group.add_argument(
        '--overwrite',
        action='store_true',
        help='Overwrite existing audio files'
    )
    output_group.add_argument(
        '--audio-bitrate',
        default='64k',
        help='Audio bitrate for M4B (default: 64k)'
    )
    
    # Other options
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    parser.add_argument(
        '--version',
        action='version',
        version='%(prog)s 0.1.0'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    
    # Create configuration
    config = ConversionConfig(
        pdf_path=args.pdf_path,
        output_dir=args.output_dir,
        tts_engine=args.tts_engine,
        voice=args.voice,
        speech_rate=args.rate,
        speech_pitch=args.pitch,
        speech_volume=args.volume,
        remove_headers=not args.no_filter_headers,
        remove_footers=not args.no_filter_footers,
        remove_page_numbers=not args.no_filter_page_numbers,
        chapter_strategy=args.chapter_strategy,
        pages_per_chapter=args.pages_per_chapter,
        create_m4b=not args.no_m4b,
        keep_mp3_files=not args.no_keep_mp3,
        overwrite_existing=args.overwrite,
        audio_bitrate=args.audio_bitrate
    )
    
    # Create generator and run conversion
    generator = AudiobookGenerator(config)
    
    try:
        success = generator.convert()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nConversion interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
