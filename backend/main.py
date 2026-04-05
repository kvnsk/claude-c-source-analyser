"""C Source Analyzer API."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database import init_db
from core.tools import available_analyzers, clang_binary
from routes import analysis

app = FastAPI(title="C Source Analyzer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:3000",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(analysis.router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/api/health")
def health():
    tools = available_analyzers()
    return {
        "status": "ok",
        "available_tools": [k for k, v in tools.items() if v],
        "tools_status": tools,
        "clang_command": clang_binary(),
    }
