from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import HTTPException, UploadFile

from src.ingestion.chunking import ChunkingService
from src.ingestion.loaders import DocumentLoaderService

MAX_BYTES = 10 * 1024 * 1024


def read_upload(file: UploadFile):
    name = (file.filename or "").strip()
    if not name or len(name) > 255 or any(ch in name for ch in "/\\\0\r\n"):
        raise HTTPException(400, "Invalid filename")
    if Path(name).suffix.lower() not in {".txt", ".md", ".pdf"}:
        raise HTTPException(415, "Upload a PDF, Markdown or text file")
    content = file.file.read(MAX_BYTES + 1)
    if not content:
        raise HTTPException(422, "The file is empty")
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "File exceeds 10 MiB")
    return name, content


def index_document(name, content, vector, sparse, job_id=None):
    with TemporaryDirectory() as directory:
        path = Path(directory) / ("upload" + Path(name).suffix.lower())
        path.write_bytes(content)
        try:
            docs = DocumentLoaderService.load_any(str(path))
        except Exception as exc:
            raise HTTPException(422, "Cannot read this file. Check its format and encoding.") from exc
    for doc in docs:
        doc.metadata.update(source=name, document_id=name)
    chunks = ChunkingService.chunk_documents(docs)
    if len(chunks) > 256:
        raise HTTPException(413, "Document exceeds 256 passages. Split it into smaller files.")
    if not chunks:
        raise HTTPException(422, "No text found in this document")
    timestamp = datetime.now(timezone.utc).isoformat()
    for doc in chunks:
        doc.metadata.update(indexed_at=timestamp, size_bytes=len(content), job_id=job_id,
                            token_count=ChunkingService.tiktoken_len(doc.page_content))
    with sparse.ingest_lock:
        if sparse.contains(name):
            if not job_id or not sparse.completed(name, job_id, len(chunks)):
                raise HTTPException(409, "A document with this filename already exists")
        else:
            vector.add_documents(chunks, job_id=job_id)
            sparse.add_documents(chunks)
    return {"chunks_processed": len(chunks),
            "tokens_processed": sum(doc.metadata["token_count"] for doc in chunks)}
