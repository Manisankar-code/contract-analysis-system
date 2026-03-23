"""
Text preprocessing and cleaning module.
Prepares contract text for NLP processing.
"""

import re
import logging
from typing import List, Optional
from dataclasses import dataclass

from ..config import PreprocessConfig

logger = logging.getLogger(__name__)


@dataclass
class CleaningStats:
    """Statistics about text cleaning."""
    original_length: int
    cleaned_length: int
    removed_special_chars: int
    removed_extra_whitespace: int
    removed_stop_words: int

    def to_dict(self):
        """Convert to dictionary."""
        return {
            "original_length": self.original_length,
            "cleaned_length": self.cleaned_length,
            "removed_special_chars": self.removed_special_chars,
            "removed_extra_whitespace": self.removed_extra_whitespace,
            "removed_stop_words": self.removed_stop_words,
            "reduction_percent": round(
                (1 - self.cleaned_length / self.original_length) * 100, 2
            ) if self.original_length > 0 else 0
        }


class TextCleaner:
    """Cleans and normalizes contract text."""

    # Common legal stop words (keep many for legal documents)
    LEGAL_STOP_WORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'is', 'are', 'be', 'been', 'being', 'have', 'has',
        'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may',
        'might', 'must', 'shall', 'can', 'as', 'from', 'up', 'about', 'out',
        'if', 'which', 'who', 'what', 'where', 'when', 'why', 'how'
    }

    # Patterns for text normalization
    PATTERNS = {
        'multiple_spaces': re.compile(r' +'),
        'multiple_newlines': re.compile(r'\n{3,}'),
        'email': re.compile(r'[\w\.-]+@[\w\.-]+\.\w+'),
        'url': re.compile(r'https?://[^\s]+'),
        'special_chars': re.compile(r"[^a-zA-Z0-9\s\.,\-\%\$\(\)&']"),
        'extra_punctuation': re.compile(r'[\.,-]{3,}'),
    }

    def __init__(self, config: PreprocessConfig = None):
        """
        Initialize text cleaner.

        Args:
            config: PreprocessConfig instance
        """
        self.config = config or PreprocessConfig()
        self.stats: Optional[CleaningStats] = None

    def clean(self, text: str) -> str:
        """
        Clean and normalize text.

        Args:
            text: Input text to clean

        Returns:
            Cleaned text
        """
        if not isinstance(text, str):
            text = str(text)

        original_length = len(text)
        removed_special = 0
        removed_whitespace = 0
        removed_stopwords = 0

        # Normalize whitespace before other operations
        text = self._normalize_whitespace(text)
        removed_whitespace = original_length - len(text)

        # Remove URLs and emails
        text = self.PATTERNS['url'].sub('', text)
        text = self.PATTERNS['email'].sub('', text)

        # Handle special characters
        if self.config.remove_special_chars:
            cleaned = self.PATTERNS['special_chars'].sub('', text)
            removed_special = len(text) - len(cleaned)
            text = cleaned

        # Normalize numbers and special patterns
        text = self._normalize_numbers(text)

        # Lowercase if requested
        if self.config.lowercase:
            text = text.lower()

        # Remove stop words if requested
        if self.config.remove_stop_words:
            words = text.split()
            original_words = len(words)
            words = [w for w in words if w.lower() not in self.LEGAL_STOP_WORDS]
            removed_stopwords = original_words - len(words)
            text = ' '.join(words)

        # Final whitespace cleanup
        text = self._normalize_whitespace(text)

        # Store statistics
        self.stats = CleaningStats(
            original_length=original_length,
            cleaned_length=len(text),
            removed_special_chars=removed_special,
            removed_extra_whitespace=removed_whitespace,
            removed_stop_words=removed_stopwords
        )

        logger.info(f"Text cleaning complete: {original_length} -> {len(text)} chars")

        return text

    def _normalize_whitespace(self, text: str) -> str:
        """Normalize whitespace."""
        # Replace multiple spaces with single space (preserve newlines)
        text = self.PATTERNS['multiple_spaces'].sub(' ', text)
        # Replace many consecutive newlines with double newline
        text = self.PATTERNS['multiple_newlines'].sub('\n\n', text)
        # Strip leading/trailing whitespace
        text = text.strip()
        return text

    def _normalize_numbers(self, text: str) -> str:
        """Normalize standalone numbers (not currency/percentages)."""
        # Replace standalone integers that are NOT part of $, %, or larger numbers
        text = re.sub(r'(?<![$%\d])\b\d+\b(?![%\d,.])', '[NUM]', text)
        return text

    def split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.

        Args:
            text: Input text

        Returns:
            List of sentences
        """
        try:
            import nltk
            from nltk.tokenize import sent_tokenize

            # Download punkt / punkt_tab tokenizer if not present
            for resource in ('tokenizers/punkt_tab', 'tokenizers/punkt'):
                try:
                    nltk.data.find(resource)
                    break
                except LookupError:
                    pass
            else:
                logger.info("Downloading NLTK punkt_tab tokenizer...")
                try:
                    nltk.download('punkt_tab', quiet=True)
                except Exception:
                    nltk.download('punkt', quiet=True)

            return sent_tokenize(text)

        except ImportError:
            logger.warning("NLTK not available, using regex-based sentence splitting")
            sentences = re.split(r'(?<=[.!?])\s+', text)
            return [s.strip() for s in sentences if s.strip()]

    def split_into_paragraphs(self, text: str) -> List[str]:
        """Split text into paragraphs."""
        paragraphs = text.split('\n\n')
        return [p.strip() for p in paragraphs if p.strip()]

    def get_unique_entities(self, text: str) -> set:
        """
        Extract unique entities (simplified pattern matching).
        Use full NER model for production.
        """
        patterns = {
            'CURRENCY': r'\$[\d,]+(?:\.\d{2})?',
            'PERCENTAGE': r'\d+\.?\d*\%',
            'DATE': r'\d{1,2}[-/]\d{1,2}[-/]\d{4}',
        }

        entities = set()
        for entity_type, pattern in patterns.items():
            matches = re.findall(pattern, text)
            entities.update(matches)

        return entities


class ContractTextCleaner(TextCleaner):
    """
    Specialized text cleaner for legal contracts.
    Preserves important legal language and structure.
    """

    # Legal terms to preserve
    LEGAL_TERMS = {
        'hereby', 'whereas', 'notwithstanding', 'accordance', 'pursuant',
        'indemnify', 'indemnification', 'severability', 'waive', 'waiver',
        'amendment', 'annex', 'appendix', 'schedule', 'exhibit'
    }

    def __init__(self, config: PreprocessConfig = None):
        """Initialize contract text cleaner."""
        super().__init__(config)

    def clean(self, text: str) -> str:
        """
        Clean contract text while preserving legal structure.
        """
        if not isinstance(text, str):
            text = str(text)

        original_length = len(text)

        # Normalize whitespace
        text = self._normalize_whitespace(text)

        # Remove URLs and emails
        text = self.PATTERNS['url'].sub('', text)
        text = self.PATTERNS['email'].sub('', text)

        # Conservative special character removal –
        # keep punctuation important for legal documents
        if self.config.remove_special_chars:
            text = re.sub(r"[^a-zA-Z0-9\s\.,\-\%\$\(\)&'\"—–]", '', text)

        # Final normalization
        text = self._normalize_whitespace(text)

        self.stats = CleaningStats(
            original_length=original_length,
            cleaned_length=len(text),
            removed_special_chars=0,
            removed_extra_whitespace=0,
            removed_stop_words=0
        )

        return text

    def extract_sections(self, text: str) -> dict:
        """
        Extract contract sections based on numbering.
        Returns dictionary of section_number: section_text.
        """
        sections = {}

        # Match numbered sections: 1. / 1.1 / 1.1.1 etc.
        pattern = re.compile(
            r'^(\d+(?:\.\d+)*)\s*[.)]\s*(.*?)(?=^\d+(?:\.\d+)*\s*[.)\s]|\Z)',
            re.MULTILINE | re.DOTALL,
        )

        for match in pattern.finditer(text):
            section_num = match.group(1)
            section_text = match.group(2).strip()
            sections[section_num] = section_text

        return sections


def create_text_cleaner(
    contract_specific: bool = True,
    config: Optional[PreprocessConfig] = None,
) -> TextCleaner:
    """
    Factory function to create text cleaner.

    Args:
        contract_specific: Use ContractTextCleaner if True
        config: PreprocessConfig instance

    Returns:
        Configured text cleaner instance
    """
    if contract_specific:
        return ContractTextCleaner(config)
    else:
        return TextCleaner(config)