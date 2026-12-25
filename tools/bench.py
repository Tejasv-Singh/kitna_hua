"""How often does the app get the price right? Runs recordings through exactly the same code as the app.

    python tools/bench.py                            the app's own voice clips (run make_clips.py first)
    python tools/bench.py --noise 5                  the same with a crowd talking, 5 dB quieter than the shopkeeper
    python tools/bench.py --folder recordings        real people. Start each file name with the price: 69_aman.m4a
    python tools/bench.py --say tests/market.tsv     whole sentences: the app's voices say them first, then it listens
    python tools/bench.py --sentences                no audio: how good is Prism on its own in tricky sentences?
    python tools/bench.py --limit 10                 a cheap first try

Scores go to results/<name>.json, and the summary table goes into README.md.
"""
import argparse
import array
import asyncio
import csv
import io
import json
import logging
import math
import mimetypes
import pathlib
import random
import re
import statistics
import sys
import time
import wave

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from kitna import sarvam
from kitna.answer import understand
from kitna.phrases import starter_clips
from kitna.price import read

CLIPS, RESULTS, README = ROOT / "public" / "clips", ROOT / "results", ROOT / "README.md"
START, END = "<!-- results start -->", "<!-- results end -->"


def pcm(path):
    import miniaudio
    return miniaudio.decode_file(str(path), miniaudio.SampleFormat.SIGNED16, 1, 16000).samples


def to_wav(samples):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(16000)
        w.writeframes(array.array("h", samples).tobytes())
    return out.getvalue()


def loudness(samples):
    return math.sqrt(sum(s * s for s in samples) / max(1, len(samples))) or 1


def with_crowd(samples, others, quieter_by, rng):
    """Mix in eight other voices, all talking at once."""
    crowd = [0] * len(samples)
    for path in rng.sample(others, min(8, len(others))):
        voice = pcm(path)
        shift = rng.randrange(len(voice))
        for i in range(len(crowd)):
            crowd[i] += voice[(i + shift) % len(voice)]
    gain = loudness(samples) / loudness(crowd) / 10 ** (quieter_by / 20)
    mixed = [s + c * gain for s, c in zip(samples, crowd)]
    peak = max(1, max(abs(m) for m in mixed) / 32000)
    return [int(m / peak) for m in mixed]


def plain_digits(text):
    """What you would get without this project: the last number in an ordinary transcript."""
    found = re.findall(r"\d[\d,]*(?:\.\d+)?", text)
    return float(found[-1].replace(",", "")) if found else None


async def patiently(call):
    for wait in (10, 20, 40, None):
        try:
            return await call()
        except sarvam.Trouble as e:
            if wait is None or e.kind in ("key", "off"):
                raise
            await asyncio.sleep(wait)


async def judge(path, price, audio, name, kind):
    start = time.perf_counter()
    spoken, digits = await patiently(lambda: sarvam.hear(audio, name=name, kind=kind))
    r = await understand(spoken, digits)
    seconds = round(time.perf_counter() - start, 2)
    right = r["price"] == price and not r.get("low")
    return {"file": path.name, "price": price, "answer": r["price"], "right": right, "sure": r.get("sure", False),
            "plain_right": plain_digits(digits) == price, "seconds": seconds, "words": spoken, "digits": digits}


async def say(file, at_once):
    """The app's shopkeepers say every sentence in a file, so that whole sentences can be tested too."""
    with open(file, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f, delimiter="\t") if r["price"]]
    folder, gate = ROOT / ".cache" / pathlib.Path(file).stem, asyncio.Semaphore(at_once)
    folder.mkdir(parents=True, exist_ok=True)

    async def one(i, row):
        path = folder / f"{row['price']}_{i:02}.mp3"
        if not path.exists():
            async with gate:
                path.write_bytes(await patiently(lambda: sarvam.speak(row["sentence"], i, 1.1)))
    await asyncio.gather(*(one(i, r) for i, r in enumerate(rows)))
    return folder


