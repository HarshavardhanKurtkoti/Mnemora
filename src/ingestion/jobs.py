"""Single-process durable queue. Wake on submit or restart, never poll an idle database."""
import logging
from threading import Event, Lock, Thread
from time import time
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy import Column, Float, Integer, LargeBinary, String
from sqlalchemy.orm import Session, deferred

from src.api.access import Access, access
from src.api.controllers.rag_controller import collection_index
from src.api.utils.response import success_response
from src.config.database import Base, get_db
from src.ingestion.indexing import index_document, read_upload

router = APIRouter(prefix="/ingest/jobs")
logger = logging.getLogger(__name__)
MAX_ATTEMPTS = 3
ACTIVE = ("queued", "running", "retrying")
admission = Lock()


class Job(Base):
    __tablename__ = "ingestion_jobs"
    id = Column(String(32), primary_key=True)
    workspace = Column(String(32), nullable=False)
    filename = Column(String(255), nullable=False)
    payload = deferred(Column(LargeBinary))
    status = Column(String(16), nullable=False)
    attempts = Column(Integer, nullable=False)
    created = Column(Float, nullable=False)
    available = Column(Float, nullable=False)
    error = Column(String(200))
    chunks = Column(Integer)

    def public(self):
        return dict(id=self.id, filename=self.filename, status=self.status,
                    attempts=self.attempts, created=self.created, error=self.error, chunks=self.chunks)


@router.post("")
def enqueue(request: Request, file: UploadFile = File(...), db: Session = Depends(get_db)):
    name, payload = read_upload(file)
    workspace = access().workspace
    with admission:
        pending = db.query(Job).filter(Job.status.in_(ACTIVE))
        own = pending.filter(Job.workspace == workspace)
        if own.filter(Job.filename == name).first():
            raise HTTPException(409, "This filename is already queued")
        if own.count() >= 4 or pending.count() >= 12:
            raise HTTPException(429, "Upload queue full. Try again after a job completes.")
        now = time()
        job = Job(id=uuid4().hex, workspace=workspace, filename=name, payload=payload,
                  status="queued", attempts=0, created=now, available=now)
        data = job.public()
        db.add(job)
        db.commit()
    request.app.state.worker.wake.set()
    return success_response(data, status_code=202)


@router.get("")
def recent(db: Session = Depends(get_db)):
    own = db.query(Job).filter_by(workspace=access().workspace)
    # Keep outstanding work visible even after newer jobs finish.
    rows = own.order_by(Job.status.in_(ACTIVE).desc(), Job.created.desc()).limit(12)
    return success_response([row.public() for row in rows])


@router.get("/{job_id}")
def detail(job_id: str, db: Session = Depends(get_db)):
    row = db.query(Job).filter_by(workspace=access().workspace, id=job_id).first()
    if not row:
        raise HTTPException(404, "Job not found")
    return success_response(row.public())


def process(workspace, name, payload, job_id):
    index = collection_index(Access(workspace, "editor").collection)
    return index_document(name, payload, index.vector_store, index.bm25_store, job_id)


class Worker:
    def __init__(self, sessions, handler=process):
        self.sessions = sessions
        self.handler = handler
        self.wake = Event()
        self.stopping = Event()
        self.thread = Thread(target=self.run, daemon=True, name="ingestion")

    def close(self):
        self.stopping.set()
        self.wake.set()
        self.thread.join(timeout=5)

    def recover(self):
        # Only one API process owns this queue. In-flight rows survived a shutdown.
        with self.sessions() as db:
            db.query(Job).filter_by(status="running").update(
                {"status": "retrying", "available": time()})
            db.commit()

    def step(self):
        """Return seconds until next work, or None to sleep until signalled."""
        with self.sessions() as db:
            job = (db.query(Job).filter(Job.status.in_(("queued", "retrying")))
                   .order_by(Job.available, Job.created).first())
            if job is None:
                return None
            delay = job.available - time()
            if delay > 0:
                return delay
            if job.attempts >= MAX_ATTEMPTS:
                job.status, job.error, job.payload = "failed", "Worker interrupted repeatedly.", None
                db.commit()
                return 0
            job.status = "running"
            job.attempts += 1
            args = job.workspace, job.filename, job.payload, job.id
            db.commit()
        # Release the database connection before parsing and embedding.
        chunks = error = None
        try:
            chunks = self.handler(*args)["chunks_processed"]
        except HTTPException as exc:
            error = str(exc.detail)
        except Exception as exc:
            logger.warning("Ingestion job %s encountered %s", args[-1], type(exc).__name__)
        with self.sessions() as db:
            job = db.get(Job, args[-1])
            if chunks is not None:
                job.status, job.chunks = "completed", chunks
            elif error or job.attempts >= MAX_ATTEMPTS:
                job.status, job.error = "failed", error or "Indexing unavailable. Please upload again."
            else:
                job.status = "retrying"
                job.available = time() + 2 ** job.attempts
            if job.status in ("failed", "completed"):
                job.payload = None
            db.commit()
        return 0

    def run(self):
        recover = True
        while not self.stopping.is_set():
            self.wake.clear()
            try:
                if recover:
                    self.recover()
                    recover = False
                delay = self.step()
            except Exception as exc:
                logger.error("Queue unavailable (%s). Retrying.", type(exc).__name__)
                recover, delay = True, 10
            self.wake.wait(delay)
