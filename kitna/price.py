"""Find the price in something a shopkeeper said.

    "दो किलो ले लो, उनहत्तर लगेगा"  ->  69   (not 2)
    "बीस रुपये पाव"                 ->  20 for 250 g, so 80 a kilo
    "सत्तर का है, आपके लिए साठ"     ->  60   (the later offer)

This is plain grammar with no network, so it can be tested on its own. When a sentence has
several numbers, server code asks Prism to choose between the ones found here.
"""
import re
import unicodedata
from dataclasses import dataclass, field

from .numbers import BIG, ENGLISH, QUARTER, SCALE, WORDS, fold


def _set(text):
    return {fold(w) for w in text.split()}


CURRENCY = _set("रुपये रुपए रुपया रूपये रूपए रूपया रुपयों रुपैया रुपीस रु rs rupees rupee rupaye rupay rupaya inr") | {"₹"}
PAISE = _set("पैसे पैसा paise paisa")
UNITS = {}  # folded word -> key
UNIT_INFO = {  # key: (label, kilos in one unit, words)
    "kilo": ("a kilo", 1, "किलो किलोग्राम केजी kilo kg kilogram"),
    "pav": ("for a pav, which is 250 g", 0.25, "पाव pav paav"),
    "dozen": ("a dozen", None, "दर्जन डज़न डजन darjan dozen"),
    "litre": ("a litre", None, "लीटर litre liter ltr"),
    "piece": ("each", None, "पीस piece pcs नग"),
    "packet": ("a packet", None, "पैकेट packet पैकिट"),
    "plate": ("a plate", None, "प्लेट plate"),
    "metre": ("a metre", None, "मीटर metre meter"),
}
for _key, (_, _, _words) in UNIT_INFO.items():
    UNITS.update({w: _key for w in _set(_words)})
COUNTED = _set("ग्राम gram gm मिनट minute min घंटे घंटा hour बजे बजकर बजके दिन din नंबर number आदमी लोग साल महीने प्रतिशत परसेंट "
               "percent किलोमीटर km बार चीज़ें तरह")
PAYS = _set("का के की में लगेगा लगेंगे लगेगी हुआ हुए हुई हो दे देना दीजिए दीजिएगा दीजिये देदो चाहिए पड़ेगा पड़ेंगे "
            "होगा होंगे है हैं बनता बनते बने मात्र केवल सिर्फ only ka ke ki mein lagega lagenge hua hue de dena dijiye hoga honge hai")
COMES_TO = _set("हुआ हुए हुई hua hue बना बने")       # दो किलो एक सौ चालीस हुए: the sum, not the rate
OF = _set("का के की में ka ke ki mein for")
PER = OF | _set("प्रति हर per एक ek")
TOTAL = _set("कुल टोटल total kul मिलाकर milakar")
CHANGE = _set("छुट्टा छुट्टे खुल्ला खुल्ले chhutta chutta khulla change नोट note")
LESS = _set("कम kam छूट discount डिस्काउंट less बचत")
AFTER_CUT = _set("काट काटकर लगाकर लगा हटाकर हटा बाद मिलाकर मिला kaat baad after")   # छूट काट के: already taken off
ELSEWHERE = _set("बाहर मार्केट शोरूम ऑनलाइन दूसरी दूसरे bahar market showroom online")   # बाहर सौ का है: not this shop
BUT = _set("पर लेकिन मगर but lekin par magar आपके आपको aapke")
PHONE = _set("नंबर number फ़ोन फोन phone मोबाइल mobile")
OUT_OF = ("में", "से"), ("mein", "se")                 # अस्सी में से दस कम
FROM = _set("से se")                                  # मीटर से पैंतीस ज़्यादा is a taxi meter, not a metre
BEFORE = _set("था थे थी tha the thi पहले pehle mrp एमआरपी")
STEMS = _set("दे रख कर बता छोड़ दिखा तौल तोल ले डाल बना निकाल पकड़ा थमा जाने रहने चलने होने लगा "
             "de rakh kar bata chhod dikha taul le daal jaane rehne")
FILLER = _set("ना न जी बस भैया भाई यार जल्दी अब na ji bas bhaiya bhai yaar jaldi ab")
GIVE, SO, WITH, AND = fold("दो"), fold("सो"), fold("साथ"), "and"
RANGES = {(5, 7), (10, 12), (10, 15), (10, 20), (15, 20), (20, 25), (20, 30), (25, 30), (30, 35), (30, 40),
          (40, 50), (50, 60), (60, 70), (70, 80), (80, 90), (5, 10)}

_TOKEN = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?|₹|[^\s\d₹.,;:!?।॥\"'“”‘’()\[\]/|\-–—…]+")


