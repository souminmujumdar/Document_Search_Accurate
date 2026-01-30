#!/usr/bin/env python3
"""
PDF Keyword Search Tool (using pypdf)
--------------------------------------
Classic keyword search in PDFs - FASTER and MORE ACCURATE than LLM-based search!

Features:
- Exact keyword matching (100% accurate for text in PDFs)
- Pre-indexed search for performance  
- Context display around matches
- Page-level navigation
- Export results

Usage:
    python pdf_search_pypdf.py <pdf_file> <keyword>
    
Examples:
    python pdf_search_pypdf.py manual.pdf "motor"
    python pdf_search_pypdf.py manual.pdf "valve" --export
"""

import sys
import re
from typing import List, Dict
from pathlib import Path
import time

try:
    from pypdf import PdfReader
except ImportError:
    print("Error: pypdf not installed")
    print("Install with: pip install pypdf")
    sys.exit(1)


class PDFSearcher:
    """High-performance PDF keyword searcher using pypdf"""
    
    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.reader = PdfReader(pdf_path)
        self.pages_text = []
        self.search_index = {}
        self.total_pages = len(self.reader.pages)
        self._extract_all_text()
        self._build_index()
    
    def _extract_all_text(self):
        """Extract text from all pages"""
        print(f"📖 Reading PDF: {Path(self.pdf_path).name}")
        print(f"   Total pages: {self.total_pages}")
        print(f"   Extracting text...")
        
        for page_num, page in enumerate(self.reader.pages):
            text = page.extract_text()
            self.pages_text.append(text)
            
            if (page_num + 1) % 20 == 0:
                print(f"   Progress: {page_num + 1}/{self.total_pages} pages")
        
        print(f"✅ Text extraction complete")
    
    def _build_index(self):
        """Build inverted index for fast searching"""
        print("🔨 Building search index...")
        
        for page_num, text in enumerate(self.pages_text):
            # Split into words
            words = re.findall(r'\b\w+\b', text.lower())
            
            for word in words:
                if word not in self.search_index:
                    self.search_index[word] = set()
                self.search_index[word].add(page_num)
        
        print(f"✅ Index built: {len(self.search_index)} unique words indexed")
    
    def search(self, keyword: str, case_sensitive: bool = False, 
               whole_word: bool = False) -> List[Dict]:
        """
        Search for keyword in all pages.
        
        Args:
            keyword: Search term
            case_sensitive: Whether to match case
            whole_word: Whether to match whole words only
            
        Returns:
            List of matches with page, context, and position
        """
        results = []
        search_term = keyword if case_sensitive else keyword.lower()
        
        # Quick lookup using index (only for case-insensitive, whole word searches)
        if not case_sensitive and whole_word:
            clean_keyword = re.sub(r'\W+', '', search_term)
            if clean_keyword in self.search_index:
                candidate_pages = sorted(self.search_index[clean_keyword])
                print(f"🎯 Index lookup: checking {len(candidate_pages)} pages")
            else:
                print(f"❌ Index lookup: '{keyword}' not found in index")
                return []
        else:
            candidate_pages = range(self.total_pages)
        
        # Search in candidate pages
        for page_num in candidate_pages:
            text = self.pages_text[page_num]
            search_text = text if case_sensitive else text.lower()
            
            # Build regex pattern
            if whole_word:
                pattern = r'\b' + re.escape(search_term) + r'\b'
            else:
                pattern = re.escape(search_term)
            
            # Find all matches
            matches = list(re.finditer(pattern, search_text, 
                                      flags=0 if case_sensitive else re.IGNORECASE))
            
            for match in matches:
                start = match.start()
                end = match.end()
                
                # Get context (150 characters before and after)
                context_start = max(0, start - 150)
                context_end = min(len(text), end + 150)
                
                # Extract context from original text (preserves case)
                context = text[context_start:context_end]
                
                # Clean up context (remove excessive whitespace)
                context = ' '.join(context.split())
                
                # Get matched text
                matched_text = text[start:end]
                
                results.append({
                    'page': page_num + 1,  # 1-indexed for display
                    'context': context,
                    'position': start,
                    'match_text': matched_text,
                    'line_num': text[:start].count('\n') + 1
                })
        
        return results
    
    def get_page_text(self, page_num: int) -> str:
        """Get full text of a specific page (1-indexed)"""
        if 1 <= page_num <= self.total_pages:
            return self.pages_text[page_num - 1]
        return ""
    
    def export_results(self, keyword: str, results: List[Dict], 
                      output_path: str = None):
        """Export search results to a text file"""
        if output_path is None:
            output_path = f"{Path(self.pdf_path).stem}_search_{keyword}.txt"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            # Header
            f.write("=" * 80 + "\n")
            f.write(f"PDF Search Results\n")
            f.write("=" * 80 + "\n\n")
            f.write(f"Document: {Path(self.pdf_path).name}\n")
            f.write(f"Search term: '{keyword}'\n")
            f.write(f"Total matches: {len(results)}\n")
            f.write(f"Pages with matches: {len(set(r['page'] for r in results))}\n")
            f.write("\n" + "=" * 80 + "\n\n")
            
            # Results by page
            current_page = None
            for idx, result in enumerate(results, 1):
                if result['page'] != current_page:
                    current_page = result['page']
                    f.write(f"\n{'─' * 80}\n")
                    f.write(f"PAGE {current_page}\n")
                    f.write(f"{'─' * 80}\n\n")
                
                f.write(f"Match #{idx} (Line ~{result['line_num']}, Position {result['position']})\n")
                f.write(f"Matched: \"{result['match_text']}\"\n")
                f.write(f"Context: ...{result['context']}...\n\n")
        
        print(f"✅ Results exported to: {output_path}")
        return output_path
    
    def get_statistics(self) -> Dict:
        """Get document statistics"""
        total_chars = sum(len(text) for text in self.pages_text)
        total_words = sum(len(text.split()) for text in self.pages_text)
        
        return {
            'total_pages': self.total_pages,
            'total_characters': total_chars,
            'total_words': total_words,
            'unique_words': len(self.search_index),
            'avg_words_per_page': total_words // self.total_pages if self.total_pages > 0 else 0
        }


