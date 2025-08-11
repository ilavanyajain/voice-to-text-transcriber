# Multi-Language Voice to English Transcription
# Supports automatic language detection and translation to English

from openai import OpenAI
import os
import json
import subprocess
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Get OpenAI API key from environment variable
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise ValueError("OPENAI_API_KEY not found in environment variables. Please check your .env file.")

client = OpenAI(api_key=api_key)

def transcribe_audio_to_english(audio_file_path):
    """
    Transcribe audio in any language to English with high accuracy
    """
    print(f"🎵 Processing audio file: {audio_file_path}")
    print("🔄 Starting transcription...")
    
    try:
        with open("hindi-demo-voice.mp3", "rb") as audio_file:
            # Step 1: Transcribe with language detection
            print("📝 Step 1: Transcribing and detecting languages...")
            transcription = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",  # Get detailed info including language
                language=None,  # Let Whisper auto-detect
                temperature=0.0,  # Lower temperature for consistency
                prompt="This audio may contain multiple languages. Please transcribe accurately and identify all languages used."
            )
            
            print("✅ Transcription completed!")
            
            # Extract detected language
            detected_language = transcription.language
            print(f"🌍 Detected language: {detected_language}")
            
            # Get the transcribed text
            transcribed_text = transcription.text
            print(f"📄 Transcribed text: {transcribed_text}")
            
            # Step 2: If not English, translate to English
            if detected_language != "en":
                print("🔄 Step 2: Translating to English...")
                
                translation = client.chat.completions.create(
                    model="gpt-4o-mini",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are a professional translator. Translate the given text to English while preserving the original meaning, context, and tone. Maintain accuracy and natural English flow."
                        },
                        {
                            "role": "user",
                            "content": f"Translate this {detected_language} text to English:\n\n{transcribed_text}"
                        }
                    ],
                    temperature=0.1
                )
                
                english_text = translation.choices[0].message.content
                print("✅ Translation completed!")
                
                return {
                    "original_language": detected_language,
                    "original_text": transcribed_text,
                    "english_translation": english_text,
                    "word_timestamps": transcription.words if hasattr(transcription, 'words') else None
                }
            else:
                print("✅ Audio is already in English!")
                return {
                    "original_language": "en",
                    "original_text": transcribed_text,
                    "english_translation": transcribed_text,
                    "word_timestamps": transcription.words if hasattr(transcription, 'words') else None
                }
                
    except Exception as e:
        print(f"❌ Error: {str(e)}")
        return None

def analyze_multilingual_audio(audio_file_path):
    """
    Advanced analysis for audio with multiple languages
    """
    print(f"🎵 Analyzing multilingual audio: {audio_file_path}")
    print("🔄 Starting advanced language analysis...")
    
    try:
        with open(audio_file_path, "rb") as audio_file:
            # Use Whisper with detailed output
            transcription = client.audio.transcriptions.create(
                model="whisper-1",
                file=audio_file,
                response_format="verbose_json",
                language=None,
                temperature=0.0,
                prompt="This audio contains multiple languages. Identify each language segment and transcribe accurately. Mark language changes clearly."
            )
            
            print("✅ Advanced transcription completed!")
            
            # Analyze the transcription for language patterns
            if hasattr(transcription, 'segments'):
                print("🔍 Analyzing language segments...")
                
                # Group segments by language
                language_segments = {}
                current_language = transcription.language
                
                for segment in transcription.segments:
                    # Access attributes directly from TranscriptionSegment object
                    lang = getattr(segment, 'language', current_language)
                    if lang not in language_segments:
                        language_segments[lang] = []
                    language_segments[lang].append({
                        'start': getattr(segment, 'start', 0),
                        'end': getattr(segment, 'end', 0),
                        'text': getattr(segment, 'text', '')
                    })
                
                print(f"🌍 Detected languages: {list(language_segments.keys())}")
                
                # Translate each language segment to English
                english_translations = {}
                for lang, segments in language_segments.items():
                    if lang != "en":
                        print(f"🔄 Translating {lang} segments to English...")
                        
                        # Combine all text for this language
                        combined_text = " ".join([seg['text'] for seg in segments])
                        
                        translation = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[
                                {
                                    "role": "system",
                                    "content": "You are a professional translator. Translate the given text to English while preserving the original meaning and context."
                                },
                                {
                                    "role": "user",
                                    "content": f"Translate this {lang} text to English:\n\n{combined_text}"
                                }
                            ],
                            temperature=0.1
                        )
                        
                        english_translations[lang] = translation.choices[0].message.content
                        print(f"✅ {lang} → English translation completed")
                    else:
                        english_translations[lang] = " ".join([seg['text'] for seg in segments])
                
                return {
                    "detected_languages": list(language_segments.keys()),
                    "language_segments": language_segments,
                    "english_translations": english_translations,
                    "full_transcript": transcription.text
                }
            else:
                # Fallback to simple transcription
                return transcribe_audio_to_english(audio_file_path)
                
    except Exception as e:
        print(f"❌ Error in multilingual analysis: {str(e)}")
        return None

