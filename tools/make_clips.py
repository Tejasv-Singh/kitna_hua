"""Makes the shopkeeper's voice clips and saves them in public/clips, so that visitors cost you nothing.

    python tools/make_clips.py --test     the five test prices only
    python tools/make_clips.py            everything the Test and Practice pages need
    python tools/make_clips.py --fresh    make them all again, for example after changing the voice

It skips clips you already have, so it is safe to stop and run again.
"""
import argparse
import asyncio
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")

from kitna import guard, sarvam
from kitna.phrases import TEST, clip, starter_clips

CLIPS = ROOT / "public" / "clips"
RUPEES_PER_1000 = 2.0       # Bulbul v4 Flash, pay as you go, before GST


def write_index():
    """The pages read this list to know which clips are already here."""
    ids = sorted(p.stem for p in CLIPS.glob("*.mp3") if clip(p.stem))
    (CLIPS / "index.json").write_text(json.dumps(ids), encoding="utf-8")
    return len(ids)


async def make(ids, at_once=3):
    gate, done, failed = asyncio.Semaphore(at_once), 0, []

    async def one(clip_id):
        nonlocal done
        async with gate:
            for wait in (5, 15, 30, None):
                try:
                    (CLIPS / f"{clip_id}.mp3").write_bytes(await sarvam.speak(*clip(clip_id)))
                    break
                except sarvam.Trouble as e:
                    if e.kind == "key" or wait is None:
                        failed.append(f"{clip_id}: {e}")
                        break
                    await asyncio.sleep(wait)
            done += 1
            print(f"\r{done} of {len(ids)}", end="", flush=True)

    if ids:
        await one(ids[0])               # a wrong key or voice shows up here, before hundreds of requests
        if failed:
            return failed
    await asyncio.gather(*(one(i) for i in ids[1:]))
    return failed


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", action="store_true", help="only the five test prices")
    ap.add_argument("--fresh", action="store_true", help="make clips again even if they exist")
    args = ap.parse_args()
    if not sarvam.ready():
        sys.exit("Add your key to .env first, after SARVAM_API_KEY=")
    if problems := guard.leaks():
        sys.exit("\n".join(["Stopped, because a secret is outside .env:"] + problems))
    CLIPS.mkdir(parents=True, exist_ok=True)
    ids = [f"s-{n}-{line}" for n, line in TEST] if args.test else starter_clips()
    todo = [i for i in ids if args.fresh or not (CLIPS / f"{i}.mp3").exists()]
    letters = sum(len(clip(i)[0]) for i in todo)
    print(f"{len(todo)} clips to make, {letters:,} characters, about ₹{letters / 1000 * RUPEES_PER_1000:.0f} at public prices.")
    failed = asyncio.run(make(todo))
    print(f"\n{write_index()} clips are ready in public/clips.")
    if failed:
        sys.exit("These failed. Run the same command again to retry:\n" + "\n".join(failed[:5]))


if __name__ == "__main__":
    main()
