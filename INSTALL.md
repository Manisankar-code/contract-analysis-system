# Installation Guide

Complete installation instructions for the Contract Analysis System on different platforms.

## Prerequisites

- **Python**: 3.10 or higher
- **Git**: For cloning repository
- **Disk Space**: ~2GB for models and dependencies
- **RAM**: 4GB minimum (8GB+ recommended)
- **GPU** (optional): NVIDIA GPU with CUDA 11.8+ for acceleration

## Installation Steps

### Step 1: Install Tesseract OCR (Required)

This is required for OCR functionality. Choose your operating system:

#### Windows

1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run the installer (e.g., `tesseract-ocr-w64-setup-v5.x.exe`)
3. Default installation path is fine: `C:\Program Files\Tesseract-OCR`
4. Complete the installation

**Verify installation:**
```bash
tesseract --version
```

#### macOS

Using Homebrew (recommended):
```bash
brew install tesseract
```

Using MacPorts:
```bash
sudo port install tesseract
```

**Verify installation:**
```bash
tesseract --version
```

#### Linux (Ubuntu/Debian)

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng
```

**For other distributions:**
```bash
# Fedora/RHEL
sudo yum install -y tesseract

# Arch
sudo pacman -S tesseract
```

**Verify installation:**
```bash
tesseract --version
```

### Step 2: Clone Repository

```bash
git clone https://github.com/yourorg/contract-analysis-system.git
cd contract-analysis-system
```

### Step 3: Create Python Virtual Environment

#### Windows (Command Prompt)
```bash
python -m venv venv
venv\Scripts\activate
```

#### Windows (PowerShell)
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
```

#### macOS / Linux
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install Python Dependencies

```bash
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

**Optional: Install CUDA support for GPU acceleration**
```bash
# For CUDA 11.8
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For CUDA 12.1
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

### Step 5: Download Language Models (Optional)

Models are downloaded automatically on first use, but you can pre-download them:

```bash
python -c "
from transformers import AutoTokenizer, AutoModelForTokenClassification
import warnings
warnings.filterwarnings('ignore')

# Download NER model
print('Downloading NER model...')
AutoTokenizer.from_pretrained('bert-base-cased')
AutoModelForTokenClassification.from_pretrained('bert-base-cased')

# Download Classifier model
print('Downloading Classifier model...')
AutoTokenizer.from_pretrained('nlpaueb/legal-bert-base-uncased')
AutoModelForTokenClassification.from_pretrained('nlpaueb/legal-bert-base-uncased')

print('Models downloaded successfully!')
"
```

### Step 6: Verify Installation

Test that everything is working:

```bash
python main.py example
```

You should see analysis of sample contracts with extracted entities and classified clauses.

## Installation Variations

### Minimal Installation (CPU Only)

For machines without GPU or when GPU acceleration isn't needed:

```bash
# Install only essential packages
pip install torch
pip install transformers
pip install fastapi uvicorn
pip install streamlit
pip install pytesseract pdfplumber pillow
```

### Development Installation

For developers who want to contribute:

```bash
# Install with development dependencies
pip install -r requirements.txt
pip install -e ".[dev]"

# Setup pre-commit hooks
pre-commit install
```

### Docker Installation

No local installation needed! Just use Docker:

```bash
# Build and run with Docker Compose
docker-compose up

# Or build manually
docker build -t contract-analysis:latest .
docker run -p 8000:8000 -p 8501:8501 contract-analysis:latest
```

## Troubleshooting Installation

### Issue: "tesseract is not installed or it's not in your PATH"

**Solution**:
1. Verify Tesseract is installed: `tesseract --version`
2. Add to Python code:
```python
import pytesseract
pytesseract.pytesseract.pytesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### Issue: "No module named 'torch'"

**Solution**:
```bash
# Reinstall PyTorch
pip uninstall torch torchvision torchaudio
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
```

### Issue: "CUDA out of memory"

**Solution**: Use CPU instead
```python
from src.config import NERConfig
config.device = "cpu"
```

Or reduce batch size:
```python
config.ner_config.batch_size = 8
```

### Issue: "ModuleNotFoundError: No module named 'pdf2image'"

**Solution**:
```bash
# On Windows: Install Poppler
choco install poppler  # Using Chocolatey

# Or download from: https://github.com/oschwartz10612/poppler-windows/releases

# On macOS
brew install poppler

# On Linux
sudo apt-get install poppler-utils
```

### Issue: "Failed to establish a new connection" (when downloading models)

**Solution**: Models are cached. If download fails, manually download:
```bash
# Create cache directory
mkdir -p ~/.cache/huggingface/hub

