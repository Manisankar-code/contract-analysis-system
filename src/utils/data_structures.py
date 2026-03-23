"""
Utility classes and data structures for contract analysis.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
from enum import Enum
from datetime import datetime
import uuid


class EntityType(str, Enum):
    """Named Entity types in contracts."""
    OBLIGOR = "OBLIGOR"
    LENDER = "LENDER"
    AMOUNT = "AMOUNT"
    INTEREST_RATE = "INTEREST_RATE"
    MATURITY_DATE = "MATURITY_DATE"
    EFFECTIVE_DATE = "EFFECTIVE_DATE"
    GOVERNING_LAW = "GOVERNING_LAW"


class ClauseType(str, Enum):
    """Types of clauses in contracts."""
    PAYMENT = "PAYMENT"
    TERMINATION = "TERMINATION"
    CONFIDENTIALITY = "CONFIDENTIALITY"
    LIABILITY = "LIABILITY"
    INDEMNIFICATION = "INDEMNIFICATION"
    WARRANTY = "WARRANTY"
    ASSIGNMENT = "ASSIGNMENT"
    DISPUTE = "DISPUTE"
    OTHER = "OTHER"


@dataclass
class Entity:
    """Represents a named entity extracted from contract."""
    entity_type: EntityType
    text: str
    confidence: float
    start: int  # Character position in text
    end: int
    
    def to_dict(self) -> Dict:
        """Convert entity to dictionary."""
        return {
            "type": self.entity_type.value,
            "text": self.text,
            "confidence": round(self.confidence, 4),
            "position": {"start": self.start, "end": self.end}
        }


@dataclass
class Clause:
    """Represents a extracted clause from contract."""
    clause_type: ClauseType
    text: str
    confidence: float
    start: int
    end: int
    
    def to_dict(self) -> Dict:
        """Convert clause to dictionary."""
        return {
            "type": self.clause_type.value,
            "text": self.text,
            "confidence": round(self.confidence, 4),
            "position": {"start": self.start, "end": self.end}
        }


@dataclass
class ExtractionResult:
    """Complete extraction result from a contract."""
    document_id: str
    text: str
    entities: List[Entity] = field(default_factory=list)
    clauses: List[Clause] = field(default_factory=list)
    metadata: Dict = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict:
        """Convert result to dictionary."""
        entities_by_type = {}
        for entity in self.entities:
            entity_type = entity.entity_type.value
            if entity_type not in entities_by_type:
                entities_by_type[entity_type] = []
            entities_by_type[entity_type].append(entity.to_dict())
        
        clauses_by_type = {}
        for clause in self.clauses:
            clause_type = clause.clause_type.value
            if clause_type not in clauses_by_type:
                clauses_by_type[clause_type] = []
            clauses_by_type[clause_type].append(clause.to_dict())
        
        return {
            "document_id": self.document_id,
            "text_length": len(self.text),
            "entities": entities_by_type,
            "clauses": clauses_by_type,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat(),
            "summary": {
                "total_entities": len(self.entities),
                "total_clauses": len(self.clauses),
                "avg_entity_confidence": (
                    sum(e.confidence for e in self.entities) / len(self.entities)
                    if self.entities else 0
                ),
                "avg_clause_confidence": (
                    sum(c.confidence for c in self.clauses) / len(self.clauses)
                    if self.clauses else 0
                )
            }
        }
    
    def get_entity_by_type(self, entity_type: EntityType) -> List[Entity]:
        """Get all entities of a specific type."""
        return [e for e in self.entities if e.entity_type == entity_type]


@dataclass
class Token:
    """Token with BIO tagging information."""
    text: str
    label: str  # BIO tag (B-, I-, O)
    entity_type: Optional[str] = None
    confidence: float = 1.0


@dataclass
class TokenizedSentence:
    """Sentence with tokens and metadata."""
    tokens: List[Token]
    original_text: str
    sentence_id: int = 0
    
    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "sentence_id": self.sentence_id,
            "original_text": self.original_text,
            "tokens": [
                {
                    "text": t.text,
                    "label": t.label,
                    "entity_type": t.entity_type,
                    "confidence": round(t.confidence, 4)
                }
                for t in self.tokens
            ]
        }


def generate_document_id() -> str:
    """Generate a unique document ID."""
    return f"doc_{uuid.uuid4().hex[:12]}_{datetime.now().strftime('%Y%m%d%H%M%S')}"


def create_default_entity(
    entity_type: EntityType,
    text: str,
    confidence: float = 0.0,
    start: int = 0,
    end: int = None
) -> Entity:
    """Create an entity with default values."""
    if end is None:
        end = start + len(text)
    
    return Entity(
        entity_type=entity_type,
        text=text,
        confidence=min(max(confidence, 0.0), 1.0),  # Clamp to [0, 1]
        start=start,
        end=end
    )
