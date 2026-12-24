import csv
import random
import re

import pytest
from conftest import ROOT

from kitna.numbers import HINDI, PARTS, ROMAN, WORDS, bazaar, fold, indian, tip, words
from kitna.price import read, segments

PRICES = [
    # plain
    ("उनहत्तर रुपये", 69), ("उनसठ", 59), ("उन्यासी रुपये हुए", 79), ("नवासी का है", 89), ("निन्यानबे रुपये", 99),
    ("₹69", 69), ("69 रु.", 69), ("Rs. 1,250", 1250), ("६९ रुपये", 69), ("कुल मिलाकर एक सौ अड़तालीस", 148),
    ("एक सौ एक", 101), ("सौ रुपये", 100), ("बारह सौ पचास", 1250), ("पच्चीस सौ", 2500),
    ("दो हज़ार तीन सौ पैंतालीस रुपये", 2345), ("एक लाख पाँच हज़ार चार सौ निन्यानवे", 105499),
    # quarter words
    ("सवा सौ का है", 125), ("डेढ़ सौ", 150), ("पौने दो सौ दे दो", 175), ("ढाई सौ रुपये", 250),
    ("साढ़े तीन सौ लगेंगे", 350), ("पौने सौ", 75), ("साढ़े पाँच हज़ार", 5500), ("डेढ़ लाख", 150000),
    ("सवा दो लाख", 225000), ("साढ़े तीन रुपये", 3.5), ("ढाई हज़ार", 2500),
    # the same, after speech to text has turned part of it into digits
    ("पौने 200", 175), ("पौने 2 सौ", 175), ("साढ़े 300 रुपये", 350), ("सवा 100", 125), ("डेढ़ 100", 150), ("ढाई 100", 250),
    ("साढ़े 3 सौ", 350),
    # other numbers in the sentence
    ("दो किलो ले लो, उनहत्तर लगेगा", 69), ("दो किलो टमाटर, उनहत्तर रुपये", 69), ("दस के चार नींबू", 10),
    ("आधा किलो आलू पैंतीस का", 35), ("एक किलो उनहत्तर का", 69), ("सौ का छुट्टा नहीं है, पचपन दे दो", 55),
    ("सत्तर का है, पर आपके लिए साठ", 60), ("पाँच सौ का नोट मत दो भैया, अस्सी हुए", 80),
    ("तीन पीस पचास के", 50), ("दो मिनट रुको, साठ रुपये हुए", 60), ("एक सौ बीस रुपये, दस रुपये कम", 120),
    ("आलू तीस, प्याज़ चालीस, कुल सत्तर", 70), ("उनहत्तर से कम नहीं होगा", 69),
    # दो means "two" and also "give"
    ("उनहत्तर दो", 69), ("उनहत्तर रुपये दो", 69), ("पचास रुपये दो ना", 50), ("दो रुपये", 2), ("सौ के दो", 100),
    ("सौ दो", 100), ("डेढ़ सौ दो", 150), ("पौने दो सौ दो भैया", 175), ("एक सौ दो", 102),
    # digits one by one
    ("छह नौ", 69), ("छह, नौ, उनहत्तर रुपये", 69), ("एक सात पाँच", 175),
    # English and Hinglish
    ("seventy nine rupees", 79), ("one fifty", 150), ("two hundred fifty", 250), ("one seventy five", 175),
    ("hundred and twenty rupees", 120), ("unhattar rupaye", 69), ("paune do sau", 175), ("dhai sau", 250),
    ("saadhe teen sau", 350), ("sava sau", 125), ("do kilo le lo, unasi lagega", 79), ("sixty nine का है", 69),
    ("सेवेंटी नाइन रुपये", 79), ("pachpan de do", 55), ("chauhattar", 74),
    # one letter wrong
    ("उनहत्तार रुपये", 69), ("छिहतर", 76),
    # paise
    ("दो सौ उनासी रुपये पचास पैसे", 279.5),
]


@pytest.mark.parametrize("text,price", PRICES)
def test_price(text, price):
    best = read(text).best
    assert best is not None and best.value == price


@pytest.mark.parametrize("text", [
    "पता नहीं भैया", "", "दो मिनट रुको", "नौ आठ सात छह पाँच चार तीन दो एक शून्य", "बताता हूँ", "हाँ जी बोलिए", "दे दो",
    "संतरे ताज़े हैं", "मैं यहीं का निवासी हूँ", "तेरा भाई"])
def test_no_price(text):
    assert read(text).best is None


@pytest.mark.parametrize("text,low,high", [
    ("दो-तीन सौ लगेंगे", 200, 300), ("दस बीस रुपये", 10, 20), ("चार पाँच सौ", 400, 500), ("पाँच सात रुपये", 5, 7)])
def test_range(text, low, high):
    best = read(text).best
    assert (best.low, best.value) == (low, high)