# Set cache directory
export HF_HOME=~/.cache/huggingface
```

### Issue: "Permission denied" on Linux/macOS

**Solution**:
```bash
# Ensure script permissions
chmod +x main.py

# Or run with python
python main.py --help
```

## System-Specific Guides

### Ubuntu/Debian

```bash
# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install system dependencies
sudo apt-get install -y \
    python3.10 \
    python3-pip \
    python3-venv \
    tesseract-ocr \
    libpoppler-cpp-dev \
    build-essential

# Clone and setup
git clone <repo>
cd contract-analysis-system
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### macOS

```bash
# Using Homebrew
brew install python@3.10 tesseract poppler

# Setup
git clone <repo>
cd contract-analysis-system
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Windows (PowerShell)

```powershell
# Install Tesseract separately first (see Windows section above)

# Clone repository
git clone <repo>
cd contract-analysis-system

# Create virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
```

### AWS EC2 (Ubuntu)

```bash
# Launch Ubuntu 20.04 LTS instance
# Connect via SSH

# Update system
sudo apt-get update && sudo apt-get upgrade -y

# Install dependencies
sudo apt-get install -y python3.10 python3-pip python3-venv tesseract-ocr poppler-utils

# Clone and setup
git clone <repo>
cd contract-analysis-system
python3.10 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Run API server
python -m src.api.main --host 0.0.0.0 --port 8000
```

### Google Colab

```python
!pip install -r requirements.txt

# Run analysis
from src.pipeline.contract_pipeline import create_pipeline

pipeline = create_pipeline()
result = pipeline.analyze_text("Your contract text...")
```

## Post-Installation

### Configuration

1. Copy and customize environment file:
```bash
cp .env.template .env
# Edit .env with your settings
```

2. Initialize project:
```bash
python main.py setup
```

### First Run

```bash
# Analyze sample contract
python main.py analyze data/raw_contracts/sample_loan_agreement.txt

# Start web UI
streamlit run app/streamlit_app.py

# Or start API server
python -m src.api.main
```

### Testing

Run test suite:
```bash
pytest tests/ -v
```

Run specific test:
```bash
pytest tests/test_contract_analysis.py::TestPipeline::test_pipeline_creation -v
```

## Uninstallation

### Remove Virtual Environment

```bash
# Windows
rmdir /s venv

# macOS / Linux
rm -rf venv
```

### Remove Downloaded Models

```bash
# Linux / macOS
rm -rf ~/.cache/huggingface/

# Windows
rmdir /s %UserProfile%\.cache\huggingface
```

## Performance Optimization

### GPU Acceleration Setup

For significantly faster processing, set up GPU support:

1. **Install NVIDIA drivers and CUDA toolkit**
   - Visit: https://developer.nvidia.com/cuda-downloads

2. **Install PyTorch with CUDA support**
   ```bash
   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
   ```

3. **Use GPU in configuration**
   ```python
   from src.config import PipelineConfig, NERConfig
   
   config = PipelineConfig(
       ner_config=NERConfig(device="cuda"),
       classifier_config=ClassifierConfig(device="cuda")
   )
   ```

### Performance Tips

1. **Increase batch size** (if memory allows):
   ```python
   config.ner_config.batch_size = 64
   ```

2. **Use quantized models** for reduced memory:
   ```python
   # Replace with lighter models if available
   config.ner_config.model_name = "distilbert-base-cased"
   ```

3. **Pre-download models** before running in production

4. **Use Docker** for consistent performance across systems

## Getting Help

- Check [QUICKSTART.md](../QUICKSTART.md) for quick setup
- View [README.md](../README.md) for detailed documentation
- Check [Architecture docs](../docs/ARCHITECTURE.md) for system design
- Review [GitHub Issues](https://github.com/yourorg/contract-analysis-system/issues)

## System Requirements Matrix

| Feature | CPU | GPU | Memory | Disk |
|---------|-----|-----|--------|------|
| Text Analysis | ✓ | ✓ | 4GB | 2GB |
| PDF Analysis | ✓ | ✓ | 4GB | 2GB |
| Scanned PDFs | ✓ | ✓ | 4GB | 2GB |
| Batch Processing | - | ✓ | 8GB | 2GB |
| Real-time API | - | ✓ | 8GB | 2GB |
| Web UI | ✓ | ✓ | 4GB | 2GB |

---

**Last Updated**: January 2024
**Version**: 1.0.0
