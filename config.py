import os
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

# Vercel's function bundle is read-only. Its /tmp directory is writable, but
# contents there are temporary and are not shared between function instances.
if os.getenv("VERCEL") == "1":
    RUNTIME_DIR = Path(os.getenv("VERCEL_TMP_DIR", "/tmp/researchmate-ai"))
else:
    RUNTIME_DIR = BASE_DIR

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "local-dev-change-me")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH_MB", "20")) * 1024 * 1024
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    GEMINI_EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
    PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
    PINECONE_INDEX_NAME = os.getenv("PINECONE_INDEX_NAME", "researchmate-index")
    PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
    PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")
    BASE_DIR = BASE_DIR
    DATA_DIR = RUNTIME_DIR / "data"
    UPLOAD_DIR = RUNTIME_DIR / "uploads"
    EXPORT_DIR = RUNTIME_DIR / "exports"
