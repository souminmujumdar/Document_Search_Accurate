"""
Enhanced PDF Viewer with OCR Support - Streamlit Web App
Search text in both digital content and images, view PDF with highlighted results
"""

import streamlit as st
import tempfile
import os
import json
from pathlib import Path
import time
import fitz  # PyMuPDF for PDF rendering
from PIL import Image
import io
import base64

# Import our enhanced searcher
from pdf_search_with_ocr import EnhancedPDFSearcher


def render_pdf_page(pdf_path, page_num, zoom=2.0):
    """Render a PDF page as an image"""
    doc = fitz.open(pdf_path)
    page = doc[page_num - 1]  # 0-indexed
    
    # Render page to image
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    
    # Convert to PIL Image
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    
    doc.close()
    return img


def highlight_text_on_page(pdf_path, page_num, search_text, case_sensitive=False):
    """Highlight search text on a PDF page"""
    doc = fitz.open(pdf_path)
    page = doc[page_num - 1]  # 0-indexed
    
    # Search for text
    if case_sensitive:
        text_instances = page.search_for(search_text)
    else:
        text_instances = page.search_for(search_text, flags=fitz.TEXT_PRESERVE_WHITESPACE)
    
    # Highlight found text
    for inst in text_instances:
        highlight = page.add_highlight_annot(inst)
        highlight.set_colors(stroke=[1, 1, 0])  # Yellow highlight
        highlight.update()
    
    # Render highlighted page
    zoom = 2.0
    mat = fitz.Matrix(zoom, zoom)
    pix = page.get_pixmap(matrix=mat)
    
    # Convert to PIL Image
    img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    
    doc.close()
    return img, len(text_instances)


