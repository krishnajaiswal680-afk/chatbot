from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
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
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openrouter")  # Options: "openrouter", "groq"

# Configure pytesseract path for Windows
if TESSERACT_AVAILABLE:
    try:
        import platform
        import subprocess
        
        if platform.system() == 'Windows':
            tesseract_path = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            pytesseract.pytesseract.pytesseract_cmd = tesseract_path
        else:
            tesseract_path = 'tesseract'
        
        # Verify Tesseract is actually installed
        try:
            result = subprocess.run([pytesseract.pytesseract.pytesseract_cmd, '--version'], 
                                   capture_output=True, text=True, timeout=5)
            if result.returncode == 0:
                version = result.stdout.split('\n')[0]
                print(f"✅ Tesseract configured successfully: {version}")
            else:
                print(f"⚠️ Tesseract found but version check failed: {result.stderr}")
                TESSERACT_AVAILABLE = False
        except (FileNotFoundError, subprocess.TimeoutExpired) as e:
            print(f"⚠️ Tesseract executable not found: {e}")
            print(f"   Expected at: {pytesseract.pytesseract.pytesseract_cmd}")
            print("   OCR will be disabled. Install from: https://github.com/UB-Mannheim/tesseract/wiki")
            TESSERACT_AVAILABLE = False
    except Exception as e:
        print(f"⚠️ Tesseract configuration error: {e}")
        TESSERACT_AVAILABLE = False

# Initialize FastAPI
app = FastAPI(title="PDF Chat API")

# CORS middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize LLM client based on provider
def get_llm_client():
    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set in environment variables")
        return OpenAI(
            base_url="https://api.groq.com/openai/v1",
            api_key=GROQ_API_KEY
        )
    else:  # Default to OpenRouter
        if not OPENROUTER_API_KEY:
            raise ValueError("OPENROUTER_API_KEY not set in environment variables")
        return OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY
        )

client = get_llm_client()

# Pydantic models
class QueryRequest(BaseModel):
    query: str

class UploadResponse(BaseModel):
    status: str
    chunks_count: int
    message: str

class ChatResponse(BaseModel):
    answer: str
    sources: list

# Helper functions
def extract_text(file_bytes, pdf_name="document"):
    """Extract text from PDF with optional Tesseract OCR support"""
    text_with_metadata = []
    ocr_pages = 0
    extraction_errors = []
    debug_info = []
    
    try:
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            total_pages = len(pdf.pages)
            debug_info.append(f"Total pages: {total_pages}")
            debug_info.append(f"OCR available: {TESSERACT_AVAILABLE}")
            
            for page_num, page in enumerate(pdf.pages, 1):
                try:
                    # Try native text extraction first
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
                        
                        # Try OCR only if available
                        if TESSERACT_AVAILABLE:
                            try:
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
                                    debug_info.append(f"   → OCR returned empty text")
                            except Exception as ocr_err:
                                error_msg = f"OCR failed on page {page_num}: {str(ocr_err)[:80]}"
                                extraction_errors.append(error_msg)
                                debug_info.append(f"   ❌ OCR error: {str(ocr_err)[:60]}")
                        else:
                            debug_info.append(f"   → (OCR not available)")
                        
                except Exception as page_error:
                    error_msg = f"Page {page_num}: {str(page_error)[:80]}"
                    extraction_errors.append(error_msg)
                    debug_info.append(f"❌ {error_msg}")
    
    except Exception as e:
        error_msg = f"PDF processing failed: {str(e)}"
        extraction_errors.append(error_msg)
        debug_info.append(f"CRITICAL: {error_msg}")
    
    # Log debug info to console
    print("\n" + "="*70)
    print(f"PDF EXTRACTION REPORT - {pdf_name}")
    print("="*70)
    for info in debug_info:
        print(info)
    print("="*70 + "\n")
    
    # Return appropriate error if no text extracted
    if not text_with_metadata:
        error_detail = (
            f"Failed to extract text from PDF. "
            f"Errors: {extraction_errors}. "
            f"OCR Available: {TESSERACT_AVAILABLE}. "
            f"To enable OCR for scanned PDFs, install Tesseract from "
            f"https://github.com/UB-Mannheim/tesseract/wiki"
        )
        raise HTTPException(status_code=400, detail=error_detail)
    
    return text_with_metadata, ocr_pages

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

# API Routes
@app.get("/health")
async def health():
    return {"status": "ok", "message": "API is running"}

@app.post("/upload", response_model=UploadResponse)
async def upload_pdf(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    
    file_bytes = await file.read()
    text_with_metadata, ocr_pages = extract_text(file_bytes, pdf_name=file.filename)
    
    if not text_with_metadata:
        raise HTTPException(status_code=400, detail="Could not extract text from PDF")
    
    chunks_with_metadata = chunk_text(text_with_metadata)
    store_in_chroma(chunks_with_metadata)
    
    ocr_info = f" ({ocr_pages} pages used OCR)" if ocr_pages > 0 else ""
    return UploadResponse(
        status="success",
        chunks_count=len(chunks_with_metadata),
        message=f"Successfully stored {len(chunks_with_metadata)} chunks in ChromaDB{ocr_info}"
    )

@app.post("/query", response_model=ChatResponse)
async def query_documents(request: QueryRequest):
    if not os.path.exists(CHROMA_DIR) or not os.listdir(CHROMA_DIR):
        raise HTTPException(status_code=400, detail="No embedded PDFs found. Please upload a PDF first.")
    
    try:
        vectordb = load_chroma()
        retriever = vectordb.as_retriever(search_kwargs={"k": 5})
        docs = retriever.invoke(request.query)
        
        context = "\n".join([doc.page_content for doc in docs])
        prompt = f"""Answer the question based on the following context:

Context:
{context}

Question: {request.query}

Answer:"""
        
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
        
        # Extract unique sources with proper formatting
        sources = []
        seen = set()
        for doc in docs:
            if hasattr(doc, 'metadata') and doc.metadata:
                pdf_name = doc.metadata.get("pdf_name", "Unknown")
                page_num = doc.metadata.get("page_number", "?")
                source_key = (pdf_name, page_num)
                if source_key not in seen:
                    sources.append(f"{pdf_name} (Page {page_num})")
                    seen.add(source_key)
        
        return ChatResponse(answer=answer_text, sources=sources)
    
    except Exception as e:
        import traceback
        error_details = traceback.format_exc()
        print(f"API Error: {error_details}")
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}. Provider: {LLM_PROVIDER}")

@app.get("/status")
async def check_status():
    has_data = os.path.exists(CHROMA_DIR) and bool(os.listdir(CHROMA_DIR))
    return {"has_embedded_pdfs": has_data}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
