# Installation Guide - PDF Search with OCR

## Quick Start

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Install Tesseract OCR (System Dependency)

**Ubuntu/Debian:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr
sudo apt-get install libtesseract-dev
```

**macOS:**
```bash
brew install tesseract
```

**Windows:**
1. Download installer from: https://github.com/UB-Mannheim/tesseract/wiki
2. Run installer (recommended path: `C:\Program Files\Tesseract-OCR`)
3. Add Tesseract to PATH:
   - Search "Environment Variables" in Windows
   - Edit "Path" variable
   - Add: `C:\Program Files\Tesseract-OCR`

**Verify installation:**
```bash
tesseract --version
```

### 3. Additional Language Support (Optional)

If you need OCR in languages other than English:

**Ubuntu/Debian:**
```bash
# Spanish
sudo apt-get install tesseract-ocr-spa

# French
sudo apt-get install tesseract-ocr-fra

# German
sudo apt-get install tesseract-ocr-deu

# List available languages
tesseract --list-langs
```

**macOS:**
```bash
# Languages are included with tesseract installation
tesseract --list-langs
```

**Windows:**
- Download language files from: https://github.com/tesseract-ocr/tessdata
- Place .traineddata files in: `C:\Program Files\Tesseract-OCR\tessdata`

## Usage

### Command Line Tool

**Basic search:**
```bash
python pdf_search_with_ocr.py document.pdf "motor"
```

**Advanced options:**
```bash
# Case-sensitive search
python pdf_search_with_ocr.py document.pdf "Motor" --case-sensitive

# Whole word matching
python pdf_search_with_ocr.py document.pdf "seal" --whole-word

# Disable OCR (faster, only searches digital text)
python pdf_search_with_ocr.py document.pdf "valve" --no-ocr

# Export results to JSON
python pdf_search_with_ocr.py document.pdf "pump" --export results.json

# Show document statistics
python pdf_search_with_ocr.py document.pdf "motor" --stats
```

### Web Interface (Streamlit)

```bash
streamlit run pdf_viewer_app_with_ocr.py
```

Then open your browser to: `http://localhost:8501`

## Troubleshooting

### Issue: "pytesseract.pytesseract.TesseractNotFoundError"

**Solution:**
- Make sure Tesseract is installed (see step 2)
- Verify it's in your PATH: `tesseract --version`

**Windows specific:**
If Tesseract is installed but not found, add this to your Python code:
```python
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### Issue: OCR is very slow

**Solutions:**
1. **Use --no-ocr flag** for digital-only PDFs (100x faster)
2. **Process smaller documents** first to test
3. **Check image size** - very large images slow down OCR
4. **GPU acceleration** - Consider using EasyOCR with GPU for better performance

### Issue: OCR accuracy is poor

**Solutions:**
1. **Check image quality** - Low resolution images give poor results
2. **Preprocessing** - Consider image enhancement:
   ```python
   from PIL import ImageEnhance
   
   # Increase contrast
   enhancer = ImageEnhance.Contrast(image)
   image = enhancer.enhance(2.0)
   ```
3. **Try different PSM modes** - Edit `_perform_ocr()` method:
   ```python
   # Try different page segmentation modes
   text = pytesseract.image_to_string(image, config='--psm 3')  # Auto
   text = pytesseract.image_to_string(image, config='--psm 6')  # Uniform block
   ```

### Issue: Out of memory with large PDFs

**Solutions:**
1. **Process pages in batches**
2. **Reduce image resolution** before OCR
3. **Use streaming** instead of loading entire PDF

### Issue: "ModuleNotFoundError: No module named 'fitz'"

**Solution:**
```bash
pip install PyMuPDF
```

## Performance Optimization

### 1. Enable Caching (for repeated searches)

Add caching to avoid re-processing:
```python
import pickle

# Save processed data
with open('document.ocr_cache', 'wb') as f:
    pickle.dump({
        'digital_text': searcher.digital_text,
        'ocr_text': searcher.ocr_text,
        'image_metadata': searcher.image_metadata
    }, f)

# Load from cache
with open('document.ocr_cache', 'rb') as f:
    cache = pickle.load(f)
    searcher.digital_text = cache['digital_text']
    searcher.ocr_text = cache['ocr_text']
    searcher.image_metadata = cache['image_metadata']
```

### 2. Parallel Processing

For multiple PDFs:
```python
from concurrent.futures import ProcessPoolExecutor

def process_pdf(pdf_path):
    searcher = EnhancedPDFSearcher(pdf_path)
    searcher.extract_all_content()
    return searcher

with ProcessPoolExecutor(max_workers=4) as executor:
    searchers = list(executor.map(process_pdf, pdf_files))
```

### 3. GPU Acceleration (Advanced)

For better OCR performance, use EasyOCR with GPU:

```bash
pip install easyocr
```

```python
import easyocr

# Initialize reader (once)
reader = easyocr.Reader(['en'], gpu=True)

def _perform_ocr(self, image):
    result = reader.readtext(image)
    text = '\n'.join([detection[1] for detection in result])
    return text
```

## Testing

Test your installation:

```bash
# Create a simple test PDF with text and an image
python test_installation.py
```

Expected output:
```
✅ pypdf installed
✅ PyMuPDF (fitz) installed
✅ Tesseract installed
✅ pytesseract installed
✅ Pillow installed
✅ All dependencies OK!
```

## Next Steps

1. **Try the command-line tool** with a simple PDF
2. **Launch the web interface** to see the full UI
3. **Test with different types of PDFs**:
   - Digital-only PDF
   - Scanned PDF
   - Mixed content PDF
4. **Optimize settings** for your specific use case

## Support

If you encounter issues:

1. Check the error message carefully
2. Verify all dependencies are installed
3. Test with a small, simple PDF first
4. Check Tesseract version: `tesseract --version` (4.0+ recommended)
5. Ensure enough disk space and memory

## Additional Resources

- Tesseract Documentation: https://tesseract-ocr.github.io/
- PyMuPDF Documentation: https://pymupdf.readthedocs.io/
- Streamlit Documentation: https://docs.streamlit.io/
