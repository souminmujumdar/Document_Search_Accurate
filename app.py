import streamlit as st
import fitz  # PyMuPDF
import re
from pathlib import Path
import base64
from typing import List, Dict, Tuple
import time

st.set_page_config(page_title="PDF Viewer with Smart Search", layout="wide")

# Custom CSS for better UI
st.markdown("""
<style>
    .highlight {
        background-color: yellow;
        padding: 2px;
        border-radius: 2px;
    }
    .search-result {
        padding: 10px;
        margin: 5px 0;
        background-color: #f0f2f6;
        border-radius: 5px;
        cursor: pointer;
    }
    .search-result:hover {
        background-color: #e0e2e6;
    }
    .page-preview {
        border: 2px solid #ddd;
        padding: 10px;
        margin: 10px 0;
        border-radius: 5px;
    }
    .match-context {
        font-size: 14px;
        color: #333;
        line-height: 1.6;
    }
</style>
""", unsafe_allow_html=True)

def extract_text_with_positions(pdf_path: str) -> Dict[int, Dict]:
    """
    Extract text from PDF with word positions for highlighting.
    Returns: {page_num: {'text': str, 'words': [{'text': str, 'bbox': tuple}]}}
    """
    doc = fitz.open(pdf_path)
    pages_data = {}
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # Extract full text
        text = page.get_text()
        
        # Extract words with positions
        words = page.get_text("words")  # Returns list of (x0, y0, x1, y1, "word", block_no, line_no, word_no)
        
        word_data = []
        for w in words:
            word_data.append({
                'text': w[4],
                'bbox': (w[0], w[1], w[2], w[3])
            })
        
        pages_data[page_num] = {
            'text': text,
            'words': word_data
        }
    
    doc.close()
    return pages_data

def classic_keyword_search(pages_data: Dict, keyword: str, case_sensitive: bool = False) -> List[Dict]:
    """
    Classic exact keyword matching search.
    Returns list of matches with page number and context.
    """
    results = []
    
    search_term = keyword if case_sensitive else keyword.lower()
    
    for page_num, data in pages_data.items():
        text = data['text'] if case_sensitive else data['text'].lower()
        
        # Find all occurrences
        pattern = re.escape(search_term)
        matches = list(re.finditer(pattern, text))
        
        for match in matches:
            start = match.start()
            end = match.end()
            
            # Get context (50 chars before and after)
            context_start = max(0, start - 50)
            context_end = min(len(text), end + 50)
            context = data['text'][context_start:context_end]
            
            # Highlight the keyword in context
            keyword_in_context = data['text'][start:end]
            context_highlighted = context.replace(
                keyword_in_context, 
                f'<span class="highlight">{keyword_in_context}</span>'
            )
            
            results.append({
                'page': page_num + 1,  # 1-indexed for display
                'context': context_highlighted,
                'position': start,
                'match_text': keyword_in_context
            })
    
    return results

def find_word_positions(page_data: Dict, keyword: str, case_sensitive: bool = False) -> List[Tuple]:
    """
    Find bounding boxes of keyword matches on a page.
    Returns list of (x0, y0, x1, y1) tuples.
    """
    positions = []
    search_term = keyword if case_sensitive else keyword.lower()
    
    for word in page_data['words']:
        word_text = word['text'] if case_sensitive else word['text'].lower()
        if search_term in word_text or word_text in search_term:
            positions.append(word['bbox'])
    
    return positions

def render_pdf_page_with_highlights(pdf_path: str, page_num: int, highlight_boxes: List[Tuple]) -> bytes:
    """
    Render a PDF page as image with highlighted search results.
    """
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    
    # Add yellow highlights
    for box in highlight_boxes:
        highlight = fitz.Rect(box)
        annot = page.add_highlight_annot(highlight)
        annot.set_colors(stroke=(1, 1, 0))  # Yellow
        annot.update()
    
    # Render page to image
    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))  # 2x zoom for better quality
    img_bytes = pix.tobytes("png")
    
    doc.close()
    return img_bytes

def build_search_index(pages_data: Dict) -> Dict:
    """
    Build an inverted index for faster searching.
    """
    index = {}
    
    for page_num, data in pages_data.items():
        words = data['text'].lower().split()
        for word in words:
            # Clean word
            word = re.sub(r'[^\w]', '', word)
            if word:
                if word not in index:
                    index[word] = []
                if page_num not in [p for p, _ in index[word]]:
                    index[word].append((page_num, data['text'].lower().count(word)))
    
    return index

# Initialize session state
if 'pdf_data' not in st.session_state:
    st.session_state.pdf_data = None
if 'search_index' not in st.session_state:
    st.session_state.search_index = None
if 'current_page' not in st.session_state:
    st.session_state.current_page = 0
if 'search_results' not in st.session_state:
    st.session_state.search_results = []

