"""
Configuration settings for the Contract Analysis System.
Manages environment variables and project-wide settings.
"""

import os
from pathlib import Path
from typing import Dict, Optional
from dataclasses import dataclass

# Project paths
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw_contracts"
PROCESSED_DATA_DIR = DATA_DIR / "processed_data"
MODELS_DIR = PROJECT_ROOT / "models"
LOGS_DIR = PROJECT_ROOT / "logs"

# Model directories
NER_MODEL_DIR = MODELS_DIR / "ner_model"
CLAUSE_CLASSIFIER_DIR = MODELS_DIR / "clause_classifier"


@dataclass
class OCRConfig:
    """Configuration for OCR processing."""
    use_tesseract: bool = True
    tesseract_path: Optional[str] = None
    language: str = "eng"
    dpi: int = 300
    timeout: int = 60  # seconds


@dataclass
class NERConfig:
    """Configuration for Named Entity Recognition."""
    model_name: str = "bert-base-cased"
    pretrained_checkpoint: Optional[str] = None
    max_length: int = 512
    batch_size: int = 32
    learning_rate: float = 2e-5
    num_epochs: int = 3
    device: str = "cpu"  # "cpu" or "cuda"
    
    # Entity types to extract
    entity_labels: Dict[str, int] = None
    
    def __post_init__(self):
        if self.entity_labels is None:
            self.entity_labels = {
                "O": 0,  # Outside
                "B-OBLIGOR": 1,  # Beginning of Obligor
                "I-OBLIGOR": 2,  # Inside Obligor
                "B-LENDER": 3,
                "I-LENDER": 4,
                "B-AMOUNT": 5,
                "I-AMOUNT": 6,
                "B-RATE": 7,
                "I-RATE": 8,
                "B-DATE": 9,
                "I-DATE": 10,
                "B-LAW": 11,
                "I-LAW": 12,
            }


@dataclass
class ClassifierConfig:
    """Configuration for Clause Classification."""
    model_name: str = "nlpaueb/legal-bert-base-uncased"
    pretrained_checkpoint: Optional[str] = None
    max_length: int = 512
    batch_size: int = 16
    learning_rate: float = 2e-5
    num_epochs: int = 3
    device: str = "cpu"
    
    # Clause types to classify
    clause_labels: Dict[str, int] = None
    
    def __post_init__(self):
        if self.clause_labels is None:
            self.clause_labels = {
                "PAYMENT": 0,
                "TERMINATION": 1,
                "CONFIDENTIALITY": 2,
                "LIABILITY": 3,
                "INDEMNIFICATION": 4,
                "WARRANTY": 5,
                "ASSIGNMENT": 6,
                "DISPUTE": 7,
                "OTHER": 8,
            }


@dataclass
class PreprocessConfig:
    """Configuration for text preprocessing."""
    lowercase: bool = False
    remove_special_chars: bool = False
    remove_extra_whitespace: bool = True
    normalize_text: bool = True
    remove_stop_words: bool = False


@dataclass
class PipelineConfig:
    """Configuration for the inference pipeline."""
    ocr_config: OCRConfig = None
    ner_config: NERConfig = None
    classifier_config: ClassifierConfig = None
    preprocess_config: PreprocessConfig = None
    
    def __post_init__(self):
        if self.ocr_config is None:
            self.ocr_config = OCRConfig()
        if self.ner_config is None:
            self.ner_config = NERConfig()
        if self.classifier_config is None:
            self.classifier_config = ClassifierConfig()
        if self.preprocess_config is None:
            self.preprocess_config = PreprocessConfig()


@dataclass
class APIConfig:
    """Configuration for FastAPI server."""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    workers: int = 4
    reload: bool = True


# Default configuration instances
DEFAULT_OCR_CONFIG = OCRConfig()
DEFAULT_NER_CONFIG = NERConfig()
DEFAULT_CLASSIFIER_CONFIG = ClassifierConfig()
DEFAULT_PREPROCESS_CONFIG = PreprocessConfig()
DEFAULT_PIPELINE_CONFIG = PipelineConfig()
DEFAULT_API_CONFIG = APIConfig()


def get_config() -> PipelineConfig:
    """Get the default pipeline configuration."""
    return DEFAULT_PIPELINE_CONFIG


def create_required_dirs() -> None:
    """Create required directories if they don't exist."""
    dirs_to_create = [
        DATA_DIR,
        RAW_DATA_DIR,
        PROCESSED_DATA_DIR,
        MODELS_DIR,
        NER_MODEL_DIR,
        CLAUSE_CLASSIFIER_DIR,
        LOGS_DIR,
    ]
    
    for dir_path in dirs_to_create:
        dir_path.mkdir(parents=True, exist_ok=True)
