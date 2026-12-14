import fitz
import hashlib
from docx import Document
from pathlib import Path
from werkzeug.utils import secure_filename
from uuid import uuid4
from services.storage_service import Storage, now_iso

ALLOWED = {".pdf", ".docx", ".txt"}

def extract_text(path):
    suffix = Path(path).suffix.lower()
    if suffix == ".pdf":
        doc = fitz.open(path)
        pages = []
        for i, page in enumerate(doc):
            text = page.get_text("text").strip()
            if text:
                pages.append({"page": i + 1, "text": text})
        return pages
    if suffix == ".docx":
        doc = Document(path)
        text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
        return [{"page": 1, "text": text}] if text else []
    if suffix == ".txt":
        text = Path(path).read_text(encoding="utf-8", errors="replace")
        return [{"page": 1, "text": text}] if text.strip() else []
    raise ValueError("Unsupported file type. Upload PDF, DOCX or TXT.")

def chunk_pages(pages, max_chars=3200, overlap=400):
    chunks, current, page_no = [], "", 1
    for page in pages:
        text = page["text"]
        page_no = page["page"]
        start = 0
        while start < len(text):
            part = text[start:start + max_chars]
            if part.strip():
                chunks.append({"text": part, "page": page_no})
            start += max_chars - overlap
    return chunks

def save_upload(file, upload_dir, data_dir):
    if not file or not file.filename:
        raise ValueError("Choose a document first.")
    original = file.filename
    suffix = Path(original).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError("Unsupported file type. Allowed: PDF, DOCX and TXT.")
    contents = file.read()
    file.stream.seek(0)
    content_hash = hashlib.sha256(contents).hexdigest()
    documents = Storage.all(data_dir, "documents")
    for existing in documents:
        existing_path = Path(upload_dir) / existing.get("stored_name", "")
        if not existing_path.is_file() or existing_path.stat().st_size != len(contents):
            continue
        saved_hash = existing.get("content_hash")
        if not saved_hash:
            saved_hash = hashlib.sha256(existing_path.read_bytes()).hexdigest()
            existing["content_hash"] = saved_hash
            Storage.save_all(data_dir, "documents", documents)
        if saved_hash == content_hash:
            return {**existing, "_duplicate": True}
    doc_id = str(uuid4())
    safe = secure_filename(original) or f"document{suffix}"
    stored_name = f"{doc_id}_{safe}"
    target = Path(upload_dir) / stored_name
    file.save(target)
    pages = extract_text(target)
    if not pages:
        target.unlink(missing_ok=True)
        raise ValueError("No readable text was found. Scanned PDFs may need OCR.")
    chunks = chunk_pages(pages)
    item = {
        "id": doc_id, "name": original, "stored_name": stored_name,
        "extension": suffix, "size": target.stat().st_size,
        "content_hash": content_hash,
        "pages": len(pages), "chunks": len(chunks), "status": "Extracted",
        "created_at": now_iso(), "preview": pages[0]["text"][:500],
        "page_text": pages, "chunk_data": chunks
    }
    Storage.add(data_dir, "documents", item)
    return item
