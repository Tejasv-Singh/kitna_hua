"""Turn what Saaras heard into the answer on the screen."""
import logging

from . import sarvam
from .numbers import bazaar, tip, words
from .price import UNIT_INFO, read, segments

log = logging.getLogger("kitna")
SURE = 0.6      # how confident Prism has to be before the app stops asking you to check


async def understand(spoken, digits, choose=sarvam.choose, strictly=False):
    """spoken has the numbers in words, digits has them as digits. Two readings that agree are worth trusting.

    If Prism does not answer, the grammar decides alone. strictly=True raises instead, for tests of Prism.
    """
    first, second = read(spoken), read(digits)
    main = second if second.best and not first.best else first
    if not main.amounts:
        return {"price": None, "heard": [{"text": spoken or digits, "kind": None}]}

    best, confident, asked_prism = main.best, True, False
    if len({a.value for a in main.amounts}) > 1:
        try:
            place, probability = await choose(main.text, main.amounts)
            asked_prism, confident = True, probability >= SURE
            if confident:
                best = main.amounts[place] if place is not None else None
            elif best is None and place is not None:
                best = main.amounts[place]
        except sarvam.Trouble as e:
            if strictly:
                raise
            log.warning("Prism did not answer, using the grammar instead: %s", e)
            confident = False
    if best is None:
        return {"price": None, "heard": segments(main)}

    other = second if main is first else first
    agrees = any(a.value == best.value for a in other.amounts)
    alternative = other.best.value if other.best and not agrees else None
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
