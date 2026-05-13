import os
import uuid
from typing import Optional

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

N8N_WEBHOOK_URL = os.environ.get(
    "N8N_WEBHOOK_URL",
    "http://localhost:5678/webhook/ai-text-processing",
)
SCRAPE_TIMEOUT = int(os.environ.get("SCRAPE_TIMEOUT", "15"))
SCRAPE_MAX_CHARS = int(os.environ.get("SCRAPE_MAX_CHARS", "6000"))

app = FastAPI(title="AI Text Processing Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ProcessRequest(BaseModel):
    email: str
    text: Optional[str] = None
    url: Optional[str] = None


def scrape_url(url: str) -> str:
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=SCRAPE_TIMEOUT)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    for tag in soup(["script", "style", "noscript", "header", "footer", "nav", "form"]):
        tag.decompose()

    text = soup.get_text(separator="\n")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    cleaned = "\n".join(lines)

    if not cleaned:
        raise ValueError("Could not extract any text from the page.")

    return cleaned[:SCRAPE_MAX_CHARS]


@app.get("/")
def health():
    return {
        "status": "ok",
        "service": "AI Text Processing Backend",
        "n8n_webhook_configured": bool(N8N_WEBHOOK_URL),
    }


@app.post("/process")
def process(req: ProcessRequest):
    if not req.email or "@" not in req.email:
        raise HTTPException(status_code=400, detail="A valid email is required.")

    text = req.text.strip() if req.text else ""

    if req.url and not text:
        try:
            text = scrape_url(req.url.strip())
        except requests.RequestException as e:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to fetch the URL: {e}",
            )
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    if not text:
        raise HTTPException(
            status_code=400,
            detail="You must provide either 'text' or a valid 'url'.",
        )

    session_id = uuid.uuid4().hex[:12]

    payload = {
        "email": req.email.strip(),
        "text": text,
        "session_id": session_id,
    }

    try:
        n8n_response = requests.post(N8N_WEBHOOK_URL, json=payload, timeout=30)
        n8n_response.raise_for_status()
    except requests.RequestException as e:
        raise HTTPException(
            status_code=502,
            detail=f"n8n webhook call failed: {e}",
        )

    return {
        "session_id": session_id,
        "status": "processing",
        "message": (
            "Workflow triggered. The summary and key points will be saved to "
            "the Google Sheet and emailed to you shortly."
        ),
    }
