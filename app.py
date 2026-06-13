import streamlit as st
import os
import io
import pdfplumber
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_chroma import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from openai import OpenAI

# OCR imports (Tesseract)
try:
    import pytesseract
    from PIL import Image
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False

# Load environment variables
load_dotenv()
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
CHROMA_DIR = os.getenv("CHROMA_DB_DIR", "./chroma_db")
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")  # Options: "openrouter", "groq"

# Configure pytesseract path for Windows (if available)
if TESSERACT_AVAILABLE:
    try:
        import platform
        import subprocess
        if platform.system() == 'Windows':
            pytesseract.pytesseract.pytesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
        
        # Test if Tesseract executable exists
        result = subprocess.run([pytesseract.pytesseract.pytesseract_cmd, '--version'], 
                               capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            st.sidebar.success("✅ Tesseract OCR is ready")
            print(f"✓ Tesseract found: {pytesseract.pytesseract.pytesseract_cmd}")
        else:
            st.sidebar.warning("⚠️ Tesseract executable not found - OCR disabled")
            TESSERACT_AVAILABLE = False
            print("⚠️ Tesseract executable not found")
    except Exception as e:
        st.sidebar.warning("⚠️ Tesseract not available - OCR disabled")
        TESSERACT_AVAILABLE = False
        print(f"⚠️ Tesseract configuration warning: {e}")

# Initialize LLM client based on provider
def get_llm_client():
    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise ValueError("❌ GROQ_API_KEY not configured in .env file")
        return OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_API_KEY
        )
    else:  # Default to OpenRouter
        if not OPENROUTER_API_KEY:
            raise ValueError("❌ OPENROUTER_API_KEY not configured in .env file")
        return OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY
        )

try:
    client = get_llm_client()
except ValueError as e:
    st.error(str(e))

def extract_text(file_bytes, pdf_name="document"):
    """Extract text from PDF with optional Tesseract OCR support for scanned pages"""
    text_with_metadata = []
    ocr_pages = 0
    extraction_errors = []
    debug_info = []
    
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            total_pages = len(pdf.pages)
            st.info(f"📄 Processing {total_pages} pages...")
            debug_info.append(f"Total pages: {total_pages}")
            debug_info.append(f"Tesseract available: {TESSERACT_AVAILABLE}")
            
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    # First try native text extraction
                    page_text = page.extract_text()
                    
                    if page_text and page_text.strip() and len(page_text.strip()) > 10:
                        # Page has native text
                        text_with_metadata.append({
                            "text": page_text,
                            "pdf_name": pdf_name,
                            "page_number": page_num,
                            "extraction_type": "native"
                        })
                        debug_info.append(f"✅ Page {page_num}: Native text ({len(page_text)} chars)")
                    else:
                        # No text found
                        debug_info.append(f"⚠️ Page {page_num}: No native text")
                        
                        # Try OCR only if Tesseract is available
                        if TESSERACT_AVAILABLE:
                            try:
                                # Convert PDF page to image and apply OCR
                                image = page.to_image().original
                                ocr_text = pytesseract.image_to_string(image)
                                
                                if ocr_text and ocr_text.strip() and len(ocr_text.strip()) > 5:
                                    text_with_metadata.append({
                                        "text": ocr_text,
                                        "pdf_name": pdf_name,
                                        "page_number": page_num,
                                        "extraction_type": "ocr"
                                    })
                                    ocr_pages += 1
                                    debug_info.append(f"   → OCR extracted ({len(ocr_text)} chars)")
                                else:
                                    debug_info.append(f"   → OCR returned empty")
                            except Exception as ocr_err:
                                error_msg = f"Page {page_num} OCR: {str(ocr_err)[:60]}"
                                extraction_errors.append(error_msg)
                                debug_info.append(f"   ❌ OCR error: {str(ocr_err)[:60]}")
                        else:
                            debug_info.append(f"   → (OCR not available)")
                        
                except Exception as page_error:
                    error_msg = f"Page {page_num}: {str(page_error)[:60]}"
                    extraction_errors.append(error_msg)
                    debug_info.append(f"❌ {error_msg}")
    
    except Exception as e:
        error_msg = f"PDF processing failed: {str(e)}"
        st.error(f"❌ {error_msg}")
        extraction_errors.append(error_msg)
        debug_info.append(f"CRITICAL: {error_msg}")
    
    # Show detailed status in console
    print("\n" + "="*70)
    print(f"PDF EXTRACTION REPORT - {pdf_name}")
    print("="*70)
    for info in debug_info:
        print(info)
    print("="*70)
    if extraction_errors:
        print(f"\nERRORS ({len(extraction_errors)}):")
        for err in extraction_errors:
            print(f"  • {err}")
    print()
    
    # Show status to user
    if text_with_metadata:
        summary = f"✅ Extracted {len(text_with_metadata)} chunks"
        if ocr_pages > 0:
            summary += f" ({ocr_pages} from OCR)"
        st.success(summary)
    else:
        st.error(f"""
        ❌ **No text extracted from PDF**
        
        **What to try:**
        1. **Verify the PDF is readable** - Try opening it in Adobe Reader
        2. **If it has images/scans:**
           - Install Tesseract: https://github.com/UB-Mannheim/tesseract/releases
           - Then restart this app
        3. **Upload a different PDF** to isolate the issue
        
        **Debug info:**
        - Pages processed: {total_pages if 'total_pages' in locals() else '?'}
        - Tesseract available: {'Yes ✅' if TESSERACT_AVAILABLE else 'No (install it)'}
        - Errors: {len(extraction_errors)}
        
        💡 **Check the console** for detailed error messages.
        """)
        
        if extraction_errors:
            print(f"\nDetailed errors:")
            for i, err in enumerate(extraction_errors, 1):
                print(f"  {i}. {err}")
    
    return text_with_metadata

