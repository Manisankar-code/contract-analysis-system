"""
Test cases for the Contract Analysis System.
Tests data structures, preprocessing, and end-to-end pipeline.
"""

import pytest
import json
from pathlib import Path

# Ensure project root is on sys.path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.pipeline.contract_pipeline import create_pipeline
from src.config import PipelineConfig
from src.utils.data_structures import (
    Entity, Clause, EntityType, ClauseType, ExtractionResult
)
from src.preprocessing.text_cleaner import TextCleaner, ContractTextCleaner
from src.ocr.ocr_engine import OCREngine


# ─────────────────────────────────────────────────────────────────────────────
# Data structure tests
# ─────────────────────────────────────────────────────────────────────────────

class TestDataStructures:
    """Test data structure classes."""

    def test_entity_creation(self):
        """Test Entity creation and attribute access."""
        entity = Entity(
            entity_type=EntityType.OBLIGOR,
            text="ABC Corporation",
            confidence=0.95,
            start=10,
            end=24,
        )
        assert entity.entity_type == EntityType.OBLIGOR
        assert entity.text == "ABC Corporation"
        assert entity.confidence == 0.95

    def test_entity_to_dict(self):
        """Test Entity serialisation."""
        entity = Entity(EntityType.LENDER, "XYZ Bank", 0.88, 0, 8)
        d = entity.to_dict()
        assert d["type"] == "LENDER"
        assert d["text"] == "XYZ Bank"
        assert "confidence" in d
        assert "position" in d

    def test_clause_creation(self):
        """Test Clause creation."""
        clause = Clause(
            clause_type=ClauseType.PAYMENT,
            text="The borrower shall pay monthly",
            confidence=0.87,
            start=100,
            end=132,
        )
        assert clause.clause_type == ClauseType.PAYMENT
        assert "pay" in clause.text.lower()

    def test_clause_to_dict(self):
        """Test Clause serialisation."""
        clause = Clause(ClauseType.CONFIDENTIALITY, "Confidential clause", 0.80, 0, 19)
        d = clause.to_dict()
        assert d["type"] == "CONFIDENTIALITY"
        assert "confidence" in d

    def test_extraction_result(self):
        """Test ExtractionResult creation and helpers."""
        entity = Entity(EntityType.OBLIGOR, "ABC Corp", 0.9, 0, 8)
        clause = Clause(ClauseType.PAYMENT, "Payment clause text", 0.85, 50, 70)

        result = ExtractionResult(
            document_id="test_001",
            text="Full contract text here",
            entities=[entity],
            clauses=[clause],
        )

        assert result.document_id == "test_001"
        assert len(result.entities) == 1
        assert len(result.clauses) == 1

        obligors = result.get_entity_by_type(EntityType.OBLIGOR)
        assert len(obligors) == 1

        d = result.to_dict()
        assert "document_id" in d
        assert "OBLIGOR" in d["entities"]
        assert "PAYMENT" in d["clauses"]


# ─────────────────────────────────────────────────────────────────────────────
# Text cleaner tests
# ─────────────────────────────────────────────────────────────────────────────

class TestTextCleaner:
    """Test text cleaning functionality."""

    def test_basic_cleaning(self):
        """Multiple spaces should be collapsed."""
        cleaner = TextCleaner()
        text = "  This  is   a test  contract.   "
        cleaned = cleaner.clean(text)
        assert "  " not in cleaned
        assert cleaned.startswith("This")

    def test_contract_specific_cleaning(self):
        """ContractTextCleaner preserves legal terms."""
        cleaner = ContractTextCleaner()
        text = "Hereby, the Party A and Party B enter into this Agreement."
        cleaned = cleaner.clean(text)
        assert "Hereby" in cleaned or "hereby" in cleaned
        assert len(cleaned) > 0

    def test_sentence_splitting(self):
        """Should produce at least 3 sentences."""
        cleaner = TextCleaner()
        text = "This is sentence one. This is sentence two. And a third one."
        sentences = cleaner.split_into_sentences(text)
        assert len(sentences) >= 3

    def test_paragraph_splitting(self):
        """Should split on double newlines."""
        cleaner = TextCleaner()
        text = "Para 1\n\nPara 2\n\nPara 3"
        paragraphs = cleaner.split_into_paragraphs(text)
        assert len(paragraphs) == 3

    def test_section_extraction(self):
        """ContractTextCleaner extract_sections should find numbered sections."""
        cleaner = ContractTextCleaner()
        text = "1. Introduction\nSome intro text.\n2. Payment\nPayment terms here."
        sections = cleaner.extract_sections(text)
        # At least one section should be found
        assert isinstance(sections, dict)


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline tests
# ─────────────────────────────────────────────────────────────────────────────

