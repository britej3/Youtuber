import logging
from pathlib import Path
from typing import Optional
import whisper
import yt_dlp
from google.cloud import translate_v2 as translate

from .config import Config
from .security import SecurityValidator

logger = logging.getLogger(__name__)

class YouTubeProcessor:
    """
    Handles processing a YouTube video using the robust yt-dlp library.
    It downloads audio and then transcribes it.
    """
    def __init__(self, url: str):
        if not SecurityValidator.validate_youtube_url(url):
            raise ValueError(f"Invalid YouTube URL provided: {url}")
        self.url = url
        self.title = "untitled_video"
        self.audio_file: Optional[Path] = None
        self.translator: Optional[translate.Client] = None

        # Initialize the official Google Translate client if an API key exists
        if Config.GOOGLE_TRANSLATE_API_KEY:
            try:
                self.translator = translate.Client()
                logger.info("Google Cloud Translate client initialized successfully.")
            except Exception as e:
                logger.error(f"Failed to initialize Google Cloud Translate client: {e}")

    def extract_audio(self) -> Path:
        """
        Downloads and extracts audio from the YouTube video using yt-dlp.
        """
        logger.info(f"Extracting audio from: {self.url} using yt-dlp...")

        audio_dir = Config.BASE_DIR / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)

        # Use a temporary, unique name for the download to avoid conflicts
        output_template = str(audio_dir / '%(id)s.%(ext)s')

        ydl_opts = {
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'outtmpl': output_template,
            'quiet': True,
            'noprogress': True,
        }

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info_dict = ydl.extract_info(self.url, download=True)
                video_id = info_dict.get('id', '')
                self.title = SecurityValidator.sanitize_filename(info_dict.get('title', self.title))

                # yt-dlp automatically names the file based on the template after postprocessing
                original_file = audio_dir / f"{video_id}.mp3"
                final_filepath = audio_dir / f"{self.title}.mp3"

                if final_filepath.exists():
                    final_filepath.unlink() # Remove if it exists to avoid error on rename

                if original_file.exists():
                    original_file.rename(final_filepath)
                else:
                    # Sometimes the extension is different, let's find it
                    found_files = list(audio_dir.glob(f'{video_id}.*'))
                    if not found_files:
                        raise FileNotFoundError(f"yt-dlp did not produce an output file for video ID {video_id}")
                    found_files[0].rename(final_filepath)

                if not final_filepath.exists():
                    raise FileNotFoundError(f"Could not find or rename the downloaded audio file.")

                self.audio_file = final_filepath
                logger.info(f"Audio successfully extracted to: {self.audio_file}")
                return self.audio_file

        except Exception as e:
            logger.error(f"yt-dlp failed to process the video. Error: {e}", exc_info=True)
            raise

    def transcribe_audio(self) -> str:
        """Transcribes the audio file to text and handles translation."""
        # ... (rest of the class is the same as before)
        if not self.audio_file or not self.audio_file.exists():
            raise FileNotFoundError("Audio file not found for transcription.")

        logger.info(f"Loading Whisper model ('{Config.WHISPER_MODEL}')...")
        model = whisper.load_model(Config.WHISPER_MODEL)

        logger.info("Transcribing audio...")
        try:
            result = model.transcribe(str(self.audio_file), fp16=False)
            raw_text = result.get("text", "")

            if self.translator and raw_text:
                logger.info("Detecting language for translation.")
                detection = self.translator.detect_language([raw_text[:1000]])
                lang = detection[0]['language']

                if lang != 'en':
                    logger.info(f"Detected language: {lang}. Translating to English.")
                    translated_result = self.translator.translate(raw_text, target_language='en')
                    return translated_result['translatedText']
            elif not self.translator:
                logger.warning("No translation client configured. Proceeding with original text.")

            return raw_text

        finally:
            logger.info(f"Cleaning up audio file: {self.audio_file}")
            self.audio_file.unlink()