@dataclass
class Token:
    text: str
    start: int
    end: int
    kind: str           # n Hindi number, e English number, d digits, s scale, q quarter word, c currency, u unit, w other
    value: object
    fresh: bool         # punctuation or the start of the text comes just before it


@dataclass
class Amount:
    value: float
    first: int          # token positions, end not included
    last: int
    low: float = None   # set for "दो-तीन सौ"
    score: float = 0
    unit: str = None


@dataclass
class Reading:
    text: str
    tokens: list
    amounts: list = field(default_factory=list)
    best: Amount = None


def _digits(text):
    """Turn digits of any Indian script into 0-9, one character for one character."""
    return "".join(str(unicodedata.digit(c)) if c.isdigit() and not c.isascii() else c for c in text)


def tokenize(text):
    text, out, at = _digits(text), [], 0
    for m in _TOKEN.finditer(text):
        raw, f = m.group(), fold(m.group())
        if raw == "₹" and out and out[-1].kind == "q":
            at = m.end()                                # पौने ₹400 is 375, so the sign must not come between them
            continue
        if raw[0].isdigit():
            kind, value = "d", float(raw.replace(",", ""))
        elif raw == "₹" or f in CURRENCY:
            kind, value = "c", None
        elif f in QUARTER:
            kind, value = "q", QUARTER[f]
        elif f in WORDS:
            kind, value = "n", WORDS[f]
        elif f in ENGLISH:
            kind, value = "e", ENGLISH[f]
        elif f in SCALE:
            kind, value = "s", SCALE[f]
        elif f in UNITS:
            kind, value = "u", UNITS[f]
        else:
            near = _nearest(f, bool(_DAMAGED.match(unicodedata.normalize("NFC", raw))))
            kind, value = ("n", near) if near is not None else ("w", None)
        out.append(Token(m.group(), m.start(), m.end(), kind, value,
                         not out or bool(re.search(r"[^\s\-–—]", text[at:m.start()]))))
        at = m.end()
    for i, t in enumerate(out):
        f = fold(t.text)
        if t.kind == "n" and f == GIVE and _means_give(out, i) or t.kind == "s" and f == SO and (i == 0 or out[i - 1].kind not in "ndq"):
            t.kind = "w"
        elif f == WITH and i + 1 < len(out) and out[i + 1].kind == "c" and not (i and fold(out[i - 1].text) in OF):
            t.kind, t.value = "n", 60                   # साथ रुपये is a misheard साठ रुपये
    return out


def _means_give(toks, i):
    """दो is both "two" and "give"."""
    before = toks[i - 1] if i and not toks[i].fresh else None
    if before is None:
        return False
    if fold(before.text) in STEMS:
        return True
    after = toks[i + 1] if i + 1 < len(toks) and not toks[i + 1].fresh else None
    if before.kind not in "nedsc" or not (after is None or fold(after.text) in FILLER):
        return False
    if before.kind != "s":
        return True
    j = i - 1                                   # एक सौ दो is 102, but सौ दो and डेढ़ सौ दो are "give me"
    while j > 0 and not toks[j].fresh and toks[j - 1].kind in "nds":
        j -= 1
    quarter = j > 0 and not toks[j].fresh and toks[j - 1].kind == "q"
    return quarter or j == i - 1


# In a loud place Saaras can lose the first letter of a word and write one that no Hindi word starts with: ॿारह for बारह.
_DAMAGED = re.compile("[ॲॿॾॼॻङ]|[ढड]\u093c")


def _nearest(f, damaged=False):
    """A number word with one letter wrong, if only one number fits. The first letter must be right, unless it is damaged."""
    if f in _NOT_NUMBERS or len(f) < (4 if damaged else 5):
        return None
    hits = {n for w, n in WORDS.items() if (damaged and len(w) >= 4 or len(w) >= 5 and w[0] == f[0]) and _one_apart(w, f)}
    return hits.pop() if len(hits) == 1 else None


# Real words one letter away from a number, found by scanning the 26,000 commonest Hindi words (wordfreq).
_NOT_NUMBERS = _set("निवासी संग्रह पेरिस उदासी चालीसा चपरासी सन्यासी अब्बासी सत्रों संन्यासी सताने सत्या पद्मा पचाने संताली "
                    "संतानें संताने चालित पेनिस सताती नवाबी अंगारा ब्यास solar basis")


def _one_apart(a, b):
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] or a[i:] == b[i + 1:] or a[i + 1:] == b[i:]


def _small(toks, i):
    """A number below 100 in words, or any digits, at position i. Returns (value, next position)."""
    if i >= len(toks):
        return None, i
    t = toks[i]
    if t.kind in "nd":
        return t.value, i + 1
    if t.kind == "e":
        if t.value >= 20 and i + 1 < len(toks):
            u = toks[i + 1]
            if u.kind == "e" and not u.fresh and 1 <= u.value <= 9:
                return t.value + u.value, i + 2
        return t.value, i + 1
    return None, i


