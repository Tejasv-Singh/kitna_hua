import asyncio
import json
import random
import shutil
import subprocess

import pytest
from conftest import ROOT
from fake_sarvam import FakeSarvam

from kitna import sarvam
from kitna.numbers import bazaar, words
from tools import bench, make_clips, setup


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setenv("SARVAM_API_KEY", "test-key-123")

    def use(**kw):
        f = FakeSarvam(**kw)
        monkeypatch.setattr(sarvam, "connection", f.connection)
        monkeypatch.setattr(make_clips, "CLIPS", tmp_path)
        return f
    return use


def test_make_clips(fake, tmp_path):
    fake(audio=b"mp3")
    assert asyncio.run(make_clips.make(["s-69-0", "n-5", "n-6"])) == []
    assert make_clips.write_index() == 3
    assert json.loads((tmp_path / "index.json").read_text()) == ["n-5", "n-6", "s-69-0"]


def test_a_wrong_key_stops_at_the_first_clip(fake):
    f = fake(status=403)
    assert len(asyncio.run(make_clips.make(["s-69-0", "n-5", "n-6"]))) == 1 and len(f.calls) == 1


def test_bench_counts(fake, tmp_path):
    fake(verbatim="उनहत्तर रुपये", transcribe="69 रुपये")
    rows = [asyncio.run(bench.judge(tmp_path / f"{p:g}_x.mp3", p, b"x", "x.mp3", "audio/mpeg")) for p in (69.0, 59.0)]
    assert [r["right"] for r in rows] == [True, False]
    summary = bench.summary(rows)
    assert summary.pop("seconds") < 5
    assert summary == {"clips": 2, "right": "1 of 2 (50%)", "plain": "1 of 2 (50%)", "sure_right": "1 of 2 (50%)"}


def test_bench_can_say_the_sentences_first(fake, monkeypatch, tmp_path):
    f = fake(audio=b"mp3")
    monkeypatch.setattr(bench, "ROOT", tmp_path)
    (tmp_path / "market.tsv").write_text("price\tsentence\n69\tउनहत्तर का है\n73.7\tतिहत्तर रुपये सत्तर पैसे\n", encoding="utf-8")
    for _ in range(2):                  # the second time it uses the files from the first
        folder = asyncio.run(bench.say(tmp_path / "market.tsv", 2))
    assert sorted(p.name for p in folder.iterdir()) == ["69_00.mp3", "73.7_01.mp3"] and len(f.calls) == 2


def test_bench_sentences(fake, monkeypatch, tmp_path, capsys):
    f = fake(pick="n0")
    rows = asyncio.run(bench.sentences(4))
    assert len(rows) == len(f.calls) > 50 and all(r["grammar"] == r["price"] for r in rows)
    assert 0 < sum(r["prism"] == r["price"] for r in rows) < len(rows)      # always picking the first number is not enough
    monkeypatch.setattr(bench, "RESULTS", tmp_path)
    bench.report_sentences(rows)
    assert "When both agree" in capsys.readouterr().out and (tmp_path / "prism.json").exists()


def test_crowd_is_as_quiet_as_asked(monkeypatch):
    rng = random.Random(1)
    voice = [int(8000 * rng.uniform(-1, 1)) for _ in range(16000)]
    monkeypatch.setattr(bench, "pcm", lambda path: [int(3000 * random.Random(f"{path}{i}").uniform(-1, 1)) for i in range(9000)])
    mixed = bench.with_crowd(voice, list("abcdefgh"), 10, random.Random(2))
    crowd = [m - v for m, v in zip(mixed, voice)]
    assert bench.loudness(voice) / bench.loudness(crowd) == pytest.approx(10 ** 0.5, rel=0.02)


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_the_page_says_numbers_like_the_server():
    amounts = [*range(3000), *range(3000, 9_999_999, 7919), 125000, 150000, 175000, 250000, 1250000]
    script = f"""import {{ words, bazaar, useData }} from './numbers.js'; import {{ readFileSync }} from 'fs'
useData(JSON.parse(readFileSync('numbers.json', 'utf8')))
console.log(JSON.stringify({amounts}.map(n => [words(n), words(n, 'roman'), n ? bazaar(n) : null, n ? bazaar(n, 'roman') : null])))"""
    out = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT / "public", capture_output=True, text=True, encoding="utf-8")
    page = json.loads(out.stdout or "[]")
    server = [[words(n), words(n, "roman"), bazaar(n) if n else None, bazaar(n, "roman") if n else None] for n in amounts]
    assert page == server, out.stderr


