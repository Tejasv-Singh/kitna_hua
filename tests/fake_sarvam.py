"""A stand-in for Sarvam's servers, so tests are free and need no key. It is never used by the app itself."""
import base64
import json

import httpx


class FakeSarvam:
    def __init__(self, verbatim="", transcribe="", pick=None, probability=0.95, status=200, audio=b"ID3fake"):
        self.verbatim, self.transcribe, self.pick = verbatim, transcribe, pick
        self.probability, self.status, self.audio = probability, status, audio
        self.calls = []

    def connection(self):
        return httpx.AsyncClient(transport=httpx.MockTransport(self.answer))

    async def answer(self, request):
        body = await request.aread()
        path = request.url.path
        self.calls.append((path, body))
        status = self.status.get(path.rsplit("/", 1)[-1], 200) if isinstance(self.status, dict) else self.status
        if status != 200:
            return httpx.Response(status, json={"error": {"message": "no", "code": "x", "request_id": "r"}})
        if path.endswith("speech-to-text"):
            word_for_word = b"verbatim" in body
            return httpx.Response(200, json={"request_id": "r", "language_code": "hi-IN",
                                             "transcript": self.verbatim if word_for_word else self.transcribe})
        if path.endswith("text-to-speech"):
            return httpx.Response(200, json={"request_id": "r", "audios": [base64.b64encode(self.audio).decode()]})
        options = json.loads(body)["questions"]["price"]["criteria"]
        choice = self.pick if self.pick in options else next(iter(options))
        rest = (1 - self.probability) / max(1, len(options) - 1)
        return httpx.Response(200, json={
            "id": "x", "object": "decision", "created": 1, "model": "sarvam-prism",
            "answers": {"price": {"type": "choice", "choice": choice, "confidence": self.probability,
                                  "probabilities": {o: self.probability if o == choice else rest for o in options}}},
            "usage": {"input_tokens": 10, "output_tokens": 0, "total_tokens": 10}})
