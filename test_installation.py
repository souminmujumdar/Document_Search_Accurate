#!/usr/bin/env python3
"""
Test Installation Script
Verifies all dependencies for PDF Search with OCR are correctly installed
"""

import sys


def test_python_packages():
    """Test if all required Python packages are installed"""
    print("Testing Python packages...")
    
    packages = {
        'pypdf': 'pypdf',
        'fitz': 'PyMuPDF',
        'pytesseract': 'pytesseract',
        'PIL': 'Pillow',
        'streamlit': 'streamlit',
        'numpy': 'numpy'
    }
    
    all_ok = True
    
    for import_name, package_name in packages.items():
        try:
            __import__(import_name)
            print(f"  ✅ {package_name} installed")
        except ImportError:
            print(f"  ❌ {package_name} NOT installed")
            print(f"     Install with: pip install {package_name}")
            all_ok = False
    
    return all_ok


def test_tesseract():
    """Test if Tesseract OCR is installed and accessible"""
    print("\nTesting Tesseract OCR...")
    
    try:
        import pytesseract
        from PIL import Image
        import numpy as np
        
        # Try to get Tesseract version
        try:
            version = pytesseract.get_tesseract_version()
            print(f"  ✅ Tesseract installed (version {version})")
            
            # Test basic OCR functionality
            # Create a simple test image
            test_image = Image.new('RGB', (200, 50), color='white')
            
            # Try OCR on blank image (should not crash)
            try:
                pytesseract.image_to_string(test_image)
                print(f"  ✅ Tesseract OCR functional")
                
                # Check available languages
                try:
                    langs = pytesseract.get_languages()
                    print(f"  ✅ Available languages: {', '.join(langs)}")
                except:
                    print(f"  ⚠️  Could not get language list")
                
                return True
                
            except Exception as e:
                print(f"  ❌ Tesseract OCR test failed: {e}")
                return False
                
        except pytesseract.TesseractNotFoundError:
            print(f"  ❌ Tesseract NOT found in PATH")
            print(f"     Please install Tesseract OCR:")
            print(f"     - Ubuntu/Debian: sudo apt-get install tesseract-ocr")
            print(f"     - macOS: brew install tesseract")
            print(f"     - Windows: https://github.com/UB-Mannheim/tesseract/wiki")
            return False
            
    except ImportError as e:
        print(f"  ❌ Required package not installed: {e}")
        return False
    except Exception as e:
        print(f"  ❌ Unexpected error: {e}")
        return False


def test_pdf_processing():
    """Test basic PDF processing capabilities"""
    print("\nTesting PDF processing...")
    
    try:
        from pypdf import PdfReader
        import fitz
        from io import BytesIO
        
        # Create a minimal PDF for testing
        try:
            # Create a simple PDF with PyMuPDF
            doc = fitz.open()
            page = doc.new_page(width=595, height=842)  # A4 size
            page.insert_text((100, 100), "Test PDF", fontsize=12)
            
            # Save to bytes
            pdf_bytes = doc.tobytes()
            doc.close()
            
            # Try to read with pypdf
            reader = PdfReader(BytesIO(pdf_bytes))
            text = reader.pages[0].extract_text()
            
            if "Test" in text:
                print(f"  ✅ PDF text extraction working")
            else:
                print(f"  ⚠️  PDF text extraction may have issues")
            
            # Try image extraction with PyMuPDF
            doc = fitz.open(stream=pdf_bytes, filetype="pdf")
            page = doc[0]
            images = page.get_images(full=True)
            doc.close()
            
            print(f"  ✅ PDF image extraction working")
            
            return True
            
        except Exception as e:
            print(f"  ❌ PDF processing test failed: {e}")
            return False
            
    except ImportError as e:
        print(f"  ❌ Required package not installed: {e}")
        return False


def test_streamlit():
    """Test if Streamlit is properly installed"""
    print("\nTesting Streamlit...")
    
    try:
        import streamlit
        version = streamlit.__version__
        print(f"  ✅ Streamlit installed (version {version})")
        return True
    except ImportError:
        print(f"  ❌ Streamlit NOT installed")
        print(f"     Install with: pip install streamlit")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("PDF Search with OCR - Installation Test")
    print("=" * 60)
    print()
    
    results = []
    
    # Test Python packages
    results.append(("Python Packages", test_python_packages()))
    
    # Test Tesseract
    results.append(("Tesseract OCR", test_tesseract()))
    
    # Test PDF processing
    results.append(("PDF Processing", test_pdf_processing()))
    
    # Test Streamlit
    results.append(("Streamlit", test_streamlit()))
    
    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    
    all_passed = True
    for test_name, passed in results:
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{test_name:.<40} {status}")
        if not passed:
            all_passed = False
    
    print("=" * 60)
    
    if all_passed:
        print("\n🎉 All tests passed! You're ready to use PDF Search with OCR.")
        print("\nNext steps:")
        print("  1. Try command-line: python pdf_search_with_ocr.py document.pdf 'keyword'")
        print("  2. Try web app: streamlit run pdf_viewer_app_with_ocr.py")
        return 0
    else:
        print("\n⚠️  Some tests failed. Please install missing dependencies.")
        print("\nFor help, see INSTALLATION.md")
        return 1


if __name__ == "__main__":
    sys.exit(main())