def main():
    st.set_page_config(
        page_title="AI Document Search with OCR",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Initialize session state
    if 'current_page' not in st.session_state:
        st.session_state.current_page = 1
    if 'search_results' not in st.session_state:
        st.session_state.search_results = None
    if 'pdf_path' not in st.session_state:
        st.session_state.pdf_path = None
    
    # Header
    st.title("🔍 AI Document Search with OCR + PDF Viewer")
    st.markdown("""
    Upload a PDF and search for keywords in both **digital text** and **images** (using OCR).
    View the PDF with **highlighted search results** and **jump to any page**!
    """)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Settings")
        
        enable_ocr = st.checkbox(
            "Enable OCR (Image Text Extraction)",
            value=True,
            help="Extract text from images. Slower but finds text in images."
        )
        
        case_sensitive = st.checkbox(
            "Case Sensitive Search",
            value=False
        )
        
        whole_word = st.checkbox(
            "Match Whole Words Only",
            value=False
        )
        
        st.markdown("---")
        
        # PDF Viewer Settings
        st.header("📄 PDF Viewer")
        
        show_pdf = st.checkbox(
            "Show PDF Viewer",
            value=True,
            help="Display PDF with highlighted search results"
        )
        
        zoom_level = st.slider(
            "Zoom Level",
            min_value=1.0,
            max_value=3.0,
            value=1.5,
            step=0.5,
            help="Adjust PDF page zoom"
        )
        
        st.markdown("---")
        st.markdown("""
        ### 📊 How it works
        
        **Digital Text (📄)**
        - Fast extraction (0.01-0.05s)
        - 100% accuracy
        
        **OCR from Images (🖼️)**
        - Extracts text from images
        - 95-99% accuracy
        - Slower (0.5-2s per page)
        
        **PDF Viewer (👁️)**
        - Highlights search results
        - Click page numbers to jump
        - Adjustable zoom
        """)
    
    # File upload
    uploaded_file = st.file_uploader(
        "📁 Upload PDF Document",
        type=['pdf'],
        help="Upload a PDF file to search"
    )
    
    if uploaded_file:
        # Save to temp file
        if st.session_state.pdf_path is None or not os.path.exists(st.session_state.pdf_path):
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                tmp_file.write(uploaded_file.read())
                st.session_state.pdf_path = tmp_file.name
        
        tmp_path = st.session_state.pdf_path
        
        # Initialize searcher (with caching)
        cache_key = f"{uploaded_file.name}_{enable_ocr}"
        
        if 'cache_key' not in st.session_state or st.session_state.cache_key != cache_key:
            with st.spinner("📖 Processing PDF (extracting text and analyzing images)..."):
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                # Create searcher
                st.session_state.searcher = EnhancedPDFSearcher(
                    tmp_path,
                    enable_ocr=enable_ocr
                )
                
                progress_bar.progress(20)
                status_text.text("Extracting digital text...")
                
                # Extract content
                st.session_state.searcher.extract_all_content(show_progress=False)
                
                progress_bar.progress(100)
                status_text.text("✅ Processing complete!")
                
                st.session_state.cache_key = cache_key
                time.sleep(0.5)
                progress_bar.empty()
                status_text.empty()
            
            # Show success message and statistics
            st.success("✅ PDF processed successfully!")
            
            # Statistics in columns
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric(
                    "Total Pages",
                    st.session_state.searcher.stats['total_pages']
                )
            
            with col2:
                st.metric(
                    "📄 Digital Text Pages",
                    st.session_state.searcher.stats['pages_with_digital_text']
                )
            
            with col3:
                st.metric(
                    "🖼️  Pages with Images",
                    st.session_state.searcher.stats['pages_with_images']
                )
            
            with col4:
                st.metric(
                    "🔤 Indexed Words",
                    f"{len(st.session_state.searcher.search_index):,}"
                )
            
            # Processing time info
            if enable_ocr and st.session_state.searcher.stats['ocr_time'] > 0:
                st.info(
                    f"⏱️ Processing time: {st.session_state.searcher.stats['extraction_time']:.1f}s total "
                    f"(OCR: {st.session_state.searcher.stats['ocr_time']:.1f}s, "
                    f"Images: {st.session_state.searcher.stats['total_images_processed']})"
                )
        
        # Main layout: Search + PDF Viewer
        if show_pdf:
            col_search, col_pdf = st.columns([1, 1])
        else:
            col_search = st.container()
            col_pdf = None
        
        with col_search:
            # Search interface
            st.markdown("---")
            st.subheader("🔍 Search")
            
            search_query = st.text_input(
                "Enter keyword to search:",
                placeholder="e.g., motor, valve, seal, part number...",
                help="Search for any keyword in the document"
            )
            
            if search_query:
                # Perform search
                with st.spinner(f"Searching for '{search_query}'..."):
                    start_time = time.time()
                    
                    results = st.session_state.searcher.search(
                        search_query,
                        case_sensitive=case_sensitive,
                        whole_word=whole_word
                    )
                    
                    search_time = time.time() - start_time
                    st.session_state.search_results = results
                    st.session_state.search_query = search_query
                
                # Display results
                if results:
                    # Summary metrics
                    st.markdown("### 📊 Search Summary")
                    
                    col1, col2, col3, col4 = st.columns(4)
                    
                    digital_count = sum(1 for r in results if r['source'] == 'digital')
                    ocr_count = sum(1 for r in results if r['source'] == 'ocr')
                    pages_with_matches = len(set(r['page'] for r in results))
                    
                    with col1:
                        st.metric("Total Matches", len(results))
                    
                    with col2:
                        st.metric("📄 From Digital Text", digital_count)
                    
                    with col3:
                        st.metric("🖼️  From Images (OCR)", ocr_count)
                    
                    with col4:
                        st.metric("Pages", pages_with_matches)
                    
                    st.caption(f"⚡ Search completed in {search_time:.3f} seconds")
                    
                    # Results display
                    st.markdown("### 🎯 Results")
                    
                    # Filter options
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        filter_source = st.selectbox(
                            "Filter by source:",
                            ["All", "Digital Text Only", "OCR from Images Only"]
                        )
                    
                    with col2:
                        max_results = st.number_input(
                            "Show results:",
                            min_value=5,
                            max_value=len(results),
                            value=min(20, len(results)),
                            step=5
                        )
                    
                    # Apply filter
                    if filter_source == "Digital Text Only":
                        filtered_results = [r for r in results if r['source'] == 'digital']
                    elif filter_source == "OCR from Images Only":
                        filtered_results = [r for r in results if r['source'] == 'ocr']
                    else:
                        filtered_results = results
                    
                    # Display filtered results with page navigation
                    for idx, result in enumerate(filtered_results[:max_results], 1):
                        source_icon = "📄" if result['source'] == 'digital' else "🖼️"
                        source_label = "Digital Text" if result['source'] == 'digital' else "OCR from Image"
                        
                        with st.expander(
                            f"{source_icon} Match #{idx} - Page {result['page']} ({source_label})",
                            expanded=(idx <= 3)  # First 3 expanded
                        ):
                            # Match details
                            st.markdown(f"**Matched Text:** `{result['match']}`")
                            
                            # Context with highlighting
                            context = result['context']
                            highlighted_context = context.replace(
                                result['match'],
                                f"**{result['match']}**"
                            )
                            st.markdown(f"**Context:** {highlighted_context}")
                            
                            # Additional info and navigation
                            col1, col2, col3 = st.columns(3)
                            with col1:
                                st.caption(f"📄 Page: {result['page']}")
                            with col2:
                                st.caption(f"📏 Line: ~{result['line']}")
                            with col3:
                                # Jump to page button
                                if st.button(f"👁️ View Page", key=f"view_{idx}"):
                                    st.session_state.current_page = result['page']
                                    st.rerun()
                            
                            # OCR-specific info
                            if result['source'] == 'ocr':
                                st.info("📷 This text was extracted from an image using OCR")
                                
                                if 'image_info' in result and result['image_info']:
                                    with st.expander("🖼️  Image Details"):
                                        for img_idx, img_info in enumerate(result['image_info'], 1):
                                            st.markdown(f"""
                                            **Image {img_idx}:**
                                            - Size: {img_info['size'][0]}x{img_info['size'][1]} pixels
                                            - Format: {img_info['format']}
                                            - Text extracted: {img_info['text_length']} characters
                                            """)
                    
                    if len(filtered_results) > max_results:
                        st.info(f"📋 Showing {max_results} of {len(filtered_results)} results. "
                               f"Increase 'Show results' to see more.")
                    
                    # Export functionality
                    st.markdown("---")
                    col1, col2 = st.columns(2)
                    
                    with col1:
                        if st.button("📥 Export Results to JSON"):
                            export_data = {
                                'search_query': search_query,
                                'case_sensitive': case_sensitive,
                                'whole_word': whole_word,
                                'total_results': len(results),
                                'search_time': search_time,
                                'results': results
                            }
                            
                            json_str = json.dumps(export_data, indent=2, ensure_ascii=False)
                            
                            st.download_button(
                                label="💾 Download JSON",
                                data=json_str,
                                file_name=f"search_results_{search_query}.json",
                                mime="application/json"
                            )
                    
                    with col2:
                        if st.button("📄 Export Results to Text"):
                            text_output = f"Search Results for: {search_query}\n"
                            text_output += f"Total Matches: {len(results)}\n"
                            text_output += "=" * 80 + "\n\n"
                            
                            for idx, result in enumerate(results, 1):
                                text_output += f"#{idx}. Page {result['page']} ({result['source']})\n"
                                text_output += f"   Match: {result['match']}\n"
                                text_output += f"   Context: {result['context']}\n\n"
                            
                            st.download_button(
                                label="💾 Download Text",
                                data=text_output,
                                file_name=f"search_results_{search_query}.txt",
                                mime="text/plain"
                            )
                
                else:
                    st.warning(f"❌ No matches found for '{search_query}'")
                    st.info("💡 Try:\n"
                           "- Different spelling or capitalization\n"
                           "- Disabling 'Whole Word' matching\n"
                           "- Checking if OCR is enabled for scanned documents")
            
            else:
                st.info("👆 Enter a search keyword above to begin searching")
        
        # PDF Viewer Column
        if show_pdf and col_pdf:
            with col_pdf:
                st.markdown("---")
                st.subheader("📄 PDF Viewer")
                
                total_pages = st.session_state.searcher.stats['total_pages']
                
                # Page navigation
                col1, col2, col3 = st.columns([1, 2, 1])
                
                with col1:
                    if st.button("⬅️ Previous"):
                        if st.session_state.current_page > 1:
                            st.session_state.current_page -= 1
                            st.rerun()
                
                with col2:
                    new_page = st.number_input(
                        "Page",
                        min_value=1,
                        max_value=total_pages,
                        value=st.session_state.current_page,
                        step=1,
                        label_visibility="collapsed"
                    )
                    if new_page != st.session_state.current_page:
                        st.session_state.current_page = new_page
                        st.rerun()
                    
                    st.caption(f"Page {st.session_state.current_page} of {total_pages}")
                
                with col3:
                    if st.button("Next ➡️"):
                        if st.session_state.current_page < total_pages:
                            st.session_state.current_page += 1
                            st.rerun()
                
                # Render PDF page
                with st.spinner(f"Rendering page {st.session_state.current_page}..."):
                    if search_query and st.session_state.search_results:
                        # Render with highlights
                        img, highlight_count = highlight_text_on_page(
                            tmp_path,
                            st.session_state.current_page,
                            search_query,
                            case_sensitive
                        )
                        if highlight_count > 0:
                            st.success(f"✨ {highlight_count} instance(s) highlighted on this page")
                    else:
                        # Render without highlights
                        img = render_pdf_page(tmp_path, st.session_state.current_page, zoom_level)
                    
                    # Display image
                    st.image(img, use_container_width=True)
                
                # Quick page jump for search results
                if search_query and st.session_state.search_results:
                    st.markdown("### 🎯 Quick Jump to Results")
                    result_pages = sorted(set(r['page'] for r in st.session_state.search_results))
                    
                    # Create buttons for each page with results
                    cols = st.columns(min(5, len(result_pages)))
                    for idx, page in enumerate(result_pages[:20]):  # Show first 20
                        col_idx = idx % 5
                        with cols[col_idx]:
                            if st.button(f"Page {page}", key=f"jump_{page}"):
                                st.session_state.current_page = page
                                st.rerun()
                    
                    if len(result_pages) > 20:
                        st.caption(f"... and {len(result_pages) - 20} more pages with results")
    
    else:
        # Welcome message
        st.info("""
        👋 **Welcome to AI Document Search with PDF Viewer!**
        
        Upload a PDF document to get started. This tool can:
        - ✅ Search digital text (fast, 100% accurate)
        - ✅ Search text in images via OCR (95-99% accurate)
        - ✅ **View PDF with highlighted search results**
        - ✅ **Jump to any page with one click**
        
        Perfect for:
        - 📋 Spare parts catalogs
        - 📖 Technical manuals
        - 📄 Scanned documents
        - 🖼️  Documents with embedded images
        """)
        
        # Example
        with st.expander("📚 See Example"):
            st.markdown("""
            **Example searches:**
            - Part numbers: `90520-2935`, `SPC-3603688`
            - Components: `motor`, `valve`, `seal`, `pump`
            - Technical terms: `GEARED MOTOR`, `DRUM MOTOR`
            
            **New PDF Viewer features:**
            - 🎯 Click "View Page" button to jump to search results
            - ✨ Search terms are highlighted in yellow
            - 📄 Navigate with Previous/Next buttons
            - 🔢 Jump to any page number directly
            - 🔍 Quick jump buttons for all pages with results
            
            **OCR capabilities:**
            - Extracts text from scanned pages
            - Reads labels in diagrams and schematics
            - Processes embedded images and photos
            - Handles multi-column layouts
            """)


if __name__ == "__main__":
    main()