class TestPipeline:
    """Test the analysis pipeline."""

    @pytest.fixture(scope="class")
    def pipeline(self):
        """Create pipeline once per class."""
        return create_pipeline()

    def test_pipeline_creation(self, pipeline):
        """Pipeline initialises all components."""
        assert pipeline is not None
        assert pipeline.ocr_engine is not None
        assert pipeline.text_cleaner is not None
        assert pipeline.ner_model is not None
        assert pipeline.clause_classifier is not None

    def test_text_analysis_basic(self, pipeline):
        """Pipeline should return a valid ExtractionResult for simple text."""
        text = (
            "LOAN AGREEMENT\n\n"
            "This agreement is between ABC Corporation (Obligor) and XYZ Bank (Lender).\n\n"
            "The loan amount is Five Million Dollars ($5,000,000.00).\n\n"
            "The interest rate is 5.2% per annum."
        )
        result = pipeline.analyze_text(text)
        assert result.document_id is not None
        assert len(result.text) > 0
        assert isinstance(result.entities, list)
        assert isinstance(result.clauses, list)

    def test_entity_detection_loan(self, pipeline):
        """Loan amounts and rates should be detected as entities."""
        text = "The total amount is $5,000,000.00 at an interest rate of 5.25% per annum."
        result = pipeline.analyze_text(text)
        entity_types = {e.entity_type for e in result.entities}
        assert EntityType.AMOUNT in entity_types or EntityType.INTEREST_RATE in entity_types

    def test_confidentiality_clause_detection(self, pipeline):
        """Confidentiality clause should be classified correctly."""
        text = (
            "Each party agrees to hold all Confidential Information in strict confidence "
            "and shall not disclose Confidential Information to any third party."
        )
        result = pipeline.analyze_text(text)
        clause_types = {c.clause_type for c in result.clauses}
        assert ClauseType.CONFIDENTIALITY in clause_types

    def test_payment_clause_detection(self, pipeline):
        """Payment clause should be classified correctly."""
        text = (
            "Borrower shall make monthly payments of principal and interest beginning "
            "on February 15, 2024. Each monthly installment shall be $94,382.00."
        )
        result = pipeline.analyze_text(text)
        clause_types = {c.clause_type for c in result.clauses}
        assert ClauseType.PAYMENT in clause_types

    def test_result_serialisation(self, pipeline):
        """ExtractionResult.to_dict() should produce valid JSON."""
        text = "The Borrower agrees to pay the Lender $10,000.00."
        result = pipeline.analyze_text(text)
        d = result.to_dict()
        json_str = json.dumps(d, default=str)
        parsed = json.loads(json_str)
        assert parsed["document_id"] == result.document_id


# ─────────────────────────────────────────────────────────────────────────────
# Sample contract tests
# ─────────────────────────────────────────────────────────────────────────────

class TestSampleContracts:
    """Integration tests with real sample contracts."""

    @pytest.fixture
    def loan_contract_path(self):
        return Path(__file__).parent.parent / "data" / "raw_contracts" / "sample_loan_agreement.txt"

    @pytest.fixture
    def service_contract_path(self):
        return Path(__file__).parent.parent / "data" / "raw_contracts" / "sample_service_agreement.txt"

    def test_loan_contract_exists(self, loan_contract_path):
        assert loan_contract_path.exists(), f"Not found: {loan_contract_path}"

    def test_service_contract_exists(self, service_contract_path):
        assert service_contract_path.exists(), f"Not found: {service_contract_path}"

    def test_analyze_loan_agreement(self, loan_contract_path):
        if not loan_contract_path.exists():
            pytest.skip("Sample loan contract not available")
        pipeline = create_pipeline()
        result = pipeline.analyze_document(loan_contract_path)
        assert result.document_id is not None
        assert len(result.text) > 100
        # Loan should have financial entities
        entity_types = {e.entity_type for e in result.entities}
        assert len(entity_types) > 0, "Should detect at least one entity type"

    def test_analyze_service_agreement(self, service_contract_path):
        if not service_contract_path.exists():
            pytest.skip("Sample service contract not available")
        pipeline = create_pipeline()
        result = pipeline.analyze_document(service_contract_path)
        assert result.document_id is not None
        assert len(result.text) > 100
        # Service agreement should have confidentiality clause
        clause_types = {c.clause_type for c in result.clauses}
        assert len(clause_types) > 0, "Should classify at least one clause type"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])