def _joined(toks, i):
    return i < len(toks) and not toks[i].fresh


def _split_scale(d):
    """200 -> (2, 100), 3000 -> (3, 1000)"""
    for s in sorted(BIG, reverse=True):
        if d >= s and d % s == 0 and d / s < 100:
            return d / s, s
    return None


def _term(toks, i):
    """One piece such as "पौने दो सौ", "उनहत्तर" or "3 हज़ार". Returns (value, scale, next, low)."""
    t, low, scale = toks[i], None, None
    if t.kind == "q":
        j = i + 1
        base, k = _small(toks, j) if _joined(toks, j) else (None, j)
        if t.value in ("dedh", "dhai"):
            if base is not None and toks[j].kind == "d" and _split_scale(base) == (1, base):
                return (1.5 if t.value == "dedh" else 2.5) * base, base, k, None
            coef = 1.5 if t.value == "dedh" else 2.5
        else:
            step = {"sava": 0.25, "paune": -0.25, "saadhe": 0.5}[t.value]
            if base is not None and base >= 100:
                split = _split_scale(base)
                if not split:
                    return None
                return (split[0] + step) * split[1], split[1], k, None
            if base is None:
                if t.value == "saadhe":
                    return None
                coef = 1 + step
            else:
                coef, j = base + step, k
    elif t.kind == "s":
        return t.value, t.value, i + 1, None
    else:
        coef, j = _small(toks, i)
        if coef is None:
            return None
        nxt = toks[j] if _joined(toks, j) else None
        if nxt and t.kind == nxt.kind == "n" and _is_range(coef, nxt.value):
            low, coef, j = coef, nxt.value, j + 1
        elif nxt and t.kind == nxt.kind == "n" and coef == nxt.value:
            j += 1                                      # दस दस के = tens each
        elif nxt and t.kind == nxt.kind == "e" and 1 <= coef <= 9 and nxt.value >= 10:
            rest, k = _small(toks, j)                   # one fifty = 150
            return coef * 100 + rest, 100, k, None
    if _joined(toks, j) and toks[j].kind == "s":
        scale = toks[j].value
        return coef * scale, scale, j + 1, low * scale if low else None
    return coef, scale, j, low


def _is_range(a, b):
    return (b == a + 1 and 1 <= a <= 9) or (a, b) in RANGES


def _spelled(toks, i):
    """छह नौ -> 69. Returns (value or None, next position), or None if this is not a run of digits."""
    j, run = i, []
    while j < len(toks) and toks[j].kind in "ne" and 0 <= toks[j].value <= 9:
        run.append(toks[j].value)
        j += 1
    if len(run) < 2 or (j < len(toks) and toks[j].kind in "su" and not toks[j].fresh):
        return None
    if len(run) >= 5:
        return None, j                                  # a phone number, not a price
    if len(run) == 2 and (_is_range(*run) or run[0] == run[1]) or run[0] == 0:
        return None
    return int("".join(map(str, run))), j


def _amounts(toks):
    out, i = [], 0
    while i < len(toks):
        if toks[i].kind not in "nedsq":
            i += 1
            continue
        run = _spelled(toks, i)
        if run:
            value, j = run
            if value is not None:
                out.append(Amount(value, i, j))
            i = j
            continue
        term = _term(toks, i)
        if term is None:
            i += 1
            continue
        value, scale, j, low = term
        a = Amount(value, i, j, low)
        while scale and _joined(toks, j) and low is None:
            k = j + 1 if fold(toks[j].text) == AND and j + 1 < len(toks) else j
            if toks[k].kind not in "nedq":
                break
            more = _term(toks, k)
            if more is None or (more[1] or 1) >= scale or more[0] >= scale or more[3] is not None:
                break
            a.value += more[0]
            scale, j = more[1], more[2]
        a.last = j
        # रुपये पचास पैसे
        if j + 2 < len(toks) and toks[j].kind == "c" and toks[j + 1].kind in "nd" and fold(toks[j + 2].text) in PAISE:
            a.value += toks[j + 1].value / 100
            a.last = j + 3
        elif j < len(toks) and fold(toks[j].text) in PAISE:
            a.value, a.last = a.value / 100, j + 1
        out.append(a)
        i = max(a.last, i + 1)
    return _ranges(toks, out)


