import io
import json
import wave

import pytest
from fake_sarvam import FakeSarvam
from fastapi.testclient import TestClient

import main
from kitna import guard, sarvam
from kitna.phrases import SETS, clip, starter_clips
from tools.make_data import data


def wav(seconds=2, rate=16000, channels=1):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(channels), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(b"\1\0" * int(seconds * rate) * channels)
    return out.getvalue()


@pytest.fixture
def web(monkeypatch, tmp_path):
    for name in ("TTS_MODEL", "SHOP_VOICES", "NUMBER_VOICE", "STT_KEYTERMS"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-123")
    monkeypatch.setattr(main, "CLIPS", tmp_path)
    monkeypatch.setattr(main, "limits", main.Limits(1000, 1000, 1000))
    main.made.clear()

    def use(**kw):
        fake = FakeSarvam(**kw)
        monkeypatch.setattr(sarvam, "connection", fake.connection)
        return TestClient(main.app), fake
    return use


def hear(client, audio=None, **data):
    return client.post("/api/hear", files={"audio": ("a.wav", audio or wav(), "audio/wav")}, data=data)


def test_two_readings_that_agree_are_sure(web):
    client, fake = web(verbatim="टमाटर, उनहत्तर रुपये किलो", transcribe="टमाटर, 69 रुपये किलो")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["alternative"], r["prism"]) == (69, True, None, False)
    assert (r["hindi"], r["roman"], r["unit"]["label"]) == ("उनहत्तर", "unhattar", "a kilo")
    assert r["tip"].startswith("un- means one less")
    assert sorted(b"verbatim" in body for _, body in fake.calls) == [False, True]


def test_two_readings_that_differ_ask_you_to_check(web):
    client, _ = web(verbatim="उनसठ रुपये", transcribe="69 रुपये")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["alternative"]) == (59, False, 69)


def test_prism_picks_the_price(web):
    client, fake = web(verbatim="सत्तर का है, आपके लिए साठ", transcribe="70 का है, आपके लिए 60", pick="n1")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["prism"]) == (60, True, True)
    path, body = fake.calls[-1]
    sent = json.loads(body)
    assert path == "/v2/systemone" and sent["model"] == "sarvam-prism"
    assert list(sent["questions"]["price"]["criteria"]) == ["n0", "n1", "none"]


TWO_PRICES = {"verbatim": "सत्तर का है, आपके लिए साठ", "transcribe": "70 का है, आपके लिए 60"}


def test_unsure_prism_does_not_overrule_the_grammar(web):
    client, _ = web(**TWO_PRICES, pick="n0", probability=0.4)
    r = hear(client).json()
    assert (r["price"], r["sure"]) == (60, False)


def test_when_prism_and_the_grammar_differ_you_have_to_check(web):
    client, _ = web(**TWO_PRICES, pick="n0")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["alternative"]) == (70, False, 60)


def test_weights_and_counts_are_never_offered_as_the_price(web):
    client, fake = web(verbatim="दो किलो ले लो, उनहत्तर लगेगा", transcribe="2 किलो ले लो, 69 लगेगा")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["prism"], len(fake.calls)) == (69, True, False, 2)


def test_prism_can_say_there_is_no_price(web):
    client, _ = web(verbatim="दो मिनट, तीन लोग हैं", transcribe="2 मिनट, 3 लोग हैं", pick="none")
    assert hear(client).json()["price"] is None


def test_works_when_prism_is_down(web):
    client, _ = web(**TWO_PRICES, status={"systemone": 503})
    r = hear(client).json()
    assert (r["price"], r["sure"]) == (60, False)


def test_damaged_words_give_way_to_the_digits(web):
    client, _ = web(verbatim="भैया रेलवे स्टेशन के ॲलसो चालीस", transcribe="भैया रेलवे स्टेशन के 140")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["alternative"]) == (140, False, 40)


def test_a_missing_reading_is_asked_for_again(web, monkeypatch):
    client, fake = web(verbatim="", transcribe="69 रुपये")
    real = fake.answer

    async def second_time_lucky(request):
        answer = await real(request)
        if len(fake.calls) == 2:
            fake.verbatim = "उनहत्तर रुपये"
        return answer
    monkeypatch.setattr(fake, "answer", second_time_lucky)
    r = hear(client).json()
    assert (r["price"], r["sure"], len(fake.calls)) == (69, True, 3)


def test_price_only_in_the_digit_reading(web):
    client, _ = web(verbatim="दो किलो उनहतूतर", transcribe="2 किलो 69 रुपये", pick="n1")
    assert hear(client).json()["price"] == 69


