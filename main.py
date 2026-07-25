"""
KSP Intelligent Conversational AI — FastAPI application entrypoint.
"""
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app.routers import (
    auth, crime_records, fir, missing_persons, stolen_vehicles,
    analytics, chatbot, admin, notifications, reports,
)

# Create tables if they don't exist (for demo/dev; use Alembic migrations in production)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="KSP Intelligent Conversational AI - Crime Database",
    description="Natural-language interface to the Karnataka State Police crime database, "
                "powered by RAG + Claude, with full CRUD, analytics, and RBAC.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    response.headers["X-Process-Time-Ms"] = str(round((time.time() - start) * 1000, 2))
    return response


app.include_router(auth.router)
app.include_router(crime_records.router)
app.include_router(fir.router)
app.include_router(missing_persons.router)
app.include_router(stolen_vehicles.router)
app.include_router(analytics.router)
app.include_router(chatbot.router)
app.include_router(admin.router)
app.include_router(notifications.router)
app.include_router(reports.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "KSP Intelligent Conversational AI",
        "status": "online",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health():
    return {"status": "healthy"}
