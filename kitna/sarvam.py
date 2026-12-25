"""The three Sarvam products this app uses.

    Saaras   hears the shopkeeper, twice: once word for word, once with numbers as digits
    Prism    picks the price when a sentence has several numbers
    Bulbul   speaks the shopkeeper's lines and says a price back
"""
import asyncio
import base64
import contextlib
import logging
import os

import httpx
from sarvamai import AsyncSarvamAI
from sarvamai.core.api_error import ApiError

from .numbers import indian

log = logging.getLogger("kitna")
VOICES = "roopa_hi_market,tarun_hi_sales,sanchita_hi_market,aditya_hi_sales"
NUMBER_VOICE = "ishita_hi_numbers"
KEYTERMS = ["सवा", "डेढ़", "ढाई", "पौने", "साढ़े", "उनतीस", "उनतालीस", "उनचास", "उनसठ", "उनहत्तर", "उनासी", "नवासी",
            "निन्यानवे", "साठ", "सत्तर", "सत्रह", "सतहत्तर", "पचपन", "पचास", "पचासी", "पचहत्तर", "रुपये", "पाव", "दर्जन"]


class Trouble(Exception):
    """Something the visitor should be told about. kind is one of: off, key, busy, down"""

    def __init__(self, kind, detail=""):
        super().__init__(detail)
        self.kind = kind


def ready():
    return bool(os.getenv("SARVAM_API_KEY"))


def connection():
    return httpx.AsyncClient(timeout=20)


@contextlib.asynccontextmanager
async def client():
    if not ready():
        raise Trouble("off", "SARVAM_API_KEY is not set")
    async with connection() as http:
        yield AsyncSarvamAI(api_subscription_key=os.environ["SARVAM_API_KEY"], httpx_client=http)


async def _ask(call):
    try:
        return await call
    except ApiError as e:
        kind = "key" if e.status_code in (401, 403) else "busy" if e.status_code in (402, 429) else "down"
        raise Trouble(kind, f"Sarvam answered {e.status_code}: {str(e.body)[:300]}") from e
    except httpx.HTTPError as e:
        raise Trouble("down", f"{type(e).__name__}: {e}") from e


async def hear(audio, language="hi-IN", name="price.wav", kind="audio/wav"):
    """Returns (word for word, with digits). For languages other than Hindi only the second is used."""
    extra = {"keyterms": KEYTERMS} if os.getenv("STT_KEYTERMS") == "1" and language == "hi-IN" else {}

    async def once(sarvam, mode):
        r = await _ask(sarvam.speech_to_text.transcribe(
            file=(name, audio, kind), model="saaras:v4", mode=mode, language_code=language, **extra))
        return r.transcript or ""

    if language != "hi-IN":
        async with client() as sarvam:
            return "", await once(sarvam, "transcribe")
    modes = "verbatim", "transcribe"
    async with client() as sarvam:
        both = await asyncio.gather(*(once(sarvam, m) for m in modes), return_exceptions=True)
        for i, other in (0, 1), (1, 0):
            if both[other] and isinstance(both[other], str) and (not both[i] or getattr(both[i], "kind", "") == "down"):
                log.warning("The %s transcript was missing (%s). Asking once more.", modes[i], both[i] or "empty")
                both[i] = (await asyncio.gather(once(sarvam, modes[i]), return_exceptions=True))[0]
    if all(isinstance(r, Exception) for r in both):
        raise both[0]
    return tuple("" if isinstance(r, Exception) else r for r in both)


async def choose(text, amounts):
    """Ask Prism which of the numbers is the price. Returns (position in amounts or None, probability)."""
    options = {f"n{i}": f"₹{indian(a.value)}, the number at place {i + 1} in the sentence" for i, a in enumerate(amounts)}
    options["none"] = "The shopkeeper has not named a price"
    async with client() as sarvam:
        r = await _ask(sarvam.decisions.create(
            model="sarvam-prism",
            state={"shopkeeper_said": text, "numbers_in_order": [indian(a.value) for a in amounts]},
            questions={"price": {
                "type": "choice",
                "instructions": "A customer at an Indian market asked for the price. Which amount of money must the "
                                "customer pay now? Ignore quantities, weights and times. If a total is given, choose "
                                "the total. If the price was lowered, choose the last offer.",
                "criteria": options}}))
    answer = r.answers["price"]
    place = None if answer.choice == "none" else int(answer.choice[1:])
    return place, answer.probabilities.get(answer.choice, answer.confidence)


async def speak(text, voice=None, pace=1.0):
    """Returns an mp3. voice is a number that picks one of the shopkeeper voices; None means the number voice."""
    if voice is None:
        speaker = os.getenv("NUMBER_VOICE") or NUMBER_VOICE
    else:
        voices = (os.getenv("SHOP_VOICES") or VOICES).split(",")
        speaker = voices[voice % len(voices)].strip()
    async with client() as sarvam:
        r = await _ask(sarvam.text_to_speech.convert(
            text=text, language_code="hi-IN", model=os.getenv("TTS_MODEL") or "bulbul:v4-flash", speaker=speaker,
            pace=pace, speech_sample_rate=24000, output_audio_codec="mp3"))
    return base64.b64decode(r.audios[0])
