"""
Setup configuration for Contract Analysis System
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read README
readme_file = Path(__file__).parent / "README.md"
long_description = readme_file.read_text(encoding="utf-8") if readme_file.exists() else ""

setup(
    name="contract-analysis-system",
    version="1.0.0",
    author="AI Engineering Team",
    author_email="support@contractanalysis.ai",
    description="AI-powered legal contract analysis using NLP and OCR",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourorg/contract-analysis-system",
    packages=find_packages(),
    python_requires=">=3.10",
    install_requires=[
        "torch>=2.0.0",
        "transformers>=4.30.0",
        "spacy>=3.5.0",
        "numpy>=1.24.0",
        "scikit-learn>=1.3.0",
        "pytesseract>=0.3.10",
        "easyocr>=1.6.0",
        "pdf2image>=1.16.0",
        "pdfplumber>=0.9.0",
        "Pillow>=10.0.0",
        "fastapi>=0.100.0",
        "uvicorn>=0.23.0",
        "pydantic>=2.0.0",
        "streamlit>=1.26.0",
        "pandas>=2.0.0",
        "plotly>=5.15.0",
        "python-multipart>=0.0.6",
        "python-dotenv>=1.0.0",
        "tqdm>=4.66.0",
    ],
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "black>=23.7.0",
            "flake8>=6.0.0",
            "mypy>=1.4.0",
            "pre-commit>=3.3.0",
        ],
        "gpu": [
            "torch[cuda11.8]>=2.0.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "contract-analysis=main:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "Intended Audience :: Legal Industry",
        "Intended Audience :: Financial and Insurance Industry",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
        "Topic :: Office/Business",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Operating System :: OS Independent",
    ],
    keywords="contract analysis NLP OCR legal documents extraction",
    project_urls={
        "Bug Reports": "https://github.com/yourorg/contract-analysis-system/issues",
        "Source": "https://github.com/yourorg/contract-analysis-system",
        "Documentation": "https://github.com/yourorg/contract-analysis-system",
    },
)