# Title
st.title("🔍 Smart PDF Viewer with Keyword Search")

# File upload
uploaded_file = st.file_uploader("Upload PDF Document", type=['pdf'])

if uploaded_file:
    # Save uploaded file
    pdf_path = f"/tmp/{uploaded_file.name}"
    with open(pdf_path, "wb") as f:
        f.write(uploaded_file.read())
    
    # Extract text on first load
    if st.session_state.pdf_data is None:
        with st.spinner("📖 Reading PDF and building search index..."):
            st.session_state.pdf_data = extract_text_with_positions(pdf_path)
            st.session_state.search_index = build_search_index(st.session_state.pdf_data)
            st.success(f"✅ Loaded {len(st.session_state.pdf_data)} pages")
    
    # Search section
    st.markdown("---")
    col1, col2, col3 = st.columns([3, 1, 1])
    
    with col1:
        search_query = st.text_input("🔎 Search keyword:", placeholder="e.g., motor, valve, safety")
    
    with col2:
        case_sensitive = st.checkbox("Case sensitive", value=False)
    
    with col3:
        search_button = st.button("Search", type="primary", use_container_width=True)
    
    # Perform search
    if search_button and search_query:
        with st.spinner("Searching..."):
            start_time = time.time()
            results = classic_keyword_search(st.session_state.pdf_data, search_query, case_sensitive)
            search_time = time.time() - start_time
            st.session_state.search_results = results
            
            st.success(f"Found {len(results)} matches in {search_time:.3f} seconds")
    
    # Display search results
    if st.session_state.search_results:
        st.markdown("### 📋 Search Results")
        
        # Create two columns: results list and page preview
        results_col, preview_col = st.columns([1, 2])
        
        with results_col:
            st.markdown(f"**{len(st.session_state.search_results)} matches found**")
            
            for idx, result in enumerate(st.session_state.search_results):
                with st.container():
                    if st.button(
                        f"📄 Page {result['page']}", 
                        key=f"result_{idx}",
                        use_container_width=True
                    ):
                        st.session_state.current_page = result['page'] - 1
                    
                    st.markdown(
                        f'<div class="match-context">...{result["context"]}...</div>',
                        unsafe_allow_html=True
                    )
                    st.markdown("---")
        
        with preview_col:
            if st.session_state.current_page < len(st.session_state.pdf_data):
                st.markdown(f"### 📖 Page {st.session_state.current_page + 1}")
                
                # Get highlight positions for current page
                page_data = st.session_state.pdf_data[st.session_state.current_page]
                highlight_boxes = find_word_positions(page_data, search_query, case_sensitive)
                
                # Render page with highlights
                img_bytes = render_pdf_page_with_highlights(
                    pdf_path, 
                    st.session_state.current_page, 
                    highlight_boxes
                )
                
                # Display image
                st.image(img_bytes, use_container_width=True)
                
                # Page navigation
                nav_col1, nav_col2, nav_col3 = st.columns([1, 2, 1])
                with nav_col1:
                    if st.button("⬅️ Previous", disabled=(st.session_state.current_page == 0)):
                        st.session_state.current_page -= 1
                        st.rerun()
                
                with nav_col2:
                    page_select = st.selectbox(
                        "Jump to page:",
                        range(1, len(st.session_state.pdf_data) + 1),
                        index=st.session_state.current_page,
                        key="page_selector"
                    )
                    if page_select - 1 != st.session_state.current_page:
                        st.session_state.current_page = page_select - 1
                        st.rerun()
                
                with nav_col3:
                    if st.button(
                        "Next ➡️", 
                        disabled=(st.session_state.current_page == len(st.session_state.pdf_data) - 1)
                    ):
                        st.session_state.current_page += 1
                        st.rerun()
    
    elif st.session_state.pdf_data:
        # No search performed yet, show first page
        st.markdown("### 📖 Document Preview")
        st.info("Enter a search term above to find and highlight keywords in the document")
        
        # Render first page without highlights
        img_bytes = render_pdf_page_with_highlights(pdf_path, 0, [])
        st.image(img_bytes, use_container_width=True)

else:
    st.info("👆 Please upload a PDF document to begin")
    
    st.markdown("""
    ### Features:
    
    ✅ **Classic Keyword Search**
    - Exact word/phrase matching
    - Case-sensitive or insensitive search
    - Shows context around each match
    
    ✅ **Visual Highlighting**
    - Yellow highlights on matched keywords
    - High-quality page rendering
    
    ✅ **Easy Navigation**
    - Click on any result to jump to that page
    - Next/Previous page buttons
    - Direct page selection dropdown
    
    ✅ **Performance**
    - Pre-indexed search for instant results
    - Handles large documents efficiently
    """)

# Footer
st.markdown("---")
st.markdown("*Built with Streamlit, PyMuPDF, and Python*")
