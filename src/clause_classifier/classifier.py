"""
Clause Classification Model
Classifies clauses in legal contracts (payment, termination, etc.)
Uses a keyword-based approach that works without fine-tuned model weights,
with an optional transformer upgrade path.
"""

import re
import logging
from typing import List, Optional, Tuple, Dict
from pathlib import Path

from ..config import ClassifierConfig
from ..utils.data_structures import Clause, ClauseType

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
# Keyword vocabulary per clause type  (ordered: more specific phrases first)
# ─────────────────────────────────────────────────────────────────────────────

_CLAUSE_KEYWORDS: Dict[ClauseType, List[str]] = {
    ClauseType.PAYMENT: [
        "monthly payment", "shall pay", "service fee", "payment schedule",
        "payment terms", "remittance", "invoice", "installment",
        "due and payable", "prepayment", "late payment", "late charge",
        "interest accrues", "wire transfer", "bank transfer",
        "pay", "payment", "fee", "amount due", "outstanding balance",
    ],
    ClauseType.TERMINATION: [
        "termination for cause", "termination for convenience",
        "terminate this agreement", "termination notice",
        "notice of termination", "right to terminate", "shall terminate",
        "effect of termination", "termination fee",
        "termination", "terminate", "cancellation", "cancel",
    ],
    ClauseType.CONFIDENTIALITY: [
        "confidential information", "non-disclosure", "nda",
        "proprietary information", "trade secret", "disclose", "disclosure",
        "confidentiality obligations", "classified",
        "confidential", "confidentiality", "non-public information",
    ],
    ClauseType.LIABILITY: [
        "limitation of liability", "indirect damages", "consequential damages",
        "punitive damages", "incidental damages", "cap on liability",
        "shall not be liable", "in no event", "no liability",
        "liability", "damages", "limited liability",
    ],
    ClauseType.INDEMNIFICATION: [
        "indemnify", "indemnification", "indemnify and hold harmless",
        "hold harmless", "defend and indemnify",
        "defend", "indemnitor", "indemnitee",
    ],
    ClauseType.WARRANTY: [
        "warrants that", "warranty", "warranties",
        "represents and warrants", "limited warranty",
        "no warranty", "disclaimer of warranties", "as-is",
        "guarantee", "merchantability", "fitness for purpose",
    ],
    ClauseType.ASSIGNMENT: [
        "assignment of rights", "may not assign", "shall not assign",
        "assignment without consent", "right to assign",
        "assign", "assignment", "transfer of rights",
        "assignee", "assignor",
    ],
    ClauseType.DISPUTE: [
        "dispute resolution", "arbitration", "mediation", "litigation",
        "governing law", "jurisdiction", "venue", "american arbitration",
        "jams", "binding arbitration", "good-faith negotiation",
        "dispute", "conflict resolution",
    ],
}

# Pre-compile all keyword patterns for performance
_COMPILED: Dict[ClauseType, List[re.Pattern]] = {
    ct: [re.compile(r'\b' + re.escape(kw) + r'\b', re.IGNORECASE)
         for kw in keywords]
    for ct, keywords in _CLAUSE_KEYWORDS.items()
}

# Weight decay per keyword rank (more specific → higher weight)
_WEIGHT_DECAY = 0.85


def _score_text(text: str) -> Dict[ClauseType, float]:
    """Return a raw relevance score for each clause type."""
    scores: Dict[ClauseType, float] = {ct: 0.0 for ct in ClauseType}
    text_lower = text.lower()

    for clause_type, patterns in _COMPILED.items():
        for rank, pat in enumerate(patterns):
            if pat.search(text_lower):
                # Earlier (more specific) keywords have higher weight
                scores[clause_type] += (_WEIGHT_DECAY ** rank)

    return scores


def _normalise_scores(raw: Dict[ClauseType, float]) -> Dict[ClauseType, float]:
    """Softmax-like normalisation so scores sum to ~1."""
    import math
    total = sum(math.exp(v) for v in raw.values())
    if total == 0:
        return raw
    return {ct: math.exp(v) / total for ct, v in raw.items()}


