"""Everything the app says out loud. A clip is named by its id, so visitors can never send their own text."""
import re

from .numbers import bazaar, spelled, words

# What the shopkeeper says. {w} is the price in words.
LINES = [
    {"item": "tomato", "hindi": "टमाटर, {w} रुपये किलो।", "roman": "Tamaatar, {w} rupaye kilo."},
    {"item": "onion", "hindi": "प्याज़ का भाव {w} रुपये।", "roman": "Pyaaz ka bhaav {w} rupaye."},
    {"item": "potato", "hindi": "दो किलो आलू, {w} रुपये हुए।", "roman": "Do kilo aaloo, {w} rupaye hue."},
    {"item": "lime", "hindi": "सब मिलाकर {w} रुपये।", "roman": "Sab milaakar {w} rupaye."},
    {"item": "orange", "hindi": "संतरे ले लो, {w} रुपये किलो।", "roman": "Santre le lo, {w} rupaye kilo."},
    {"item": "brinjal", "hindi": "आधा किलो बैंगन, {w} रुपये।", "roman": "Aadha kilo baingan, {w} rupaye."},
    {"item": "tomato", "hindi": "अरे भैया, {w} से कम नहीं होगा।", "roman": "Arre bhaiya, {w} se kam nahin hoga."},
    {"item": "potato", "hindi": "लाइए, {w} रुपये दे दीजिए।", "roman": "Laaiye, {w} rupaye de deejiye."},
]
BIG_LINES = [2, 3, 7]       # the lines that still make sense above ₹100

TEST = [(69, 0), (89, 1), (175, 2), (59, 4), (79, 5)]   # the same five for everyone, so scores can be compared

SETS = [
    {"key": "everyday", "name": "Everyday prices", "numbers": [*range(10, 100, 5)]},
    {"key": "un", "name": "The un- trap", "numbers": [19, 29, 39, 49, 59, 69, 79, 89, 99]},
    {"key": "alike", "name": "Sound-alikes", "numbers": [7, 17, 60, 70, 77, 25, 50, 55, 75, 85, 95, 36, 46, 66, 76, 86,
                                                         96, 53, 63, 73, 83, 93]},
    {"key": "quarters", "name": "Sava, dhaai, paune", "numbers": [125, 150, 175, 225, 250, 275, 350, 375, 450, 550, 650,
                                                                  750, 1250, 1500, 1750, 2500]},
    {"key": "all", "name": "Anything under 100", "numbers": [*range(1, 100)]},
]

_ID = re.compile(r"(?:s-(\d{1,6})-([0-7])|([nbr])-(\d{1,7}))")


def shop_words(n, script="hindi"):
    return bazaar(n, script) or words(n, script)


def clip(clip_id):
    """What a clip id says and how: (text, voice number, pace). None if the id is not valid."""
    m = _ID.fullmatch(clip_id)
    if not m:
        return None
    if m[1]:                                                # s-69-0  a shopkeeper's sentence
        n, line = int(m[1]), int(m[2])
        return (LINES[line]["hindi"].format(w=shop_words(n)), line, 1.1) if n else None
    kind, n = m[3], int(m[4])
    if kind == "n":                                         # n-69    the number, slowly
        return words(n) + "।", None, 0.9
    if kind == "b":                                         # b-175   the way a shop says it
        return shop_words(n) + "।", None, 0.9
    return f"{spelled(n)}। {words(n)} रुपये?", None, 1.0      # r-69    said back to the shopkeeper to check


def starter_clips():
    """The clips worth making in advance: the whole test and all of the practice."""
    ids = [f"s-{n}-{line}" for n, line in TEST]
    for s in SETS:
        for n in s["numbers"]:
            ids += [f"s-{n}-{line}" for line in lines_for(n)]
    ids += [f"n-{n}" for n in range(100)]
    return list(dict.fromkeys(ids))


def lines_for(n):
    """Two different lines per number, spread so that neighbours sound different."""
    pool = BIG_LINES if n > 100 else range(len(LINES))
    return [pool[n % len(pool)], pool[(n // 3 + n + 1) % len(pool)]] if len(pool) > 3 else \
           [pool[(n // 25) % 3], pool[(n // 25 + 1) % 3]]