def load(args):
    if args.folder:
        files = [(p, float(m[1])) for p in sorted(pathlib.Path(args.folder).iterdir())
                 if p.is_file() and (m := re.match(r"(\d+(?:\.\d+)?)", p.name))]
    else:
        files = [(CLIPS / f"{i}.mp3", float(i.split("-")[1])) for i in starter_clips()
                 if i.startswith("s-") and (CLIPS / f"{i}.mp3").exists()]
    if args.limit:
        files = files[:: max(1, len(files) // args.limit)][: args.limit]
    return files


async def run(files, args):
    rng, gate, rows, done = random.Random(7), asyncio.Semaphore(args.at_once), [], 0
    others = [p for p, _ in files]
    prepared = []
    for path, price in files:
        if args.noise is None:
            prepared.append((path, price, path.read_bytes(), path.name, mimetypes.guess_type(path.name)[0] or "audio/mpeg"))
        else:
            mixed = with_crowd(pcm(path), [o for o in others if o != path], args.noise, rng)
            prepared.append((path, price, to_wav(mixed), "price.wav", "audio/wav"))

    async def one(item):
        nonlocal done
        async with gate:
            row = await judge(*item)
        done += 1
        print(f"\r{done} of {len(files)}", end="", flush=True)
        return row
    rows = await asyncio.gather(*(one(i) for i in prepared))
    print()
    return rows


def summary(rows):
    n, sure = len(rows), [r for r in rows if r["sure"]]
    percent = lambda k, of: f"{100 * k / of:.1f}".removesuffix(".0") + "%"
    share = lambda k, of: f"{k} of {of} ({percent(k, of)})" if of else "none"
    return {"clips": n, "right": share(sum(r["right"] for r in rows), n),
            "plain": share(sum(r["plain_right"] for r in rows), n),
            "sure_right": share(sum(r["right"] for r in sure), len(sure)),
            "seconds": round(statistics.median(r["seconds"] for r in rows), 1)}


def write_readme():
    lines = ["| What it listened to | Clips | Right price | Plain transcript, last number | Right when the app was sure | Typical wait |",
             "|---|---|---|---|---|---|"]
    for path in sorted(RESULTS.glob("*.json")):
        s = json.loads(path.read_text(encoding="utf-8")).get("summary")
        if not s:
            continue
        name = path.stem.lstrip("0123456789 ").replace(" crowd", ", crowd")     # the number only keeps them in order
        lines.append(f"| {name} | {s['clips']} | {s['right']} | {s['plain']} | {s['sure_right']} | {s['seconds']} s |")
    text = README.read_text(encoding="utf-8")
    if START in text and END in text:
        head, tail = text.split(START)[0], text.split(END)[1]
        README.write_text(f"{head}{START}\n" + "\n".join(lines) + f"\n{END}{tail}", encoding="utf-8")


async def sentences(at_once):
    """Prism on its own: written sentences where the price is not the only number, or where there is no price at all."""
    rows = []
    for name in ("sentences.tsv", "market.tsv"):
        with open(ROOT / "tests" / name, encoding="utf-8", newline="") as f:
            rows += [r for r in csv.DictReader(f, delimiter="\t") if not r.get("from")]
    rows = [(r["sentence"], float(r["price"]) if r["price"] else None, read(r["sentence"])) for r in rows]
    rows = [r for r in rows if len({a.value for a in r[2].amounts}) > 1 or r[1] is None and r[2].amounts]
    gate = asyncio.Semaphore(at_once)

    async def one(sentence, price, reading):
        async with gate:
            place, probability = await patiently(lambda: sarvam.choose(sentence, reading.amounts))
        prism, grammar = None if place is None else reading.amounts[place].value, reading.best.value if reading.best else None
        return {"sentence": sentence, "price": price, "prism": prism, "probability": round(probability, 2), "grammar": grammar}
    return await asyncio.gather(*(one(*r) for r in rows))


def report_sentences(rows):
    agree = [r for r in rows if r["prism"] == r["grammar"]]
    right = lambda key, of: f"{sum(r[key] == r['price'] for r in of)} of {len(of)}"
    print(f"\nPrism alone:        {right('prism', rows)} right\nThe grammar alone:  {right('grammar', rows)} right"
          f"\nWhen both agree:    {right('prism', agree)} right\n")
    for r in rows:
        if r["prism"] != r["price"]:
            print(f"  wanted {r['price']}, Prism said {r['prism']} ({r['probability']:.0%})   {r['sentence']}")
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "prism.json").write_text(json.dumps({"rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    logging.disable(logging.WARNING)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--folder", help="a folder of recordings whose names start with the price")
    ap.add_argument("--say", metavar="FILE", help="a file of prices and sentences for the app's voices to say first")
    ap.add_argument("--noise", type=float, help="add a crowd this many dB quieter than the speaker (needs mp3 or wav files)")
    ap.add_argument("--sentences", action="store_true", help="test Prism alone on written sentences, no audio")
    ap.add_argument("--limit", type=int, help="only this many clips, spread over the whole set")
    ap.add_argument("--name", help="what to call this run in the table")
    ap.add_argument("--at-once", type=int, default=2)
    args = ap.parse_args()
    if not sarvam.ready():
        sys.exit("Add your key to .env first, after SARVAM_API_KEY=")
    if args.sentences:
        return report_sentences(asyncio.run(sentences(args.at_once)))
    if args.say:
        args.folder = asyncio.run(say(args.say, args.at_once))
    files = load(args)
    if not files:
        sys.exit("No recordings found. Run python tools/make_clips.py first, or pass --folder.")
    print(f"{len(files)} recordings, two transcripts each: about ₹{len(files) * 2 * 3 / 60 * 0.49:.0f} at public prices.")
    rows = asyncio.run(run(files, args))
    s = summary(rows)
    name = args.name or (f"{pathlib.Path(args.folder).name}" if args.folder else "app voices") + (
        f" with a crowd at {args.noise:g} dB" if args.noise is not None else "") + (f" (first {args.limit})" if args.limit else "")
    RESULTS.mkdir(exist_ok=True)
    safe = re.sub(r"[^\w ().-]", "", name)
    (RESULTS / f"{safe}.json").write_text(json.dumps({"summary": s, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    write_readme()
    print(f"\nRight price:                    {s['right']}\nPlain transcript, last number:  {s['plain']}\nRight when the app was sure:    {s['sure_right']}\n")
    for r in rows:
        if not r["right"]:
            print(f"  {r['file']}: heard {r['answer']}{' and was SURE' if r['sure'] else ''}   {r['words']} | {r['digits']}")
    print(f"\nSaved results/{safe}.json and updated README.md")


if __name__ == "__main__":
    main()