def chunk_text(text_with_metadata_list):
    """Split text into chunks while preserving metadata"""
    splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
    chunks_with_metadata = []
    
    for item in text_with_metadata_list:
        page_text = item["text"]
        metadata = {
            "pdf_name": item["pdf_name"],
            "page_number": item["page_number"],
            "extraction_type": item["extraction_type"]
        }
        
        # Split text into chunks
        chunks = splitter.split_text(page_text)
        for chunk in chunks:
            chunks_with_metadata.append({
                "text": chunk,
                "metadata": metadata
            })
    
    return chunks_with_metadata

def store_in_chroma(chunks_with_metadata):
    """Store chunks with metadata in ChromaDB"""
    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    
    # Extract text and metadata for storage
    texts = [chunk["text"] for chunk in chunks_with_metadata]
    metadatas = [chunk["metadata"] for chunk in chunks_with_metadata]
    
    vectordb = Chroma.from_texts(
        texts=texts,
        embedding=embeddings,
        metadatas=metadatas,
        persist_directory=CHROMA_DIR
    )
    return vectordb

def load_chroma():
    embeddings = HuggingFaceEmbeddings(model_name=EMBED_MODEL)
    return Chroma(persist_directory=CHROMA_DIR, embedding_function=embeddings)

def create_qa_chain():
    vectordb = load_chroma()
    retriever = vectordb.as_retriever(search_kwargs={"k": 5})
    
    def answer_question(input_dict):
        question = input_dict["query"] if isinstance(input_dict, dict) else input_dict
        docs = retriever.invoke(question)
        context = "\n".join([doc.page_content for doc in docs])
        
        prompt = f"""Answer the question based on the following context:

Context:
{context}

Question: {question}

Answer:"""
        try:
            # Select model based on provider
            if LLM_PROVIDER == "groq":
                model_name = "openai/gpt-oss-120b"
            else:
                model_name = "openai/gpt-4o-mini"
            
            response = client.chat.completions.create(
                model=model_name,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1024
            )
            answer_text = response.choices[0].message.content
            
            # Extract unique sources from retrieved documents
            sources = []
            seen = set()
            for doc in docs:
                if hasattr(doc, 'metadata') and doc.metadata:
                    source_key = (doc.metadata.get("pdf_name", "Unknown"), doc.metadata.get("page_number", "?"))
                    if source_key not in seen:
                        sources.append(source_key)
                        seen.add(source_key)
            
            return {
                "result": answer_text,
                "source_documents": docs,
                "sources": sources  # [(pdf_name, page_num), ...]
            }
        except Exception as e:
            return {
                "result": f"❌ Error: {str(e)}. Provider: {LLM_PROVIDER}",
                "source_documents": docs,
                "sources": []
            }
    
    return answer_question

# Streamlit page config
st.set_page_config(page_title=" → ChromaDB + Groq", layout="wide")

