"""Writes public/numbers.json, which the pages use. Run it after changing kitna/numbers.py or kitna/phrases.py."""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kitna.numbers import BIG, HINDI, PARTS, QUARTERS, ROMAN, bazaar, tip
from kitna.phrases import LINES, SETS, TEST, lines_for


def data():
    big = sorted({n for s in SETS for n in s["numbers"] if n > 99} | {n for n, _ in TEST if n > 99})
    return {
        "small": [{"hindi": HINDI[n], "roman": ROMAN[n], "parts": PARTS[n], "tip": tip(n)} for n in range(100)],
        "big": {str(n): {"hindi": bazaar(n), "roman": bazaar(n, "roman"), "tip": tip(n)} for n in big},
        "scales": [[v, *BIG[v][:2]] for v in sorted(BIG, reverse=True)],
        "quarters": {k: list(v[:2]) for k, v in QUARTERS.items()},
        "lines": LINES,
        "test": [f"s-{n}-{line}" for n, line in TEST],
        "sets": [{"key": s["key"], "name": s["name"],
                  "clips": [f"s-{n}-{line}" for n in s["numbers"] for line in lines_for(n)]} for s in SETS],
    }


if __name__ == "__main__":
    out = ROOT / "public" / "numbers.json"
    out.write_text(json.dumps(data(), ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"Wrote {out.relative_to(ROOT)}, {out.stat().st_size:,} bytes")
