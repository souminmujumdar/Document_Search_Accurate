#!/usr/bin/env python3
"""
Enhanced PDF Search with OCR Support
Searches both digital text and text extracted from images using OCR
"""

# Fix Windows console encoding for emoji support
import sys
import os
if sys.platform == 'win32':
    # Set UTF-8 encoding for Windows console
    if sys.stdout.encoding != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')
    if sys.stderr.encoding != 'utf-8':
        sys.stderr.reconfigure(encoding='utf-8')
    # Enable ANSI escape sequences on Windows
    os.system('')

import re
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
import argparse

# PDF handling
from pypdf import PdfReader
import fitz  # PyMuPDF

# OCR
import pytesseract
from PIL import Image
import io

# Configure Tesseract path for Windows
if sys.platform == 'win32':
    # Try to find Tesseract in common locations
    tesseract_paths = [
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
    ]
    for path in tesseract_paths:
        if Path(path).exists():
            pytesseract.pytesseract.tesseract_cmd = path
            break


class EnhancedPDFSearcher:
    """PDF search with OCR support for images and scanned documents"""
    
    def __init__(self, pdf_path: str, enable_ocr: bool = True):
        self.pdf_path = pdf_path
        self.enable_ocr = enable_ocr
        
        # Storage
        self.digital_text = {}      # page_num -> digital text
        self.ocr_text = {}          # page_num -> OCR text
        self.image_metadata = {}    # page_num -> list of image info
        self.search_index = {}      # word -> [(page, source, pos)]
        
        # Stats
        self.stats = {
            'total_pages': 0,
            'pages_with_digital_text': 0,
            'pages_with_images': 0,
            'total_images_processed': 0,
            'ocr_time': 0,
            'extraction_time': 0
        }
    
    def extract_all_content(self, show_progress: bool = True):
        """Extract both digital text and OCR text from images"""
        start_time = time.time()
        
        print(f"📖 Reading PDF: {Path(self.pdf_path).name}")
        
        # Get total pages
        reader = PdfReader(self.pdf_path)
        self.stats['total_pages'] = len(reader.pages)
        print(f"   Total pages: {self.stats['total_pages']}")
        
        # Step 1: Extract digital text
        print("   Extracting text...")
        self._extract_digital_text(reader, show_progress)
        
        # Step 2: Extract and OCR images
        if self.enable_ocr:
            print("   Extracting and OCR processing images...")
            self._extract_and_ocr_images(show_progress)
        
        # Step 3: Build search index
        self._build_unified_index()
        
        self.stats['extraction_time'] = time.time() - start_time
        print(f"✅ Extraction complete in {self.stats['extraction_time']:.2f}s")
    
    def _extract_digital_text(self, reader: PdfReader, show_progress: bool):
        """Extract digitally embedded text"""
        progress_interval = max(1, len(reader.pages) // 5)
        
        for page_num, page in enumerate(reader.pages, 1):
            text = page.extract_text()
            
            if text and text.strip():
                self.digital_text[page_num] = text
                self.stats['pages_with_digital_text'] += 1
            
            if show_progress and page_num % progress_interval == 0:
                print(f"   Progress: {page_num}/{len(reader.pages)} pages")
        
        print(f"✅ Digital text extracted from {self.stats['pages_with_digital_text']} pages")
    
    def _extract_and_ocr_images(self, show_progress: bool):
        """Extract images and perform OCR"""
        print("🖼️  Scanning for images...")
        
        ocr_start = time.time()
        doc = fitz.open(self.pdf_path)
        
        pages_with_images = []
        for page_num in range(len(doc)):
            if doc[page_num].get_images(full=True):
                pages_with_images.append(page_num)
        
        if not pages_with_images:
            print("   No images found in PDF")
            doc.close()
            return
        
        print(f"   Found images on {len(pages_with_images)} pages")
        print("   Performing OCR (this may take a while)...")
        
        progress_interval = max(1, len(pages_with_images) // 5)
        
        for idx, page_num in enumerate(pages_with_images, 1):
            page = doc[page_num]
            image_list = page.get_images(full=True)
            
            page_ocr_texts = []
            page_image_info = []
            
            for img_index, img in enumerate(image_list):
                try:
                    # Extract image
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]
                    
                    # Convert to PIL Image
                    pil_image = Image.open(io.BytesIO(image_bytes))
                    
                    # Skip very small images (likely icons/logos)
                    if pil_image.size[0] < 100 or pil_image.size[1] < 100:
                        continue
                    
                    # Perform OCR
                    ocr_text = self._perform_ocr(pil_image)
                    
                    if ocr_text and ocr_text.strip():
                        page_ocr_texts.append(ocr_text)
                        page_image_info.append({
                            'image_index': img_index,
                            'text_length': len(ocr_text),
                            'size': pil_image.size,
                            'format': base_image.get("ext", "unknown")
                        })
                        self.stats['total_images_processed'] += 1
                
                except Exception as e:
                    print(f"   ⚠️  Error processing image on page {page_num + 1}: {e}")
                    continue
            
            # Store results for this page
            if page_ocr_texts:
                self.ocr_text[page_num + 1] = "\n\n".join(page_ocr_texts)
                self.image_metadata[page_num + 1] = page_image_info
                self.stats['pages_with_images'] += 1
            
            if show_progress and idx % progress_interval == 0:
                print(f"   OCR Progress: {idx}/{len(pages_with_images)} pages")
        
        doc.close()
        self.stats['ocr_time'] = time.time() - ocr_start
        
        print(f"✅ OCR completed: {self.stats['total_images_processed']} images processed")
        print(f"   Time: {self.stats['ocr_time']:.2f}s")
    
    def _perform_ocr(self, image: Image.Image) -> str:
        """Perform OCR on a single image using Tesseract"""
        try:
            # Use PSM 6 (uniform block of text) for best results
            # PSM modes: https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html
            text = pytesseract.image_to_string(
                image,
                config='--psm 6'  # Assume uniform block of text
            )
            return text.strip()
        
        except Exception as e:
            print(f"   ⚠️  OCR error: {e}")
            return ""
    
    def _build_unified_index(self):
        """Build search index from both digital and OCR text"""
        print("🔨 Building search index...")
        
        # Index digital text
        for page_num, text in self.digital_text.items():
            self._index_text(page_num, text, 'digital')
        
        # Index OCR text
        for page_num, text in self.ocr_text.items():
            self._index_text(page_num, text, 'ocr')
        
        print(f"✅ Index built: {len(self.search_index):,} unique words")
    
    def _index_text(self, page_num: int, text: str, source_type: str):
        """Add text to inverted index"""
        words = re.findall(r'\b\w+\b', text.lower())
        
        for pos, word in enumerate(words):
            if word not in self.search_index:
                self.search_index[word] = []
            
            self.search_index[word].append({
                'page': page_num,
                'source': source_type,
                'position': pos
            })
    
    def search(self, keyword: str, case_sensitive: bool = False, 
               whole_word: bool = False) -> List[Dict]:
        """
        Search for keyword in both digital and OCR text
        
        Returns list of matches with metadata
        """
        print(f"\n🔍 Searching for: '{keyword}'")
        print(f"   Case sensitive: {case_sensitive}")
        print(f"   Whole word only: {whole_word}")
        
        start_time = time.time()
        results = []
        
        # Get candidate pages from index
        search_key = keyword.lower()
        candidate_pages = set()
        
        if not whole_word and search_key in self.search_index:
            for entry in self.search_index[search_key]:
                candidate_pages.add((entry['page'], entry['source']))
        else:
            # Need to check all pages for whole word or partial matches
            all_pages = set()
            all_pages.update((p, 'digital') for p in self.digital_text.keys())
            all_pages.update((p, 'ocr') for p in self.ocr_text.keys())
            candidate_pages = all_pages
        
        print(f"🎯 Index lookup: checking {len(candidate_pages)} page-source combinations")
        
        # Search in digital text
        digital_pages = {p for p, s in candidate_pages if s == 'digital'}
        for page_num in digital_pages:
            if page_num in self.digital_text:
                matches = self._find_matches(
                    self.digital_text[page_num],
                    keyword,
                    case_sensitive,
                    whole_word
                )
                for match in matches:
                    results.append({
                        'page': page_num,
                        'source': 'digital',
                        'match': match['text'],
                        'context': match['context'],
                        'line': match['line']
                    })
        
        # Search in OCR text
        ocr_pages = {p for p, s in candidate_pages if s == 'ocr'}
        for page_num in ocr_pages:
            if page_num in self.ocr_text:
                matches = self._find_matches(
                    self.ocr_text[page_num],
                    keyword,
                    case_sensitive,
                    whole_word
                )
                for match in matches:
                    results.append({
                        'page': page_num,
                        'source': 'ocr',
                        'match': match['text'],
                        'context': match['context'],
                        'line': match['line'],
                        'image_info': self.image_metadata.get(page_num, [])
                    })
        
        # Sort by page number
        results.sort(key=lambda x: x['page'])
        
        search_time = time.time() - start_time
        print(f"⚡ Search completed in {search_time:.3f} seconds")
        if results and search_time > 0:
            print(f"   Speed: {len(results)/search_time:.0f} matches/second")
        
        return results
    
    def _find_matches(self, text: str, keyword: str,
                     case_sensitive: bool, whole_word: bool) -> List[Dict]:
        """Find all matches of keyword in text"""
        if not case_sensitive:
            pattern = keyword
            flags = re.IGNORECASE
        else:
            pattern = keyword
            flags = 0
        
        if whole_word:
            pattern = r'\b' + re.escape(pattern) + r'\b'
        else:
            pattern = re.escape(pattern)
        
        matches = []
        lines = text.split('\n')
        
        for line_num, line in enumerate(lines, 1):
            for match in re.finditer(pattern, line, flags):
                # Extract context (50 chars before and after)
                context_start = max(0, match.start() - 50)
                context_end = min(len(line), match.end() + 50)
                context = line[context_start:context_end].strip()
                
                if context_start > 0:
                    context = '...' + context
                if context_end < len(line):
                    context = context + '...'
                
                matches.append({
                    'text': match.group(),
                    'context': context,
                    'line': line_num
                })
        
        return matches
    
    def display_results(self, results: List[Dict]):
        """Display search results with formatting"""
        print("\n" + "=" * 80)
        print("SEARCH RESULTS")
        print("=" * 80)
        
        if not results:
            print("\n❌ No matches found")
            return
        
        # Summary statistics
        digital_count = sum(1 for r in results if r['source'] == 'digital')
        ocr_count = sum(1 for r in results if r['source'] == 'ocr')
        pages = sorted(set(r['page'] for r in results))
        
        print(f"\nTotal matches: {len(results)}")
        print(f"  📄 Digital text: {digital_count}")
        print(f"  🖼️  OCR (images): {ocr_count}")
        print(f"\nPages with matches: {len(pages)}")
        print(f"Page numbers: {pages}")
        
        # Matches per page
        from collections import Counter
        page_counts = Counter(r['page'] for r in results)
        print(f"\nMatches per page:")
        for page, count in sorted(page_counts.items()):
            print(f"  Page {page}: {count} match(es)")
        
        # Detailed matches
        print("\n" + "-" * 80)
        print(f"DETAILED MATCHES (showing first {min(10, len(results))}):")
        print("-" * 80)
        
        for idx, result in enumerate(results[:10], 1):
            source_icon = "📄" if result['source'] == 'digital' else "🖼️"
            source_name = "Digital Text" if result['source'] == 'digital' else "OCR from Image"
            
            print(f"\n#{idx}. {source_icon} Page {result['page']}, Line ~{result['line']}")
            print(f"   Source: {source_name}")
            print(f"   Match: \"{result['match']}\"")
            print(f"   Context: {result['context']}")
            
            if result['source'] == 'ocr':
                print(f"   📷 Extracted from image via OCR")
        
        if len(results) > 10:
            print(f"\n... and {len(results) - 10} more matches")
        
        print("\n" + "=" * 80)
    
    def display_stats(self):
        """Display document statistics"""
        print("\n" + "=" * 80)
        print("DOCUMENT STATISTICS")
        print("=" * 80)
        
        print(f"\nTotal pages: {self.stats['total_pages']}")
        print(f"Pages with digital text: {self.stats['pages_with_digital_text']}")
        print(f"Pages with images (OCR): {self.stats['pages_with_images']}")
        print(f"Total images processed: {self.stats['total_images_processed']}")
        
        print(f"\nProcessing time:")
        print(f"  Total extraction: {self.stats['extraction_time']:.2f}s")
        if self.stats['ocr_time'] > 0:
            print(f"  OCR processing: {self.stats['ocr_time']:.2f}s")
        
        print(f"\nSearch index:")
        print(f"  Unique words: {len(self.search_index):,}")
        
        print("=" * 80)


def main():
    parser = argparse.ArgumentParser(
        description='Search PDF with OCR support for images',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s document.pdf "motor"
  %(prog)s document.pdf "valve" --case-sensitive
  %(prog)s document.pdf "seal" --whole-word --export results.json
  %(prog)s document.pdf "pump" --no-ocr --stats
        """
    )
    
    parser.add_argument('pdf_path', help='Path to PDF file')
    parser.add_argument('keyword', help='Keyword to search')
    parser.add_argument('--case-sensitive', action='store_true',
                       help='Perform case-sensitive search')
    parser.add_argument('--whole-word', action='store_true',
                       help='Match whole words only')
    parser.add_argument('--no-ocr', action='store_true',
                       help='Disable OCR (faster, but skips images)')
    parser.add_argument('--export', metavar='FILE',
                       help='Export results to JSON file')
    parser.add_argument('--stats', action='store_true',
                       help='Show document statistics')
    
    args = parser.parse_args()
    
    # Check file exists
    if not Path(args.pdf_path).exists():
        print(f"❌ Error: File not found: {args.pdf_path}")
        return 1
    
    # Create searcher
    searcher = EnhancedPDFSearcher(
        args.pdf_path,
        enable_ocr=not args.no_ocr
    )
    
    # Extract content
    try:
        searcher.extract_all_content()
    except Exception as e:
        print(f"❌ Error during extraction: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    # Search
    try:
        results = searcher.search(
            args.keyword,
            case_sensitive=args.case_sensitive,
            whole_word=args.whole_word
        )
    except Exception as e:
        print(f"❌ Error during search: {e}")
        return 1
    
    # Display results
    searcher.display_results(results)
    
    # Show stats if requested
    if args.stats:
        searcher.display_stats()
    
    # Export if requested
    if args.export:
        try:
            with open(args.export, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"\n💾 Results exported to {args.export}")
        except Exception as e:
            print(f"❌ Error exporting results: {e}")
            return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
