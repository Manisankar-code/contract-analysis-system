"""
Named Entity Recognition (NER) Model
Extracts key entities from legal contracts using a hybrid rule-based + NLP approach.
Works out-of-the-box without fine-tuned contract-specific weights.
"""

import re
import logging
from typing import List, Tuple, Optional, Dict
from pathlib import Path

from ..config import NERConfig
from ..utils.data_structures import Entity, EntityType

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Rule-based patterns for financial / legal entities
# ─────────────────────────────────────────────────────────────────────────────

# Monetary patterns: $5,000,000.00 / Five Million Dollars ($5,000,000)
_MONEY_PATTERNS = [
    re.compile(r'\$[\d,]+(?:\.\d{2})?', re.IGNORECASE),
    re.compile(
        r'\b(?:one|two|three|four|five|six|seven|eight|nine|ten|'
        r'eleven|twelve|fifteen|twenty|thirty|forty|fifty|'
        r'hundred|thousand|million|billion)\s+(?:\w+\s+)*dollars?\b',
        re.IGNORECASE
    ),
    re.compile(r'\b\d[\d,]*(?:\.\d+)?\s*(?:USD|usd|dollars?)\b', re.IGNORECASE),
]

# Interest / percentage patterns
_RATE_PATTERNS = [
    re.compile(r'\b\d+(?:\.\d+)?\s*%(?:\s*per\s+annum)?\b', re.IGNORECASE),
    re.compile(r'\b\d+(?:\.\d+)?\s*percent(?:\s+per\s+annum)?\b', re.IGNORECASE),
]

