"""
Contract Analysis Pipeline
Main inference pipeline that processes contracts end-to-end.
"""

import logging
from typing import Union, Optional, List
from pathlib import Path

from ..config import PipelineConfig
from ..ocr.ocr_engine import OCREngine, create_ocr_engine
from ..preprocessing.text_cleaner import ContractTextCleaner
from ..ner.ner_model import NERModel, create_ner_model
from ..clause_classifier.classifier import ClauseClassifier, create_clause_classifier
from ..utils.file_loader import FileLoader
from ..utils.data_structures import (
    ExtractionResult,
    Entity,
    Clause,
    ClauseType,
    generate_document_id,
)

logger = logging.getLogger(__name__)


class ContractAnalysisPipeline:
    """
    End-to-end pipeline for analysing legal contracts.
    Orchestrates OCR, preprocessing, NER, and clause classification.
    """

    def __init__(self, config: PipelineConfig = None):
        """
        Initialise the pipeline.

        Args:
            config: PipelineConfig instance with all sub-configs.
        """
        self.config = config or PipelineConfig()

        logger.info("Initialising Contract Analysis Pipeline…")

        self.ocr_engine: OCREngine = create_ocr_engine(self.config.ocr_config)
        self.text_cleaner: ContractTextCleaner = ContractTextCleaner(
            self.config.preprocess_config
        )
        self.ner_model: NERModel = create_ner_model(self.config.ner_config)
        self.clause_classifier: ClauseClassifier = create_clause_classifier(
            self.config.classifier_config
        )

        logger.info("Pipeline initialisation complete.")

    # ── Document analysis ─────────────────────────────────────────────────────

    def analyze_document(
        self,
        file_path: Union[str, Path],
        document_id: Optional[str] = None,
        enhance_with_ocr: bool = False,
    ) -> ExtractionResult:
        """
        Analyse a contract document end-to-end.

        Args:
            file_path: Path to document (PDF, image, or text).
            document_id: Optional custom document ID.
            enhance_with_ocr: Use OCR even for digital PDFs.

        Returns:
            ExtractionResult with all extracted information.
        """
        file_path = Path(file_path)
        document_id = document_id or generate_document_id()

        try:
            logger.info(f"Starting analysis of {file_path}")

            # Step 1: Load document
            logger.info("Step 1/4: Loading document…")
            text = self._load_document(file_path, enhance_with_ocr)

            if not text or not text.strip():
                logger.warning(f"No text extracted from {file_path}")
                return ExtractionResult(
                    document_id=document_id,
                    text="",
                    metadata={
                        "file_path": str(file_path),
                        "error": "No text extracted",
                    },
                )

            # Step 2: Preprocess text
            logger.info("Step 2/4: Preprocessing text…")
            cleaned_text = self.text_cleaner.clean(text)

            # Step 3: Extract entities (run on full text for context)
            logger.info("Step 3/4: Extracting entities…")
            entities = self._extract_entities(cleaned_text)

            # Step 4: Classify clauses (paragraph-level)
            logger.info("Step 4/4: Classifying clauses…")
            clauses = self._classify_clauses(cleaned_text)

            result = ExtractionResult(
                document_id=document_id,
                text=cleaned_text,
                entities=entities,
                clauses=clauses,
                metadata={
                    "file_path": str(file_path),
                    "original_length": len(text),
                    "processed_length": len(cleaned_text),
                },
            )

            logger.info(
                f"Analysis complete – {len(entities)} entities, {len(clauses)} clauses."
            )
            return result

        except Exception as exc:
            logger.error(f"Error analysing document {file_path}: {exc}")
            raise

    def analyze_text(
        self,
        text: str,
        document_id: Optional[str] = None,
    ) -> ExtractionResult:
        """
        Analyse raw contract text.

        Args:
            text: Contract text.
            document_id: Optional custom document ID.

        Returns:
            ExtractionResult.
        """
        document_id = document_id or generate_document_id()

        try:
            logger.info("Analysing contract text…")

            cleaned_text = self.text_cleaner.clean(text)
            entities = self._extract_entities(cleaned_text)
            clauses = self._classify_clauses(cleaned_text)

            result = ExtractionResult(
                document_id=document_id,
                text=cleaned_text,
                entities=entities,
                clauses=clauses,
                metadata={"source": "raw_text"},
            )

            logger.info(
                f"Analysis complete – {len(entities)} entities, {len(clauses)} clauses."
            )
            return result

        except Exception as exc:
            logger.error(f"Error analysing text: {exc}")
            raise

    # ── Internal helpers ──────────────────────────────────────────────────────

    def _load_document(self, file_path: Path, use_ocr: bool = False) -> str:
        """Load document text using the appropriate method."""
        file_type = FileLoader.get_file_type(file_path)

        if file_type == "text":
            return FileLoader.load_text_file(file_path)

        elif file_type == "pdf":
            if use_ocr:
                logger.info("Using OCR for PDF processing…")
                return self.ocr_engine.extract_text_from_pdf_image(file_path).text
            else:
                text = FileLoader.load_pdf(file_path)
                if not text or len(text.strip()) < 100:
                    logger.info("Digital PDF extraction produced little text – falling back to OCR…")
                    return self.ocr_engine.extract_text_from_pdf_image(file_path).text
                return text

        elif file_type == "image":
            logger.info("Using OCR for image processing…")
            return self.ocr_engine.extract_text(file_path).text

        else:
            raise ValueError(f"Unknown file type: {file_type}")

    def _extract_entities(
        self,
        text: str,
        confidence_threshold: float = 0.5,
    ) -> List[Entity]:
        """
        Extract entities.

        Runs NER on the full document text for maximum context, then falls
        back to sentence-level extraction if the text is very long.
        """
        try:
            # For shorter documents run on full text (better context for rules)
            if len(text) <= 15000:
                entities = self.ner_model.extract_entities(text, confidence_threshold)
                return entities

            # For long documents process in sentence chunks
            sentences = self.text_cleaner.split_into_sentences(text)
            all_entities: List[Entity] = []
            char_offset = 0

            for sentence in sentences:
                ents = self.ner_model.extract_entities(sentence, confidence_threshold)
                for ent in ents:
                    ent.start += char_offset
                    ent.end += char_offset
                all_entities.extend(ents)
                char_offset += len(sentence) + 1

            return all_entities

        except Exception as exc:
            logger.error(f"Error extracting entities: {exc}")
            return []

    def _classify_clauses(
        self,
        text: str,
        confidence_threshold: float = 0.3,
    ) -> List[Clause]:
        """Classify clauses by splitting text into paragraphs."""
        try:
            paragraphs = self.text_cleaner.split_into_paragraphs(text)
            all_clauses: List[Clause] = []
            char_offset = 0

            for paragraph in paragraphs:
                classification = self.clause_classifier.classify_clause(
                    paragraph, confidence_threshold
                )
                if classification:
                    clause_type, confidence = classification
                    all_clauses.append(
                        Clause(
                            clause_type=clause_type,
                            text=paragraph,
                            confidence=confidence,
                            start=char_offset,
                            end=char_offset + len(paragraph),
                        )
                    )
                char_offset += len(paragraph) + 2  # +2 for \n\n separator

            return all_clauses

        except Exception as exc:
            logger.error(f"Error classifying clauses: {exc}")
            return []

    # ── Summary helpers ───────────────────────────────────────────────────────

    def get_entity_summary(self, result: ExtractionResult) -> dict:
        """Get summary of extracted entities grouped by type."""
        summary = {}
        for entity_type in sorted({e.entity_type for e in result.entities}):
            ents = result.get_entity_by_type(entity_type)
            summary[entity_type.value] = {
                "count": len(ents),
                "examples": [e.text for e in ents[:3]],
                "avg_confidence": round(
                    sum(e.confidence for e in ents) / len(ents), 4
                ),
            }
        return summary

    def get_clause_summary(self, result: ExtractionResult) -> dict:
        """Get summary of classified clauses grouped by type."""
        return self.clause_classifier.get_clause_statistics(result.clauses)


def create_pipeline(config: Optional[PipelineConfig] = None) -> ContractAnalysisPipeline:
    """Factory function to create the analysis pipeline."""
    return ContractAnalysisPipeline(config)