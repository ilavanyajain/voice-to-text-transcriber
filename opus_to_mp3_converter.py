#!/usr/bin/env python3
"""
OPUS to MP3 Converter Tool
Converts .opus audio files to .mp3 format with high reliability and accuracy.
"""

import os
import sys
import subprocess
import argparse
from pathlib import Path
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class OpusToMp3Converter:
    def __init__(self):
        self.supported_formats = ['.opus']
        self.output_format = '.mp3'
        
    def check_ffmpeg(self):
        """Check if ffmpeg is available in the system."""
        try:
            subprocess.run(['ffmpeg', '-version'], 
                         capture_output=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def validate_input_file(self, input_path):
        """Validate the input file exists and has correct format."""
        if not os.path.exists(input_path):
            raise FileNotFoundError(f"Input file not found: {input_path}")
        
        file_ext = Path(input_path).suffix.lower()
        if file_ext not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {file_ext}. "
                           f"Supported formats: {', '.join(self.supported_formats)}")
        
        return True
    
    def get_output_path(self, input_path, output_dir=None):
        """Generate output file path."""
        input_path = Path(input_path)
        if output_dir:
            output_dir = Path(output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            return output_dir / f"{input_path.stem}{self.output_format}"
        else:
            return input_path.parent / f"{input_path.stem}{self.output_format}"
    
    def convert_opus_to_mp3(self, input_path, output_path=None, quality='high'):
        """
        Convert OPUS file to MP3 with high quality settings.
        
        Args:
            input_path (str): Path to input .opus file
            output_path (str): Path for output .mp3 file (optional)
            quality (str): Quality setting ('high', 'medium', 'low')
        
        Returns:
            str: Path to the converted MP3 file
        """
        try:
            # Validate input file
            self.validate_input_file(input_path)
            
            # Generate output path if not provided
            if output_path is None:
                output_path = self.get_output_path(input_path)
            
            # Quality settings for MP3 encoding
            quality_settings = {
                'high': ['-q:a', '0'],      # Highest quality (VBR)
                'medium': ['-q:a', '2'],    # Good quality (VBR)
                'low': ['-q:a', '4']        # Standard quality (VBR)
            }
            
            # FFmpeg command for high-quality conversion
            cmd = [
                'ffmpeg',
                '-i', input_path,                    # Input file
                '-acodec', 'libmp3lame',            # MP3 codec
                '-ar', '48000',                     # Sample rate
                '-ac', '2',                         # Stereo
                '-b:a', '320k',                     # Bitrate for high quality
                '-map_metadata', '0',               # Preserve metadata
                '-y'                                # Overwrite output file
            ]
            
            # Add quality setting
            cmd.extend(quality_settings.get(quality, quality_settings['high']))
            cmd.append(str(output_path))
            
            logger.info(f"Converting {input_path} to {output_path}")
            logger.info(f"Using quality setting: {quality}")
            
            # Execute conversion
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                check=True
            )
            
            if os.path.exists(output_path):
                file_size = os.path.getsize(output_path)
                logger.info(f"Conversion successful! Output file: {output_path}")
                logger.info(f"File size: {file_size / 1024 / 1024:.2f} MB")
                return str(output_path)
            else:
                raise RuntimeError("Output file was not created")
                
        except subprocess.CalledProcessError as e:
            logger.error(f"FFmpeg conversion failed: {e}")
            logger.error(f"FFmpeg stderr: {e.stderr}")
            raise
        except Exception as e:
            logger.error(f"Conversion failed: {e}")
            raise
    
    def batch_convert(self, input_dir, output_dir=None, quality='high'):
        """
        Convert all .opus files in a directory.
        
        Args:
            input_dir (str): Directory containing .opus files
            output_dir (str): Output directory for converted files
            quality (str): Quality setting for conversion
        """
        input_path = Path(input_dir)
        if not input_path.is_dir():
            raise ValueError(f"Input directory does not exist: {input_dir}")
        
        opus_files = list(input_path.glob('*.opus'))
        if not opus_files:
            logger.warning(f"No .opus files found in {input_dir}")
            return
        
        logger.info(f"Found {len(opus_files)} .opus files to convert")
        
        successful_conversions = 0
        failed_conversions = 0
        
        for opus_file in opus_files:
            try:
                self.convert_opus_to_mp3(str(opus_file), output_dir, quality)
                successful_conversions += 1
            except Exception as e:
                logger.error(f"Failed to convert {opus_file}: {e}")
                failed_conversions += 1
        
        logger.info(f"Batch conversion completed: {successful_conversions} successful, "
                   f"{failed_conversions} failed")

def main():
    parser = argparse.ArgumentParser(
        description="Convert OPUS audio files to MP3 format with high quality"
    )
    parser.add_argument(
        'input',
        help='Input .opus file or directory containing .opus files'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output file or directory (optional)'
    )
    parser.add_argument(
        '-q', '--quality',
        choices=['high', 'medium', 'low'],
        default='high',
        help='MP3 quality setting (default: high)'
    )
    parser.add_argument(
        '--batch',
        action='store_true',
        help='Process all .opus files in input directory'
    )
    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Check if ffmpeg is available
    converter = OpusToMp3Converter()
    if not converter.check_ffmpeg():
        logger.error("FFmpeg is not installed or not in PATH.")
        logger.error("Please install FFmpeg to use this tool.")
        logger.error("Installation guide: https://ffmpeg.org/download.html")
        sys.exit(1)
    
    try:
        if args.batch or os.path.isdir(args.input):
            # Batch conversion
            converter.batch_convert(args.input, args.output, args.quality)
        else:
            # Single file conversion
            output_path = converter.convert_opus_to_mp3(
                args.input, args.output, args.quality
            )
            print(f"\n✅ Conversion completed successfully!")
            print(f"Output file: {output_path}")
            
    except Exception as e:
        logger.error(f"Conversion failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
