"""Kitna Hua? The server.

    python -m uvicorn main:app          then open http://localhost:8000
"""
import io
import logging
import os
import pathlib
import time
import wave
from collections import defaultdict, deque

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, Request, Response, UploadFile
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = pathlib.Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

from kitna import sarvam
from kitna.answer import understand
from kitna.phrases import clip

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("kitna")
app = FastAPI(title="Kitna Hua?", docs_url=None, redoc_url=None, openapi_url=None)

ON_VERCEL = bool(os.getenv("VERCEL"))
CLIPS = ROOT / "public" / "clips"
MAX_SECONDS, MAX_BYTES = 12, 600_000
LANGUAGES = {"hi-IN", "en-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "od-IN", "pa-IN", "ta-IN", "te-IN"}
STATUS = {"off": 503, "key": 503, "busy": 429, "down": 502}


class Limits:
    """Keeps a public demo from using up the credits. Counts live in memory, so each server has its own."""

    def __init__(self, per_minute, per_day, everyone_per_day):
        self.per_minute, self.per_day, self.everyone = per_minute, per_day, everyone_per_day
        self.seen, self.all = defaultdict(deque), deque()

    def allow(self, who, now=None):
        now = now or time.time()
        mine = self.seen[who]
        for q in (mine, self.all):
            while q and q[0] < now - 86_400:
                q.popleft()
        if (len(self.all) >= self.everyone or len(mine) >= self.per_day
                or sum(t > now - 60 for t in mine) >= self.per_minute):
            return False
        mine.append(now)
        self.all.append(now)
        return True


limits = Limits(12, 150, int(os.getenv("DAILY_LIMIT") or 800))


def visitor(request):
    return request.headers.get("x-real-ip") or (request.client.host if request.client else "?")


def problem(kind, status):
    return JSONResponse({"error": kind}, status_code=status)


@app.exception_handler(sarvam.Trouble)
async def trouble(_, e):
    log.error("%s: %s", e.kind, e)
    return problem(e.kind, STATUS[e.kind])


@app.get("/api/status")
def status():
    return {"live": sarvam.ready()}


@app.post("/api/hear")
async def hear(request: Request, audio: UploadFile = File(), language: str = Form("hi-IN")):
    """A few seconds of a shopkeeper talking -> the price."""
    if language not in LANGUAGES:
        return problem("language", 422)
    data = await audio.read(MAX_BYTES + 1)
    try:
        with wave.open(io.BytesIO(data)) as w:
            seconds = w.getnframes() / w.getframerate()
            good = w.getnchannels() == 1 and w.getsampwidth() == 2
    except (wave.Error, EOFError, ZeroDivisionError):
        good = False
    if not good or len(data) > MAX_BYTES or not 0.2 <= seconds <= MAX_SECONDS:
        return problem("audio", 422)
    if not sarvam.ready():
        return problem("off", 503)
    if not limits.allow(visitor(request)):
        return problem("busy", 429)
    start = time.perf_counter()
    spoken, digits = await sarvam.hear(data, language)
    answer = await understand(spoken, digits)
    return {**answer, "seconds": round(time.perf_counter() - start, 2)}


class Typed(BaseModel):
    text: str = Field(max_length=200)


@app.post("/api/read")
async def read_typed(request: Request, typed: Typed):
    """The same, for a sentence typed in words. "paune do sau" -> 175"""

    async def choose(text, amounts):
        if not limits.allow(visitor(request)):
            raise sarvam.Trouble("busy")
        return await sarvam.choose(text, amounts)

    answer = await understand(typed.text, typed.text, choose)
    return answer


made = {}       # clips made since the server started, for hosts where files cannot be written


@app.get("/api/clip/{clip_id}")
async def get_clip(request: Request, clip_id: str):
    said = clip(clip_id)
    if said is None:
        return problem("clip", 404)
    file = CLIPS / f"{clip_id}.mp3"
    data = made.get(clip_id) or (file.read_bytes() if file.exists() else None)
    if data is None:
        if not sarvam.ready():
            return problem("off", 503)
        if not limits.allow(visitor(request)):
            return problem("busy", 429)
        data = await sarvam.speak(*said)
        if ON_VERCEL:
            made[clip_id] = data
        else:
            CLIPS.mkdir(parents=True, exist_ok=True)
            file.write_bytes(data)
    return Response(data, media_type="audio/mpeg", headers={"Cache-Control": "public, max-age=86400, s-maxage=31536000"})


if ON_VERCEL:       # there, public/ is served by the CDN before a request ever gets here
    @app.get("/")
    def home():
        return RedirectResponse("/index.html")
else:
    app.mount("/", StaticFiles(directory=ROOT / "public", html=True))
