# ResearchMate AI

A local-first AI research workspace built with Flask, Gemini, Pinecone, HTML, CSS, Bootstrap and JavaScript.

## Features in this starter build
- 15 dedicated workspace sections
- Local PDF, DOCX and TXT upload with text extraction
- JSON file storage for local application metadata (no MongoDB or SQL database)
- Gemini-powered research chat and research actions
- Gemini embeddings + Pinecone vector indexing when configured
- Local keyword-search fallback when Pinecone is not configured
- PDF and DOCX report export
- Responsive sidebar and mobile layout

## 1. Requirements
- Windows 10/11
- Python 3.10–3.12 recommended
- A Gemini API key for AI generation
- A Pinecone API key for vector search

Python 3.13/3.14 may have compatibility differences with some packages. If installation fails, use Python 3.12.

## 2. Create a virtual environment (PowerShell)
```powershell
cd path\to\ResearchMate_AI
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Configure environment
```powershell
Copy-Item .env.example .env
notepad .env
```
Add your keys:
- `GEMINI_API_KEY`
- `PINECONE_API_KEY`

The Pinecone index is configured for 3072 dimensions to match `gemini-embedding-001`. If you already have an index with another dimension, create a separate index for this project or update the configuration and embedding model consistently.

## 4. Run locally
```powershell
python app.py
```
Open http://127.0.0.1:5000

## 5. First test
1. Open Settings and check connection status.
2. Upload a text-based PDF, DOCX or TXT document.
3. If Gemini and Pinecone are configured, upload will also embed and index chunks.
4. Open Research Chat and ask a question about your uploaded document.
5. Try Semantic Search, AI Action Center and Report Generator.

## Important notes
- This is a local single-user development build. JSON files are not a safe concurrent multi-user production database.
- Do not expose the Flask development server directly to the internet.
- Scanned PDFs need OCR, which is not included yet.
- Current citations are generated from source context and should be checked against the original document. For publication-quality citations, verify every page reference.
- The report export creates a downloadable PDF or DOCX from content you provide.
- Keep `.env`, uploads and exports private. Never commit API keys or private research documents.
- Pinecone is a vector database; it is not being used as a replacement for a full application database.
