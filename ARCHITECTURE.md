# 📐 Architecture Diagram - PDF Chat Pro

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    🌐 User Browser                          │
│              (http://localhost:3000)                        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                    HTTP/WebSocket
                           │
        ┌──────────────────┴──────────────────┐
        │                                     │
        ▼                                     ▼
┌───────────────────────────────────┐ ┌─────────────────────┐
│     Frontend (React + Vite)       │ │  Styling (CSS)      │
│   http://localhost:3000           │ │                     │
├───────────────────────────────────┤ │  • Gradients       │
│  • PDF Upload Form                │ │  • Animations      │
│  • Chat Interface                 │ │  • Responsive      │
│  • Message Display                │ │  • Professional    │
│  • Error Handling                 │ │                     │
└───────────────────────────────────┘ └─────────────────────┘
        │
        │ REST API Calls (JSON)
        │
        ▼
┌────────────────────────────────────────────────────────────┐
│          Backend (FastAPI)                                 │
│     http://localhost:8000                                  │
├────────────────────────────────────────────────────────────┤
│  API Endpoints:                                            │
│  • POST /upload      - Upload & process PDF               │
│  • POST /query       - Ask questions                       │
│  • GET  /status      - Check if PDFs embedded             │
│  • GET  /health      - Health check                        │
└────────────────────────────────────────────────────────────┘
        │
        ├──────────────────┬──────────────────┬──────────────┐
        │                  │                  │              │
        ▼                  ▼                  ▼              ▼
   ┌────────────┐   ┌────────────┐   ┌────────────┐   ┌──────────┐
   │ pdfplumber │   │ LangChain  │   │ ChromaDB   │   │ OpenAI   │
   │            │   │            │   │            │   │ (Router) │
   │ Extract    │   │ Split Text │   │ Store      │   │          │
   │ Text       │   │ Chunks     │   │ Embeddings │   │ GPT-3.5  │
   └────────────┘   └────────────┘   └────────────┘   └──────────┘
                            │
                            ▼
              ┌──────────────────────────┐
              │  Sentence Transformers   │
              │  all-MiniLM-L6-v2        │
              │                          │
              │  Generate Embeddings     │
              │  (Vector encoding)       │
              └──────────────────────────┘
```

## Data Flow - PDF Upload

```
User Selects PDF
       │
       ▼
Frontend: Validate file type & size
       │
       ▼
POST /upload with FormData
       │
       ▼
Backend: Receive file
       │
       ├─ Extract text (pdfplumber)
       ├─ Split into chunks (LangChain)
       ├─ Generate embeddings (Sentence-Transformers)
       └─ Store in ChromaDB
       │
       ▼
Frontend: Show success & chunks count
```

## Data Flow - Query

```
User Types Question
       │
       ▼
Frontend: Validate query
       │
       ▼
POST /query {"query": "..."}
       │
       ▼
Backend: Process query
       │
       ├─ Generate query embedding
       ├─ Search ChromaDB for similar docs
       ├─ Build prompt with context
       ├─ Send to OpenRouter API (GPT-3.5)
       └─ Get response
       │
       ▼
Frontend: Display answer + sources
```

## File Operations

```
User Computer               Server Side
─────────────              ────────────
PDF File        ──POST──▶  Backend Processing
                           │
                           ├─ Extract text
                           ├─ Create chunks  
                           ├─ Generate vectors
                           │
                           ▼
                    ChromaDB Storage
                           │
                    ./chroma_db/
                    ├── chroma.sqlite3
                    └── [vector collections]
```

## Component Interaction

```
┌─────────────────────────────────────────────────────────┐
│                    React Components                     │
├─────────────────────────────────────────────────────────┤
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  Upload Area │  │ Chat Messages│  │ Chat Input   │  │
│  │              │  │              │  │              │  │
│  │ • File input │  │ • User msgs  │  │ • Text field │  │
│  │ • Preview    │  │ • AI answers │  │ • Send btn   │  │
│  │ • Upload btn │  │ • Sources    │  │ • Loading    │  │
│  └──────────────┘  └──────────────┘  └──────────────┘  │
└─────────────────────────────────────────────────────────┘
           │                │                │
           └────────────────┴────────────────┘
                    │
            Shared State & API Calls
                    │
        ┌───────────┴───────────┐
        │                       │
        ▼                       ▼
  Error Handling         Success Responses
  • Show alerts         • Update UI
  • Log errors          • Display data
  • Clear inputs        • Refresh state
```

## Technology Stack

```
FrontEnd                 Backend              Storage
────────                 ───────              ───────
React 18          FastAPI               ChromaDB
 │                    │                     │
 ├ Vite             ├ Python 3.8+        └ Vector DB
 ├ JSX              ├ uvicorn              (Embeddings)
 └ CSS3             ├ Pydantic
                    └ CORS
                       
UI Libraries          Processing            AI/ML
──────────           ──────────             ─────
Lucide Icons        LangChain              OpenRouter
CSS Animations      pdfplumber            GPT-3.5-turbo
Glass Morphism      Sentence-Transformers Text Embedding
Responsive Grid    (all-MiniLM-L6-v2)    (Vector search)
```

## Deployment Architecture

```
Production Setup:
┌─────────────────────────────────────────┐
│          Vercel/Netlify                 │
│  (Frontend - React Build)               │
└──────────┬───────────────────────────────┘
           │ HTTPS
           ▼
┌─────────────────────────────────────────┐
│  Heroku/Railway/Render                  │
│  (Backend - FastAPI Server)             │
└──────────┬───────────────────────────────┘
           │
           └─ Persistent Volume
              (ChromaDB Storage)
```

## Request/Response Cycle

```
1. USER ACTION
   └─ User uploads PDF or types query

2. FRONTEND
   └─ Validate & format request
   └─ Show loading state

3. NETWORK
   └─ HTTP POST to backend
   └─ Includes file/query data

4. BACKEND PROCESSING
   ├─ Receive & validate
   ├─ Process data
   ├─ Query AI/Database
   └─ Format response

5. RESPONSE
   └─ JSON back to frontend

6. FRONTEND UPDATE
   └─ Hide loading
   └─ Display results
   └─ Handle errors

7. USER SEES RESULT
   └─ Success ✅ or Error ❌
```

## Environment Variables Flow

```
.env File
  │
  ├─ OPENROUTER_API_KEY ──┐
  │                        │
  └─ CHROMA_DB_DIR ──┐    │
                     │    │
              Backend    │
                │        │
                ├────────┘ (Load at startup)
                │
            Environment Memory
```

---

**This architecture ensures:**
- ✅ Scalability (separate frontend & backend)
- ✅ Performance (vector search optimization)
- ✅ Security (API keys in environment)
- ✅ Maintainability (clear separation of concerns)
- ✅ Extensibility (easy to add features)