def _ranges(toks, amounts):
    """सौ डेढ़ सौ = 100 to 150, दो ढाई सौ = 200 to 250. Two amounts said in one breath."""
    out = []
    for b in amounts:
        a = out[-1] if out else None
        if a and a.last == b.first and not toks[b.first].fresh and a.low is None and b.low is None and a.value != 1:
            scale = max((t.value for t in toks[b.first:b.last] if t.kind == "s"), default=1)
            low = a.value * scale if a.value < 100 else a.value
            if 100 <= low < b.value <= 2 * low:
                out[-1] = Amount(b.value, a.first, b.last, low)
                continue
        out.append(b)
    return out


def _score(toks, amounts):
    ends = {a.last for a in amounts}
    for k, a in enumerate(amounts):
        after = toks[a.last] if _joined(toks, a.last) else None
        before = toks[a.first - 1] if a.first and not toks[a.first].fresh else None
        window = {fold(t.text) for t in toks[max(0, a.first - 3):a.first]}
        ahead = []
        for t in toks[a.last:a.last + 4]:
            if t.fresh or t.kind in "nedsq":            # Saaras writes no commas in verbatim mode, so stop at a number
                break
            ahead.append(fold(t.text))
        s = 0.1 * k + (0.5 if a.value >= 5 else 0) + (0.5 if a.value >= 20 else 0)
        money = (after and after.kind == "c") or (before and before.kind == "c") or toks[a.last - 1].kind == "c"
        if money:
            s += 4
        elif after and (after.kind == "u" or fold(after.text) in COUNTED):
            s -= 4
        elif after and fold(after.text) in PAYS:
            s += 2
        elif after is None:
            s += 1
        if before and before.kind == "u" and any(b.last == a.first - 1 and b.value > 1 for b in amounts[:k]):
            s += 3.5                                    # पाँच किलो तीन सौ दस: the sum for five kilos
        if before and fold(before.text) in OF and a.first - 1 in ends:
            s -= 4                                      # दस के चार: four for ten
        if a.value == 0 or a.value == 1.25 and not money:
            s -= 9                                      # nothing costs ₹0, and सवा alone is half of a word like सवा सौ
        if window & TOTAL:
            s += 3
        if set(ahead) & COMES_TO:
            s += 3
        if tuple(ahead[:2]) in OUT_OF_FOLDED:
            s -= 4
        if window & PHONE:
            s -= 6
        if window & BUT:
            s += 1.5
        if set(ahead) & CHANGE:
            s -= 6                                      # सौ का छुट्टा नहीं है
        if ahead and ahead[0] in FROM and set(ahead) & LESS:
            s += 3                                      # सात सौ से कम नहीं: the lowest price
        already_off = set(ahead) & AFTER_CUT and a is amounts[-1]
        if set(ahead) & LESS and "से" not in ahead and not already_off:
            s -= 5                                      # दस रुपये कम
        if window & ELSEWHERE:
            s -= 3
        if set(ahead) & BEFORE:
            s -= 2
        a.score = s
        a.unit = _unit(toks, a)


def _unit(toks, a):
    """₹80 a kilo, ₹20 for a pav."""
    j = a.last
    if _joined(toks, j) and toks[j].kind == "c":
        j += 1
    while _joined(toks, j) and fold(toks[j].text) in PER:
        j += 1
    if j > a.last and _joined(toks, j) and toks[j].kind == "u":
        return toks[j].value
    i = a.first - 1
    if i >= 0 and toks[i].text == "₹":
        i -= 1
    for _ in range(3):                                  # एक किलो टमाटर साठ रुपये
        if i < 0 or toks[i + 1].fresh or toks[i].kind not in "wu" or fold(toks[i].text) in FROM:
            return None
        if toks[i].kind == "u":
            count = toks[i - 1] if i and not toks[i].fresh else None
            single = count is None or fold(count.text) in PER or count.kind == "w" and fold(count.text) not in HALF
            return toks[i].value if single else None
        i -= 1
    return None


HALF = _set("आधा आधी aadha adha")
OUT_OF_FOLDED = {tuple(fold(w) for w in pair) for pair in OUT_OF}


def read(text):
    """Every number in the text, with the one most likely to be the price as .best"""
    toks = tokenize(text)
    r = Reading(text, toks, _amounts(toks))
    _score(toks, r.amounts)
    likely = [a for a in r.amounts if a.score > 0 and a.value > 0]
    r.best = max(likely, key=lambda a: a.score) if likely else None
    return r


def segments(reading, chosen=None):
    """The sentence cut into pieces, so that the screen can mark the price and the other numbers."""
    out, at = [], 0
    for a in reading.amounts:
        start, end = reading.tokens[a.first].start, reading.tokens[a.last - 1].end
        if start > at:
            out.append({"text": reading.text[at:start], "kind": None})
        out.append({"text": reading.text[start:end], "kind": "price" if a is chosen else "number"})
        at = end
    if at < len(reading.text):
        out.append({"text": reading.text[at:], "kind": None})
    return out
