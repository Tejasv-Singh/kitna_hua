"""Turn what Saaras heard into the answer on the screen."""
import logging
import re

from . import sarvam
from .numbers import bazaar, tip, words
from .price import UNIT_INFO, read, segments

log = logging.getLogger("kitna")
SURE = 0.6      # how confident Prism has to be before the app stops asking you to check

# In a loud place the word-for-word transcript can come back damaged, with letters that Hindi does not use.
DAMAGED = re.compile(r"[ॲॿॾॼॻ৳]|(?<!\S)(?:ङ|ढ़|ड़)|[^\W\d_ऀ-ॿA-Za-z]")


async def understand(spoken, digits, choose=sarvam.choose, strictly=False):
    """spoken has the numbers in words, digits has them as digits. Two readings that agree are worth trusting.

    If Prism does not answer, the grammar decides alone. strictly=True raises instead, for tests of Prism.
    """
    first, second = read(spoken), read(digits)
    main = second if second.best and (not first.best or DAMAGED.search(spoken)) else first
    if not main.amounts:
        return {"price": None, "heard": [{"text": spoken or digits, "kind": None}]}

    best, confident, asked_prism = main.best, best_is_clear(main), False
    if not confident:
        options = [a for a in main.amounts if a.score > 0] or main.amounts
        try:
            place, probability = await choose(main.text, options)
            asked_prism = True
            if place is not None and probability >= SURE:
                confident = best is not None and options[place].value == best.value
                best = options[place]
        except sarvam.Trouble as e:
            if strictly:
                raise
            log.warning("Prism did not answer, using the grammar instead: %s", e)
    if best is None:
        return {"price": None, "heard": segments(main)}

    other = second if main is first else first
    agrees = any(a.value == best.value for a in other.amounts)
    rival = other.best if other.best and not agrees else main.best
    alternative = rival.value if rival and rival.value != best.value else None
    unit = None
    if best.unit:
        label, kilos, _ = UNIT_INFO[best.unit]
        unit = {"label": label, "per_kilo": round(best.value / kilos) if kilos and kilos != 1 else None}
    whole = best.value == int(best.value)
    return {
        "price": best.value,
        "low": best.low,
        "unit": unit,
        "sure": agrees and confident and best.low is None,
        "alternative": alternative,
        "heard": segments(main, best),
        "hindi": words(best.value) if whole else None,
        "roman": words(best.value, "roman") if whole else None,
        "shop": bazaar(best.value, "roman") if whole else None,
        "tip": (tip(int(best.value)) or None) if whole and (best.value < 100 or bazaar(best.value)) else None,
        "prism": asked_prism,
    }


def best_is_clear(reading):
    """True when only one number in the sentence can be a price. "दो किलो ले लो, उनहत्तर लगेगा" has only 69."""
    return reading.best is not None and len({a.value for a in reading.amounts if a.score > 0}) == 1