def print_results_summary(keyword: str, results: List[Dict], stats: Dict = None):
    """Print a formatted summary of search results"""
    print(f"\n{'=' * 80}")
    print(f"SEARCH RESULTS")
    print(f"{'=' * 80}\n")
    
    print(f"Search term: '{keyword}'")
    print(f"Total matches: {len(results)}")
    
    if results:
        # Group by page
        pages_with_matches = {}
        for result in results:
            page = result['page']
            if page not in pages_with_matches:
                pages_with_matches[page] = []
            pages_with_matches[page].append(result)
        
        print(f"Pages with matches: {len(pages_with_matches)}")
        print(f"Page numbers: {sorted(pages_with_matches.keys())}\n")
        
        # Show breakdown
        print(f"Matches per page:")
        for page in sorted(pages_with_matches.keys())[:10]:  # Show first 10
            count = len(pages_with_matches[page])
            print(f"  Page {page}: {count} match(es)")
        
        if len(pages_with_matches) > 10:
            print(f"  ... and {len(pages_with_matches) - 10} more pages")
        
        # Show first few matches
        print(f"\n{'-' * 80}")
        print(f"SAMPLE MATCHES (first 5):")
        print(f"{'-' * 80}\n")
        
        for idx, result in enumerate(results[:5], 1):
            print(f"#{idx}. Page {result['page']}, Line ~{result['line_num']}")
            print(f"   Match: \"{result['match_text']}\"")
            
            # Truncate context if too long
            context = result['context']
            if len(context) > 120:
                context = context[:120] + "..."
            print(f"   Context: ...{context}...")
            print()
        
        if len(results) > 5:
            print(f"... and {len(results) - 5} more matches\n")
    
    if stats:
        print(f"\n{'-' * 80}")
        print(f"DOCUMENT STATISTICS:")
        print(f"{'-' * 80}")
        print(f"Total pages: {stats['total_pages']}")
        print(f"Total words: {stats['total_words']:,}")
        print(f"Unique words: {stats['unique_words']:,}")
        print(f"Average words/page: {stats['avg_words_per_page']}")
    
    print(f"\n{'=' * 80}\n")


def main():
    """Main entry point"""
    if len(sys.argv) < 3:
        print(__doc__)
        print("\nOptions:")
        print("  --case-sensitive    Enable case-sensitive search")
        print("  --whole-word        Match whole words only")
        print("  --export [FILE]     Export results to text file")
        print("  --stats             Show document statistics")
        print("\nExamples:")
        print('  python pdf_search_pypdf.py manual.pdf "motor"')
        print('  python pdf_search_pypdf.py manual.pdf "Motor" --case-sensitive')
        print('  python pdf_search_pypdf.py manual.pdf "valve" --export results.txt')
        print('  python pdf_search_pypdf.py manual.pdf "seal" --whole-word --stats')
        sys.exit(1)
    
    pdf_file = sys.argv[1]
    keyword = sys.argv[2]
    
    # Parse options
    case_sensitive = '--case-sensitive' in sys.argv
    whole_word = '--whole-word' in sys.argv
    show_stats = '--stats' in sys.argv
    
    export_file = None
    if '--export' in sys.argv:
        idx = sys.argv.index('--export')
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith('--'):
            export_file = sys.argv[idx + 1]
        else:
            export_file = True  # Use default filename
    
    # Check if file exists
    if not Path(pdf_file).exists():
        print(f"❌ Error: File not found: {pdf_file}")
        sys.exit(1)
    
    try:
        # Initialize searcher
        print(f"\n🔍 PDF KEYWORD SEARCH TOOL\n")
        print(f"Using classic text extraction + regex search")
        print(f"(Much faster and more accurate than LLM-based search!)\n")
        
        searcher = PDFSearcher(pdf_file)
        
        # Perform search
        print(f"\n🔎 Searching for: '{keyword}'")
        print(f"   Case sensitive: {case_sensitive}")
        print(f"   Whole word only: {whole_word}\n")
        
        start_time = time.time()
        results = searcher.search(keyword, 
                                 case_sensitive=case_sensitive,
                                 whole_word=whole_word)
        search_time = time.time() - start_time
        
        # Get statistics if requested
        stats = searcher.get_statistics() if show_stats else None
        
        # Display results
        print(f"⚡ Search completed in {search_time:.3f} seconds")
        if results and search_time > 0:
            print(f"   Speed: {len(results)/search_time:.0f} matches/second")
        
        print_results_summary(keyword, results, stats)
        
        # Export if requested
        if export_file and results:
            if export_file is True:
                export_file = None  # Use default
            searcher.export_results(keyword, results, export_file)
        
        # Return appropriate exit code
        sys.exit(0 if results else 1)
        
    except KeyboardInterrupt:
        print(f"\n\n⚠️  Search interrupted by user")
        sys.exit(130)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