def test_setup_saves_a_good_key_and_refuses_a_bad_one(fake, tmp_path):
    fake(pick="n1")
    keep, message = setup.check("sk_new_key")
    assert keep and message.endswith("it said ₹69.")
    env = tmp_path / ".env"
    setup.save("sk_new_key", env)
    setup.save("sk_newer_key", env)
    text = env.read_text(encoding="utf-8")
    assert text.count("SARVAM_API_KEY=") == 1 and "SARVAM_API_KEY=sk_newer_key\n" in text and "DAILY_LIMIT" in text
    fake(status=403)
    assert setup.check("sk_wrong")[0] is False
    fake(status=500)
    assert setup.check("sk_offline")[0] is True


def test_setup_from_start_to_end(fake, tmp_path, monkeypatch, capsys):
    f = fake(pick="n1", audio=b"mp3")
    pasted = iter(["\x16 sk_pasted\r\n"])
    monkeypatch.setattr(setup.getpass, "getpass", lambda _: next(pasted))
    monkeypatch.setattr("builtins.input", lambda _: "")
    monkeypatch.setattr(setup, "save", lambda key: saved.append(key))
    monkeypatch.setattr(setup, "starter_clips", lambda: ["s-69-0", "n-5"])
    saved = []
    setup.main()
    assert saved == ["sk_pasted"] and "2 clips are ready" in capsys.readouterr().out
    assert sorted(p.name for p in tmp_path.glob("*.mp3")) == ["n-5.mp3", "s-69-0.mp3"] and len(f.calls) == 3


@pytest.mark.skipif(not shutil.which("node"), reason="needs Node.js")
def test_it_knows_when_they_stop_talking():
    """Frames of 50 ms. The crowd is given in dB below the average voice, whose loudest syllables have a power of 2.2."""
    script = """import { ears } from './ears.js'
const run = (crowd, plan, wobble = 0) => {
  const ear = ears(), base = crowd == null ? 1e-6 : 10 ** (-crowd / 10)
  let i = 0
  for (const [frames, voice] of plan) for (let k = 0; k < frames; k++, i++) {
    const verdict = ear.hear(voice + base * (1 + wobble * Math.sin(i * 1.7)))
    if (verdict) return [verdict, i, ear.loud]
  }
  return ['still listening', i, ear.loud]
}
const talk = [[20, 0], [40, 2.2], [200, 0]], pause = [[2, 0], [20, 2.2], [16, 0], [30, 2.2], [200, 0]]
console.log(JSON.stringify({
  quiet: run(null, talk), market: run(6, talk, .5), louder: run(3, talk, .3), even: run(0, talk, .3), thinking: run(12, pause, .3),
  alone: run(null, [[400, 0]]), crowd_only: run(0, [[400, 0]], .5) }))"""
    out = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT / "public", capture_output=True, text=True, encoding="utf-8")
    r = json.loads(out.stdout or "{}")
    assert r, out.stderr
    for name, talking_ends, loud in (("quiet", 60, False), ("market", 60, False), ("louder", 60, True), ("thinking", 68, False)):
        verdict, at, was_loud = r[name]
        assert verdict == "done" and talking_ends + 20 <= at <= talking_ends + 32 and was_loud == loud, (name, r[name])
    assert r["alone"][0] == r["crowd_only"][0] == "nobody" and r["even"][0] != "done"