def test_quarter_prices_and_pav(web):
    client, _ = web(verbatim="पौने दो सौ रुपये", transcribe="पौने 200 रुपये")
    r = hear(client).json()
    assert (r["price"], r["sure"], r["shop"]) == (175, True, "paune do sau")
    client, _ = web(verbatim="बीस रुपये पाव", transcribe="20 रुपये पाव")
    assert hear(client).json()["unit"]["per_kilo"] == 80


def test_other_languages_use_digits_and_never_claim_to_be_sure(web):
    client, fake = web(transcribe="தக்காளி 69 ரூபாய்")
    r = hear(client, language="ta-IN").json()
    assert (r["price"], r["sure"], len(fake.calls)) == (69, False, 1)


def test_nothing_said(web):
    client, _ = web(verbatim="", transcribe="")
    assert hear(client).json() == {"price": None, "heard": [{"text": "", "kind": None}], "seconds": pytest.approx(0, abs=5)}


@pytest.mark.parametrize("audio", [b"not audio", wav(20), wav(0.05), wav(channels=2)])
def test_bad_audio_never_reaches_sarvam(web, audio):
    client, fake = web()
    r = hear(client, audio)
    assert (r.status_code, r.json(), fake.calls) == (422, {"error": "audio"}, [])


@pytest.mark.parametrize("status,kind", [(403, "key"), (429, "busy"), (402, "busy"), (500, "down")])
def test_sarvam_errors_become_plain_ones(web, status, kind):
    client, _ = web(status=status)
    r = hear(client)
    assert r.json() == {"error": kind} and r.status_code >= 400


def test_one_failed_reading_is_not_fatal(web, monkeypatch):
    client, fake = web(verbatim="उनहत्तर रुपये", transcribe="69 रुपये")
    real = fake.answer

    async def flaky(request):
        body = await request.aread()
        if b"verbatim" not in body and request.url.path.endswith("speech-to-text"):
            fake.status = 500
        else:
            fake.status = 200
        return await real(request)
    monkeypatch.setattr(fake, "answer", flaky)
    r = hear(client).json()
    assert (r["price"], r["sure"]) == (69, False)


def test_no_key(web, monkeypatch):
    client, _ = web()
    monkeypatch.delenv("SARVAM_API_KEY")
    assert client.get("/api/status").json() == {"live": False}
    assert hear(client).json() == {"error": "off"}
    assert client.get("/api/clip/n-69").status_code == 503


def test_clips_are_made_once(web):
    client, fake = web(audio=b"mp3 bytes")
    for _ in range(2):
        r = client.get("/api/clip/s-69-0")
        assert (r.content, r.headers["content-type"]) == (b"mp3 bytes", "audio/mpeg")
    assert len(fake.calls) == 1
    sent = json.loads(fake.calls[0][1])
    assert (sent["text"], sent["model"]) == ("टमाटर, उनहत्तर रुपये किलो।", "bulbul:v4-flash")


@pytest.mark.parametrize("bad", ["x", "s-69", "s-0-0", "s-69-8", "n-12345678", "..%2F..%2F.env", "n-69.mp3"])
def test_only_known_clips(web, bad):
    client, fake = web()
    assert client.get(f"/api/clip/{bad}").status_code == 404 and not fake.calls


def test_limits():
    q = main.Limits(per_minute=2, per_day=3, everyone_per_day=4)
    assert [q.allow("a", t) for t in (0.1, 1, 2)] == [True, True, False]
    assert q.allow("a", 100) and not q.allow("a", 200)
    assert q.allow("b", 201) and not q.allow("c", 202)
    assert q.allow("c", 90_000)


def test_typed(web):
    client, _ = web()
    assert client.post("/api/read", json={"text": "paune do sau"}).json()["price"] == 175
    assert client.post("/api/read", json={"text": "x" * 500}).status_code == 422


def test_home_page_and_data(web):
    client, _ = web()
    assert client.get("/").status_code == 200
    assert client.get("/numbers.json").json() == json.loads(json.dumps(data())), "run python tools/make_data.py"


def test_every_starter_clip_is_valid():
    ids = starter_clips()
    assert all(clip(i) for i in ids) and len(ids) == len(set(ids))
    used = {c for s in data()["sets"] for c in s["clips"]} | set(data()["test"])
    assert used <= set(ids) and {s["key"] for s in SETS} == {"everyday", "un", "alike", "quarters", "all"}


def test_guard_finds_secrets(tmp_path, monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    monkeypatch.delenv("TTS_MODEL", raising=False)
    (tmp_path / ".env").write_text("SARVAM_API_KEY=sk_secret_1\nTTS_MODEL=hidden:model\n")
    (tmp_path / "ok.md").write_text("nothing here")
    assert guard.leaks(tmp_path) == []
    (tmp_path / "notes.md").write_text("hidden:model and sk_secret_1")
    assert len(guard.leaks(tmp_path)) == 2
