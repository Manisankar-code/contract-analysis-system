# Quick Start Guide

Get up and running with the Contract Analysis System in 5 minutes!

## Option 1: Web Interface (Easiest)

### Windows / macOS / Linux

1. **Install Tesseract** (required for OCR)
   
   **Windows:**
   - Download from: https://github.com/UB-Mannheim/tesseract/wiki
   - Run installer (default location recommended)
   
   **macOS:**
   ```bash
   brew install tesseract
   ```
   
   **Linux:**
   ```bash
   sudo apt-get install tesseract-ocr
   ```

2. **Install Python requirements**
   ```bash
   cd contract-analysis-system
   pip install -r requirements.txt
   ```

3. **Launch web interface**
   ```bash
   streamlit run app/streamlit_app.py
   ```

4. **Open browser**
   - Visit `http://localhost:8501`
   - Upload a contract PDF or text file
   - See results instantly!

## Option 2: REST API

1. **Install requirements** (see Option 1, step 2)

2. **Start API server**
   ```bash
   python -m src.api.main
   ```

3. **API is ready at** `http://localhost:8000`

4. **Test with curl:**
   ```bash
   curl -X POST "http://localhost:8000/analyze" \
     -F "file=@your_contract.pdf"
   ```

5. **View API docs**
   - Interactive docs: `http://localhost:8000/docs`
   - Alternative docs: `http://localhost:8000/redoc`

## Option 3: Docker (No Installation)

1. **Install Docker** from https://docs.docker.com/get-docker/

2. **Run everything**
   ```bash
   docker-compose up
   ```

3. **Services available:**
   - Web UI: `http://localhost:8501`
   - API: `http://localhost:8000`
   - API Docs: `http://localhost:8000/docs`

## Option 4: Command Line

```bash
# Analyze a single contract
python main.py analyze path/to/contract.pdf --output results.json

# Run examples on sample contracts
python main.py example

# Setup project (download models)
python main.py setup
```

## Test with Sample Contracts

The system comes with sample contracts ready to analyze:

```bash
# Analyze sample loan agreement
python main.py analyze data/raw_contracts/sample_loan_agreement.txt

# Analyze sample service agreement
python main.py analyze data/raw_contracts/sample_service_agreement.txt
```

## Using as Python Library

```python
from src.pipeline.contract_pipeline import create_pipeline
from src.config import PipelineConfig

# Create pipeline
pipeline = create_pipeline()

# Analyze document
result = pipeline.analyze_document("contract.pdf")

# Print results
print(f"Found {len(result.entities)} entities")
print(f"Found {len(result.clauses)} clauses")

# Access specific entities
for entity in result.entities:
    print(f"{entity.entity_type}: {entity.text}")

# Export to JSON
import json
with open("results.json", "w") as f:
    json.dump(result.to_dict(), f, indent=2)
```

## Supported File Formats

✅ **PDF files** (digital or scanned)
✅ **Images** (PNG, JPG, JPEG, TIFF)
✅ **Text files** (.txt)

## Troubleshooting

### Issue: "pytesseract.TesseractNotFoundError"
**Solution:** Install Tesseract (see step 1 above)

### Issue: "ModuleNotFoundError: No module named 'torch'"
**Solution:** Run `pip install -r requirements.txt`

### Issue: "CUDA out of memory" (if using GPU)
**Solution:** Use CPU instead - models default to CPU

### Issue: "No text extracted from PDF"
**Solution:** 
- Check PDF is readable (not corrupted)
- For scanned PDFs, OCR is used automatically
- Use `--ocr` flag to force OCR processing

## What Can It Extract?

### Entities
- **Obligor/Debtor**: Party owing obligations
- **Lender/Creditor**: Party providing credit
- **Amount**: Contract value ($5M, €2.5M, etc.)
- **Interest Rate**: Percentage terms (5.2%, 8%, etc.)
- **Dates**: Effective dates, maturity dates, key dates
- **Governing Law**: Jurisdiction ("Delaware Law", "New York", etc.)

### Clauses
- **Payment**: Payment terms and schedules
- **Termination**: How contract can be ended
- **Confidentiality**: NDA and confidentiality terms
- **Liability**: Limitation of liability
- **Warranty**: Warranties and representations
- **Assignment**: Transfer of rights/obligations
- **Dispute Resolution**: How to resolve disputes

## Next Steps

1. **Analyze your contracts**
   - Try the web interface (easiest)
   - Use the API for automation
   - Use Python library for custom integration

2. **Fine-tune for your needs**
   - Adjust confidence thresholds
   - Train custom models with your data
   - Integrate with your workflows

3. **Deploy to production**
   - Use Docker Compose for easier deployment
   - Scale with multiple workers
   - Add SSL/TLS for security

## Examples

### JavaScript/Node.js
```javascript
const fetch = require('node-fetch');

const formData = new FormData();
formData.append('file', fs.createReadStream('contract.pdf'));

const response = await fetch('http://localhost:8000/analyze', {
  method: 'POST',
  body: formData
});

const result = await response.json();
console.log(result);
```

### Python
```python
import requests

files = {'file': open('contract.pdf', 'rb')}
response = requests.post('http://localhost:8000/analyze', files=files)
result = response.json()
print(result)
```

### Curl
```bash
curl -X POST \
  -F "file=@contract.pdf" \
  -F "entity_threshold=0.5" \
  http://localhost:8000/analyze | python -m json.tool
```

## Performance

On modern hardware:
- **Text analysis**: < 1 second
- **PDF (digital)**: 5-10 seconds
- **Scanned PDF**: 20-60 seconds (depending on page count)

## Support

- Check [README.md](README.md) for detailed documentation
- View API docs at `http://localhost:8000/docs`
- Check [Troubleshooting](#troubleshooting) section above

## Tips & Tricks

1. **Batch processing**: Use API with multiple workers for speed
2. **High confidence results**: Lower thresholds may catch more
3. **Custom entities**: Fine-tune models with your own data
4. **OCR accuracy**: Ensure scan quality (300+ DPI recommended)

---

**Ready to go?** Start with the web interface:
```bash
streamlit run app/streamlit_app.py
```

Then visit `http://localhost:8501` in your browser!
