"""HTTP API for the Ada chat service."""
import asyncio
import hmac
import os
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

import chat

API_KEY = os.getenv("API_KEY", "")


def require_api_key(x_api_key: str | None = Header(default=None, alias="X-API-Key")):
    if (
        not API_KEY
        or x_api_key is None
        or not hmac.compare_digest(x_api_key.encode(), API_KEY.encode())
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not API_KEY.strip():
        raise RuntimeError("API_KEY muss in der .env-Datei gesetzt sein.")
    await asyncio.to_thread(chat.initialize)
    yield


app = FastAPI(
    title="Memnetik Chat API",
    lifespan=lifespan,
    dependencies=[Depends(require_api_key)],
    docs_url=None,
    redoc_url=None,
    openapi_url=None,
)


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12_000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12_000)
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)
    session_id: UUID | None = None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat")
def chat_endpoint(request: ChatRequest):
    history = [message.model_dump() for message in request.history]
    session_id = str(request.session_id) if request.session_id else None
    return {"answer": chat.answer(request.message, history, session_id)}