class ClauseClassifier:
    """
    Clause Classification model for legal contracts.

    Uses keyword-scoring as the primary method (zero ML dependency) with an
    optional transformer upgrade when the model is available and pre-trained.
    """

    def __init__(self, config: ClassifierConfig = None, model_name: str = None):
        self.config = config or ClassifierConfig()
        self.model_name = model_name or self.config.model_name
        # Transformer model is not loaded by default (avoids long startup + downloads)
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        logger.info("Clause classifier initialised (keyword-based mode).")

    # ── public API ────────────────────────────────────────────────────────────

    def classify_clause(
        self,
        text: str,
        confidence_threshold: float = 0.3,
    ) -> Optional[Tuple[ClauseType, float]]:
        """
        Classify a single clause.

        Args:
            text: Clause text.
            confidence_threshold: Minimum confidence to return a result.

        Returns:
            (ClauseType, confidence) or None if below threshold.
        """
        if not text or len(text.strip()) < 10:
            return None

        raw = _score_text(text)

        # Remove OTHER from competition – it wins only by absence
        raw_without_other = {ct: v for ct, v in raw.items() if ct != ClauseType.OTHER}
        best_type = max(raw_without_other, key=lambda ct: raw_without_other[ct])
        best_raw = raw_without_other[best_type]

        if best_raw == 0.0:
            # Nothing matched → return OTHER with very low confidence
            clause_type = ClauseType.OTHER
            confidence = 0.50
        else:
            normalised = _normalise_scores(raw)
            confidence = round(min(normalised[best_type] * 5.0, 1.0), 4)
            clause_type = best_type

        if confidence < confidence_threshold:
            return None

        return clause_type, confidence

    def classify_clauses(
        self,
        clauses: List[str],
        confidence_threshold: float = 0.3,
    ) -> List[Clause]:
        """Classify multiple clause texts."""
        classified: List[Clause] = []

        for clause_text in clauses:
            result = self.classify_clause(clause_text, confidence_threshold)
            if result:
                clause_type, confidence = result
                classified.append(Clause(
                    clause_type=clause_type,
                    text=clause_text,
                    confidence=confidence,
                    start=0,
                    end=len(clause_text),
                ))

        logger.info(f"Classified {len(classified)}/{len(clauses)} clauses.")
        return classified

    def get_clause_statistics(self, clauses: List[Clause]) -> dict:
        """Return per-type count and average confidence."""
        stats: dict = {}
        total_confidence = 0.0

        for clause_type in ClauseType:
            type_clauses = [c for c in clauses if c.clause_type == clause_type]
            count = len(type_clauses)
            if count > 0:
                avg_conf = sum(c.confidence for c in type_clauses) / count
                stats[clause_type.value] = {
                    "count": count,
                    "avg_confidence": round(avg_conf, 4),
                }
                total_confidence += sum(c.confidence for c in type_clauses)

        total_clauses = len(clauses)
        stats["total"] = total_clauses
        stats["avg_confidence"] = (
            round(total_confidence / total_clauses, 4) if total_clauses > 0 else 0
        )
        return stats

    # ── prediction interface (for compatibility) ──────────────────────────────

    def predict(self, text: str) -> List[dict]:
        """Return raw scores for all clause types."""
        raw = _score_text(text)
        normalised = _normalise_scores(raw)
        return [
            {"label": ct.value, "score": normalised[ct]}
            for ct in ClauseType
        ]

    def get_label_id_to_name(self) -> dict:
        return {v: k for k, v in self.config.clause_labels.items()}

    def to_eval_mode(self) -> None:
        pass

    def to_train_mode(self) -> None:
        pass

    def save(self, path: str) -> None:
        logger.warning("Keyword-based classifier does not require saving.")

    def load(self, path: str) -> None:
        logger.warning("Keyword-based classifier does not require loading.")


def create_clause_classifier(
    config: Optional[ClassifierConfig] = None,
) -> ClauseClassifier:
    """Factory function to create clause classifier."""
    return ClauseClassifier(config)