# Date patterns
_DATE_PATTERNS = [
    re.compile(
        r'\b(?:January|February|March|April|May|June|July|August|September|'
        r'October|November|December)\s+\d{1,2},?\s+\d{4}\b',
        re.IGNORECASE
    ),
    re.compile(r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b'),
    re.compile(r'\b\d{4}-\d{2}-\d{2}\b'),
]

# Governing law patterns
_GOV_LAW_PATTERNS = [
    re.compile(
        r'(?:laws?\s+of\s+the\s+(?:State|Republic|Commonwealth)\s+of\s+'
        r'[A-Z][a-zA-Z\s]+?)(?=[\.,\n])',
        re.IGNORECASE
    ),
    re.compile(
        r'(?:governed\s+by\s+(?:and\s+construed\s+in\s+accordance\s+with\s+)?'
        r'(?:the\s+)?laws?\s+of\s+[A-Z][a-zA-Z\s]+?)(?=[\.,\n])',
        re.IGNORECASE
    ),
    re.compile(r'\b(?:State\s+of\s+[A-Z][a-zA-Z]+|California|New\s+York|Delaware|Texas)\b'),
]

# Party / obligor / lender keywords (context phrases around party names)
_OBLIGOR_CONTEXT = re.compile(
    r'(?:Borrower|Obligor|Client|Buyer|Debtor|Company)[:\s]*([A-Z][A-Za-z\s,\.]+?)'
    r'(?=,\s*a\s|\s*\(|\n|,\s*with)',
    re.IGNORECASE
)
_LENDER_CONTEXT = re.compile(
    r'(?:Lender|Creditor|Bank|Service\s+Provider|Seller|Vendor)[:\s]*([A-Z][A-Za-z\s,\.]+?)'
    r'(?=,\s*a\s|\s*\(|\n|,\s*with)',
    re.IGNORECASE
)

# Maturity / effective date context
_MATURITY_DATE_CTX = re.compile(
    r'(?:Maturity\s+Date|due\s+and\s+payable)[^\n]{0,80}'
    r'((?:January|February|March|April|May|June|July|August|September|'
    r'October|November|December)\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})',
    re.IGNORECASE
)
_EFFECTIVE_DATE_CTX = re.compile(
    r'(?:Effective\s+Date|entered\s+into\s+as\s+of|dated?\s+as\s+of)[^\n]{0,60}'
    r'((?:January|February|March|April|May|June|July|August|September|'
    r'October|November|December)\s+\d{1,2},?\s+\d{4}|\d{4}-\d{2}-\d{2})',
    re.IGNORECASE
)


class NERModel:
    """
    Named Entity Recognition model for legal contracts.

    Uses a hybrid approach:
      1. Pattern/Rule-based extraction (always-on, zero dependencies)
      2. spaCy NER (optional – adds ORG / DATE entities when available)

    This design ensures the system works "out of the box" without requiring
    fine-tuned contract-specific transformer weights.
    """

    def __init__(self, config: NERConfig = None, model_name: str = None):
        self.config = config or NERConfig()
        self.model_name = model_name or self.config.model_name
        self._spacy_nlp = None
        self._load_spacy()

    # ── initialisation ────────────────────────────────────────────────────────

    def _load_spacy(self) -> None:
        """Try to load a spaCy model for extra coverage."""
        for model in ("en_core_web_sm", "en_core_web_md", "en_core_web_lg"):
            try:
                import spacy  # noqa: F401
                nlp = __import__("spacy").load(model)
                self._spacy_nlp = nlp
                logger.info(f"spaCy model '{model}' loaded for supplementary NER.")
                return
            except Exception:
                pass
        logger.warning(
            "spaCy English model not found. Running rule-based NER only. "
            "Install with: python -m spacy download en_core_web_sm"
        )

    # ── public API ────────────────────────────────────────────────────────────

    def extract_entities(
        self,
        text: str,
        confidence_threshold: float = 0.5,
    ) -> List[Entity]:
        """
        Extract named entities from contract text.

        Args:
            text: Input text (sentence or paragraph).
            confidence_threshold: Minimum confidence score.

        Returns:
            Deduplicated list of Entity objects.
        """
        if not text or not text.strip():
            return []

        entities: List[Entity] = []

        # 1. Rule-based extraction (high confidence)
        entities.extend(self._extract_rule_based(text))

        # 2. spaCy supplementary extraction (medium confidence)
        if self._spacy_nlp:
            entities.extend(self._extract_spacy(text))

        # 3. Deduplicate overlapping spans
        entities = self._deduplicate(entities)

        # 4. Apply confidence threshold
        entities = [e for e in entities if e.confidence >= confidence_threshold]

        logger.info(f"NER extracted {len(entities)} entities.")
        return entities

    # ── internal extractors ───────────────────────────────────────────────────

    def _extract_rule_based(self, text: str) -> List[Entity]:
        """High-confidence pattern-based extraction."""
        entities: List[Entity] = []

        # OBLIGOR (context-aware)
        for m in _OBLIGOR_CONTEXT.finditer(text):
            raw = m.group(1).strip().rstrip(",.")
            if raw and len(raw) > 2:
                entities.append(Entity(
                    entity_type=EntityType.OBLIGOR,
                    text=raw,
                    confidence=0.90,
                    start=m.start(1),
                    end=m.end(1),
                ))

        # LENDER (context-aware)
        for m in _LENDER_CONTEXT.finditer(text):
            raw = m.group(1).strip().rstrip(",.")
            if raw and len(raw) > 2:
                entities.append(Entity(
                    entity_type=EntityType.LENDER,
                    text=raw,
                    confidence=0.90,
                    start=m.start(1),
                    end=m.end(1),
                ))

        # AMOUNT
        for pat in _MONEY_PATTERNS:
            for m in pat.finditer(text):
                entities.append(Entity(
                    entity_type=EntityType.AMOUNT,
                    text=m.group().strip(),
                    confidence=0.92,
                    start=m.start(),
                    end=m.end(),
                ))

        # INTEREST_RATE
        for pat in _RATE_PATTERNS:
            for m in pat.finditer(text):
                entities.append(Entity(
                    entity_type=EntityType.INTEREST_RATE,
                    text=m.group().strip(),
                    confidence=0.91,
                    start=m.start(),
                    end=m.end(),
                ))

        # MATURITY_DATE (contextual first, then generic)
        maturity_found = set()
        for m in _MATURITY_DATE_CTX.finditer(text):
            val = m.group(1).strip()
            if val not in maturity_found:
                maturity_found.add(val)
                entities.append(Entity(
                    entity_type=EntityType.MATURITY_DATE,
                    text=val,
                    confidence=0.93,
                    start=m.start(1),
                    end=m.end(1),
                ))

        # EFFECTIVE_DATE (contextual)
        effective_found = set()
        for m in _EFFECTIVE_DATE_CTX.finditer(text):
            val = m.group(1).strip()
            if val not in effective_found:
                effective_found.add(val)
                entities.append(Entity(
                    entity_type=EntityType.EFFECTIVE_DATE,
                    text=val,
                    confidence=0.93,
                    start=m.start(1),
                    end=m.end(1),
                ))

        # GOVERNING_LAW
        for pat in _GOV_LAW_PATTERNS:
            for m in pat.finditer(text):
                val = m.group().strip()
                if len(val) > 3:
                    entities.append(Entity(
                        entity_type=EntityType.GOVERNING_LAW,
                        text=val,
                        confidence=0.85,
                        start=m.start(),
                        end=m.end(),
                    ))

        return entities

    def _extract_spacy(self, text: str) -> List[Entity]:
        """Use spaCy to extract supplementary ORG and DATE entities."""
        try:
            doc = self._spacy_nlp(text[:10000])  # cap to avoid OOM
        except Exception as e:
            logger.warning(f"spaCy NER error: {e}")
            return []

        entities: List[Entity] = []
        for ent in doc.ents:
            if ent.label_ == "ORG":
                # Treat unclassified orgs as OBLIGOR with lower confidence
                entities.append(Entity(
                    entity_type=EntityType.OBLIGOR,
                    text=ent.text.strip(),
                    confidence=0.65,
                    start=ent.start_char,
                    end=ent.end_char,
                ))
            elif ent.label_ in ("DATE", "TIME"):
                # Generic date – we don't know if maturity or effective; skip if
                # already covered by contextual rules. Label as EFFECTIVE_DATE.
                entities.append(Entity(
                    entity_type=EntityType.EFFECTIVE_DATE,
                    text=ent.text.strip(),
                    confidence=0.60,
                    start=ent.start_char,
                    end=ent.end_char,
                ))
            elif ent.label_ == "MONEY":
                entities.append(Entity(
                    entity_type=EntityType.AMOUNT,
                    text=ent.text.strip(),
                    confidence=0.75,
                    start=ent.start_char,
                    end=ent.end_char,
                ))
            elif ent.label_ == "PERCENT":
                entities.append(Entity(
                    entity_type=EntityType.INTEREST_RATE,
                    text=ent.text.strip(),
                    confidence=0.72,
                    start=ent.start_char,
                    end=ent.end_char,
                ))
        return entities

    def _deduplicate(self, entities: List[Entity]) -> List[Entity]:
        """
        Remove duplicates / heavily overlapping spans.
        When spans of the same type overlap, keep the one with higher confidence.
        """
        if not entities:
            return []

        # Sort by start position, then by descending confidence
        entities.sort(key=lambda e: (e.start, -e.confidence))

        kept: List[Entity] = []
        for ent in entities:
            overlaps = False
            for prev in kept:
                if prev.entity_type == ent.entity_type:
                    # Check text-level duplicate
                    if prev.text.strip() == ent.text.strip():
                        overlaps = True
                        break
                    # Check span overlap
                    if not (ent.end <= prev.start or ent.start >= prev.end):
                        overlaps = True
                        break
            if not overlaps:
                kept.append(ent)

        return kept

    # ── compatibility shims ───────────────────────────────────────────────────

    def predict(self, text: str, return_all_scores: bool = False) -> List[dict]:
        """Return raw prediction dicts (for API compatibility)."""
        entities = self.extract_entities(text)
        return [
            {
                "entity": e.entity_type.value,
                "word": e.text,
                "score": e.confidence,
                "start": e.start,
                "end": e.end,
            }
            for e in entities
        ]

    def get_label_id_to_name(self) -> dict:
        """Return label mapping."""
        return {v: k for k, v in self.config.entity_labels.items()}

    def to_eval_mode(self) -> None:
        pass

    def to_train_mode(self) -> None:
        pass

    def save(self, path: str) -> None:
        logger.warning("Rule-based NER model does not require saving.")

    def load(self, path: str) -> None:
        logger.warning("Rule-based NER model does not require loading.")


def create_ner_model(config: Optional[NERConfig] = None) -> NERModel:
    """Factory function to create the NER model."""
    return NERModel(config)