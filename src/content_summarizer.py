import logging
from datetime import datetime
from sumy.parsers.plaintext import PlaintextParser
from sumy.nlp.tokenizers import Tokenizer
from sumy.summarizers.lsa import LsaSummarizer

from .config import Config

logger = logging.getLogger(__name__)

class ContentSummarizer:
    """
    Summarizes a given block of text using Latent Semantic Analysis (LSA).
    """
    def __init__(self, text: str, title: str):
        if not isinstance(text, str) or not isinstance(title, str):
            raise TypeError("Text and title must be strings.")
        self.text = text
        self.title = title

    def summarize(self) -> str:
        """
        Performs the summarization and saves the result to a file.
        Returns the summary text.
        """
        if not self.text or len(self.text.strip()) < 200:  # Increased threshold
            logger.warning("Content is too short to provide a meaningful summary.")
            return "Content too short to summarize."

        try:
            parser = PlaintextParser.from_string(self.text, Tokenizer("english"))
            summarizer = LsaSummarizer()

            # Dynamically determine the number of sentences in the summary
            sentence_count = min(Config.SUMMARY_SENTENCES, max(3, len(self.text.split('.')) // 10))

            summary_sentences = summarizer(parser.document, sentence_count)
            summary = " ".join(str(sentence) for sentence in summary_sentences)

            self.save_summary(summary)
            logger.info(f"Successfully summarized content for '{self.title}'.")
            return summary

        except Exception as e:
            logger.error(f"Failed to summarize content: {e}")
            # Fallback to returning the first few sentences if summarization fails
            return ". ".join(self.text.split('.')[:Config.SUMMARY_SENTENCES])

    def save_summary(self, summary_text: str):
        """
        Saves the generated summary to a markdown file.
        """
        try:
            Config.SUMMARIES_DIR.mkdir(parents=True, exist_ok=True)
            filename = Config.SUMMARIES_DIR / f"{self.title}_{datetime.now().strftime('%Y%m%d')}.md"

            with open(filename, "w", encoding='utf-8') as f:
                f.write(f"# Summary for: {self.title}\n\n")
                f.write(f"Generated at: {datetime.now().isoformat()}\n\n---\n\n")
                f.write(summary_text)

            logger.info(f"Summary saved to {filename}")

        except IOError as e:
            logger.error(f"Could not save summary file: {e}")
