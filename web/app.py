"""FastAPI web server for BinanceIQ agent."""

import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from agent.core import BinanceIQAgent

app = FastAPI(title="BinanceIQ")

STATIC_DIR = Path(__file__).parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Single agent instance per server
agent = BinanceIQAgent()


class QueryRequest(BaseModel):
    message: str


@app.get("/", response_class=HTMLResponse)
async def index():
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


@app.post("/api/chat")
async def chat(req: QueryRequest):
    try:
        response = agent.query(req.message)
        return JSONResponse({
            "response": response,
            "tool_calls": agent.get_tool_calls_count(),
        })
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/reset")
async def reset():
    agent.reset()
    return JSONResponse({"status": "ok"})