# CSS: Keep existing animation but improve chat UI for professionalism
st.markdown("""
    <style>
        body, .stApp { margin: 0; padding: 0;
            background: linear-gradient(270deg, #ff4d4d, #4d94ff, #4dff88);
            background-size: 600% 600%; animation: gradientShift 15s ease infinite; }
        @keyframes gradientShift {
            0% { background-position: 0% 50%; }
            50% { background-position: 100% 50%; }
            100% { background-position: 0% 50%; }
        }
        .card {
            background: rgba(255,255,255,0.92);
            padding: 20px; border-radius: 14px; margin-bottom: 20px; backdrop-filter: blur(8px);
            box-shadow: 0 8px 24px rgba(0,0,0,0.08);
        }
        .chat-bubble-user {
            background: linear-gradient(135deg, rgba(0,166,126,0.15), rgba(0,166,126,0.25));
            padding: 12px 16px; border-radius: 14px; margin: 6px 0;
            border: 1px solid rgba(0,166,126,0.3); max-width: 80%;
            font-size: 15px; font-weight: 500;
        }
        .chat-bubble-assistant {
            background: linear-gradient(135deg, #ffffff, #f9f9f9);
            padding: 12px 16px; border-radius: 14px; margin: 6px 0;
            border: 1px solid rgba(0,0,0,0.1); max-width: 80%;
            font-size: 15px; line-height: 1.5;
        }
        .assistant-label {
            font-weight: 600; color: #333; margin-bottom: 4px;
        }
        @media (max-width: 768px) {
            .chat-bubble-user, .chat-bubble-assistant { max-width: 100%; }
        }
    </style>
""", unsafe_allow_html=True)

# Header with logo and intro
st.markdown(f"""
    <div class="card" style="text-align:center;">
        <img src="AIonOS.jpg" alt="" style="height:60px;">
        <h1 style="color:#00A67E; margin-top:10px;">PDF Search Powered by LLM</h1>
        <p style="max-width:600px; margin:auto; font-size:15px;">
            Transforming PDF documents into searchable, context-aware insights using industry-grade AI.
        </p>
    </div>
""", unsafe_allow_html=True)

# File upload + embedding logic
st.subheader("📤 Upload PDF")
uploaded_file = st.file_uploader("Upload a PDF to embed", type=["pdf"])
if uploaded_file:
    file_bytes = uploaded_file.read()
    pdf_name = uploaded_file.name
    file_size_kb = len(file_bytes) / 1024
    
    st.info(f"📥 **File:** {pdf_name} | **Size:** {file_size_kb:.1f} KB")
    
    with st.spinner("🔄 Extracting text..."):
        text_with_metadata = extract_text(file_bytes, pdf_name=pdf_name)
    
    if text_with_metadata:
        chunks_with_metadata = chunk_text(text_with_metadata)
        st.success(f"✅ Extracted {len(chunks_with_metadata)} chunks from PDF.")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 Embed & Store in ChromaDB", use_container_width=True):
                with st.spinner("🔄 Embedding and storing..."):
                    store_in_chroma(chunks_with_metadata)
                    st.balloons()
                    st.success(f"✅ Stored {len(chunks_with_metadata)} chunks in ChromaDB")
                    st.info(f"📄 PDF: {pdf_name} | Pages: {max([c['metadata']['page_number'] for c in chunks_with_metadata])}")
        
        with col2:
            if st.button("📋 Show Sample", use_container_width=True):
                st.write("**First chunk:**")
                st.write(text_with_metadata[0]['text'][:500] + "...")

# Querying interface
if os.path.exists(CHROMA_DIR) and os.listdir(CHROMA_DIR):
    st.markdown('<div class="card"><h3 style="color:#00A67E;">Query Your Documents</h3></div>', unsafe_allow_html=True)
    query = st.chat_input("Ask a question:")
    if query:
        qa_chain = create_qa_chain()
        output = qa_chain({"query": query})
        st.markdown(f"<div class='chat-bubble-user'>👤 {query}</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='chat-bubble-assistant'><div class='assistant-label'>🤖 Answer:</div>{output['result']}</div>", unsafe_allow_html=True)
        
        # Display citations
        if output.get("sources"):
            st.markdown("### 📄 Sources:")
            for pdf_name, page_num in output["sources"]:
                st.markdown(f"• **{pdf_name}** (Page {page_num})")
        
        with st.expander("📋 Source Documents"):
            for i, doc in enumerate(output["source_documents"], start=1):
                st.markdown(f"**Source {i}:**")
                if hasattr(doc, 'metadata') and doc.metadata:
                    st.write(f"📄 {doc.metadata.get('pdf_name', 'Unknown')} - Page {doc.metadata.get('page_number', '?')}")
                st.write(doc.page_content[:500] + "...")
else:
    st.warning("No embedded PDFs found — upload and embed first.")