def convert_opus_to_mp3(opus_file_path):
    """Convert .opus file to .mp3 using the converter script"""
    try:
        print(f"🔄 Converting {opus_file_path} to MP3 format...")
        
        # Run the opus_to_mp3_converter.py script
        result = subprocess.run([
            'python3', 'opus_to_mp3_converter.py', 
            opus_file_path, 
            '-q', 'high'
        ], capture_output=True, text=True, check=True)
        
        # Generate the expected MP3 filename
        mp3_path = str(Path(opus_file_path).with_suffix('.mp3'))
        
        if os.path.exists(mp3_path):
            print(f"✅ Conversion successful: {mp3_path}")
            return mp3_path
        else:
            print(f"❌ MP3 file not found after conversion")
            return None
            
    except subprocess.CalledProcessError as e:
        print(f"❌ Conversion failed: {e.stderr}")
        return None
    except Exception as e:
        print(f"❌ Conversion error: {str(e)}")
        return None

def save_results(results, output_file="transcription_results.json"):
    """Save results to a JSON file"""
    try:
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)
        print(f"💾 Results saved to: {output_file}")
    except Exception as e:
        print(f"❌ Error saving results: {str(e)}")

def main():
    """Main function to run the transcription"""
    print("🎤 Multi-Language Voice to English Transcription")
    print("=" * 50)
    
    # Audio file path - can be .mp3 or .opus
    audio_file = "japanese-text.opus"  # Change this to your .opus file
    
    if not os.path.exists(audio_file):
        print(f"❌ Audio file not found: {audio_file}")
        return
    
    # Check if it's an .opus file and convert if needed
    if audio_file.lower().endswith('.opus'):
        print(f"🎵 Detected .opus file: {audio_file}")
        mp3_file = convert_opus_to_mp3(audio_file)
        if mp3_file:
            audio_file = mp3_file
        else:
            print("❌ Failed to convert .opus file to MP3")
            return
    else:
        print(f"🎵 Processing: {audio_file}")
    
    print()
    
    # Try multilingual analysis first
    print("🔄 Attempting multilingual analysis...")
    results = analyze_multilingual_audio(audio_file)
    
    if results:
        print("\n" + "=" * 50)
        print("📊 TRANSCRIPTION RESULTS")
        print("=" * 50)
        
        if "detected_languages" in results:
            # Multilingual results
            print(f"🌍 Languages detected: {', '.join(results['detected_languages'])}")
            print("\n📝 English Translations:")
            for lang, translation in results['english_translations'].items():
                print(f"\n[{lang.upper()}] → English:")
                print(translation)
        else:
            # Single language results
            print(f"🌍 Language: {results['original_language']}")
            print(f"\n📝 Original text: {results['original_text']}")
            print(f"\n🇺🇸 English translation: {results['english_translation']}")
        
        # Save results
        save_results(results)
        
    else:
        print("❌ Transcription failed")

if __name__ == "__main__":
    main()