@pytest.mark.parametrize("text,price,unit", [
    ("अस्सी रुपये किलो", 80, "kilo"), ("बीस रुपये पाव", 20, "pav"), ("बीस का पाव", 20, "pav"), ("किलो अस्सी का", 80, "kilo"),
    ("साठ रुपये दर्जन", 60, "dozen"), ("एक किलो उनहत्तर का", 69, "kilo"), ("दो किलो उनहत्तर का", 69, None),
    ("आधा किलो पैंतीस का", 35, None), ("टमाटर उनहत्तर रुपये किलो", 69, "kilo"), ("दो किलो ले लो, उनहत्तर लगेगा", 69, None)])
def test_unit(text, price, unit):
    best = read(text).best
    assert (best.value, best.unit) == (price, unit)


def table(name):
    with open(ROOT / "tests" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


SENTENCES = table("sentences.tsv")


@pytest.mark.parametrize("row", SENTENCES, ids=[r["sentence"] for r in SENTENCES])
def test_market_sentences(row):
    best = read(row["sentence"]).best
    if not row["price"]:
        assert best is None
    else:
        assert (best.value, best.low, best.unit) == (
            float(row["price"]), float(row["from"]) if row["from"] else None, row["unit"] or None)


MARKET = [(r["sentence"], float(r["price"])) for r in table("market.tsv")]
ALL = [(r["sentence"], float(r["price"]) if r["price"] else None) for r in SENTENCES] + PRICES + MARKET


@pytest.mark.parametrize("text,price", MARKET, ids=[a[0] for a in MARKET])
def test_more_market_sentences(text, price):
    best = read(text).best
    assert (best.value, best.low) == (price, None)


@pytest.mark.parametrize("row", table("heard.tsv"), ids=lambda r: r["words"])
def test_what_saaras_really_wrote(row):
    """Both transcripts of 71 spoken sentences, copied from Saaras v4. It writes सवा 100 and पौने 400 too."""
    assert [read(row[k]).best.value for k in ("words", "digits")] == [float(row["price"])] * 2


@pytest.mark.parametrize("text,price", ALL, ids=[a[0] for a in ALL])
def test_without_punctuation(text, price):
    """Saaras writes no commas or full stops in verbatim mode."""
    if any(c.isdigit() for c in text):
        pytest.skip("digits never come from verbatim mode")
    best = read(" ".join(re.sub(r"[,।?!;:]", " ", text).split())).best
    assert (best.value if best else None) == price


@pytest.mark.parametrize("text,price", ALL, ids=[a[0] for a in ALL])
def test_with_digits(text, price):
    """Saaras writes 175 for पौने दो सौ in transcribe mode."""
    r, out, at = read(text), "", 0
    for a in r.amounts:
        pieces = r.tokens[a.first:a.last]
        if any(t.kind == "c" for t in pieces):
            pytest.skip("rupees and paise")
        out += text[at:pieces[0].start] + (f"{indian(a.low)}-" if a.low else "") + indian(a.value)
        at = pieces[-1].end
    best = read(out + text[at:]).best
    assert (best.value if best else None) == price


def test_every_amount_survives_the_round_trip():
    rng = random.Random(1)
    for n in [*range(1, 10_000), *(rng.randrange(10_000, 100_000_000) for _ in range(5_000))]:
        for script in ("hindi", "roman"):
            assert read(words(n, script)).best.value == n, (n, words(n, script))
            shop = bazaar(n, script)
            if shop:
                assert read(shop).best.value == n, (n, shop)


def test_table_agrees_with_ai4bharat():
    """indic-numtowords is a separate list, made by AI4Bharat."""
    nums = pytest.importorskip("indic_numtowords.hin.data.nums")
    for n, names in nums.direct_dict.items():
        if int(n) < 100:
            assert all(WORDS[fold(w)] == int(n) for w in names), n
    for n, names in nums.variations_dict.items():
        assert all(read(w).best.value == int(n) for w in names), n


def test_segments_rebuild_the_sentence():
    r = read("दो किलो ले लो, उनहत्तर लगेगा")
    parts = segments(r, r.best)
    assert "".join(p["text"] for p in parts) == r.text
    assert [p["text"] for p in parts if p["kind"] == "price"] == ["उनहत्तर"]


def test_tips_and_format():
    assert len(HINDI) == 100 and all("".join(PARTS[n]) == ROMAN[n] for n in range(100))
    assert all(tip(n) for n in range(19, 100) if n % 10)
    assert tip(175) == "Paune means a quarter less. Do sau is 200, take away 25 and you get 175."
    assert tip(225) == "Sava means a quarter more. Do sau is 200, add 25 and you get 225."
    assert tip(125) == "Sava means a quarter more. Sau is 100, add 25 and you get 125."
    assert (indian(105499), indian(279.5), indian(69), indian(12345678)) == ("1,05,499", "279.50", "69", "1,23,45,678")
