from fastapi import FastAPI
from auth.router import auth_routes
from rag.router import rag_routes
from auth.db import Base, engine, ensure_schema
from fastapi.middleware.cors import CORSMiddleware

origins = [
    "http://localhost:5173",
]

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)
ensure_schema()
app.include_router(auth_routes)
app.include_router(rag_routes)