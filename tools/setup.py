"""Asks for your Sarvam key, checks that it works, saves it in .env and makes the voices. run.bat starts this for you."""
import asyncio
import getpass
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
ENV = ROOT / ".env"

from kitna import sarvam
from kitna.numbers import indian
from kitna.phrases import clip, starter_clips
from kitna.price import read
from tools import make_clips

SENTENCE = "दो किलो ले लो, उनहत्तर लगेगा"


def save(key, env=ENV):
    text = (env if env.exists() else ROOT / ".env.example").read_text(encoding="utf-8")
    text, found = re.subn(r"(?m)^SARVAM_API_KEY=.*$", lambda _: f"SARVAM_API_KEY={key}", text)
    env.write_text(text if found else f"SARVAM_API_KEY={key}\n{text}", encoding="utf-8")


def check(key):
    """One tiny question to Prism. Returns (keep the key?, what to tell the person)."""
    os.environ["SARVAM_API_KEY"] = key
    numbers = read(SENTENCE).amounts
    try:
        place, _ = asyncio.run(sarvam.choose(SENTENCE, numbers))
    except sarvam.Trouble as e:
        if e.kind == "key":
            return False, "Sarvam did not accept that key. Copy it again and paste the whole thing."
        return True, f"Saved, but Sarvam could not be reached to check it. ({e})"
    price = "no price" if place is None else f"₹{indian(numbers[place].value)}"
    return True, f'The key works. I asked Prism for the price in "do kilo le lo, unhattar lagega" and it said {price}.'


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    print("\nPaste your Sarvam key here and press Enter. It stays hidden while you paste.")
    print("Get one at https://indus.sarvam.ai, or just press Enter to open the app without voices.\n")
    while True:
        key = re.sub(r"[^\x21-\x7e]", "", getpass.getpass("Key: "))
        if not key:
            return
        keep, message = check(key)
        print(message + "\n")
        if keep:
            save(key)
            break
    missing = [i for i in starter_clips() if not (make_clips.CLIPS / f"{i}.mp3").exists()]
    cost = sum(len(clip(i)[0]) for i in missing) / 1000 * make_clips.RUPEES_PER_1000
    if missing and input(f"Make the {len(missing)} voice clips now? It takes a few minutes and about ₹{cost:.0f} of credits. "
                         "Press Enter for yes, or type n: ").strip().lower() not in ("n", "no"):
        make_clips.CLIPS.mkdir(parents=True, exist_ok=True)
        failed = asyncio.run(make_clips.make(missing))
        print(f"\n{make_clips.write_index()} clips are ready.")
        if failed:
            print("Some failed. The app makes those when they are needed. First problem:\n  " + failed[0])


if __name__ == "__main__":
    main()
