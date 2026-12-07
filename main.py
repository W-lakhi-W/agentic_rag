from fastapi import FastAPI
import os
from auth.router import auth_routes
from rag.router import rag_routes
from auth.db import Base, engine, ensure_schema
from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:5173",
]
frontend_url = os.getenv("FRONTEND_URL")
if frontend_url:
    origins.append(frontend_url.rstrip("/"))

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_origin_regex=r"https://[a-z0-9-]+\.vercel\.app",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
async def health():
    return {"status": "ok"}

Base.metadata.create_all(bind=engine)
ensure_schema()
app.include_router(auth_routes)
app.include_router(rag_routes)