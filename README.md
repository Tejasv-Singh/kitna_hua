# Kitna Hua?

**A shopkeeper says "unhattar". Is that 59, 69 or 79? Kitna Hua? hears the price, shows it in digits, and teaches you to stop needing it.**

![Three phone screens: the question, a wrong answer explained, and the number chart](docs/screens.png)

<!-- After you deploy, put the live link and the demo video link here. -->

Hindi has its own word for almost every number up to 99, so you cannot work out 69 from 6 and 9. Many of us who went to English-medium schools never learned them all. Then there are the market words: *paune do sau* is ₹175, not ₹200. So we nod, hand over a bigger note and hope.

## Judges, start here

1. **Take the test.** Five prices, about a minute.
2. **Open "At the shop"**, press Start listening and say: *"Do kilo le lo, unhattar lagega."* It should answer ₹69, not ₹2.
3. **Open "Practice"** and scroll to the chart. The start of the word gives the last digit, the end gives the tens, and the 9s have the colour of the next row because *un-* means one less.

No microphone? Type *"paune do sau"* in the box on the same page.

## How it works

```
             ┌─ Saaras, word for word ─┐
 microphone ─┤                         ├─ the same price twice? ── yes ─ show it in green
             └─ Saaras, with digits  ──┘                       └── no ── "Check before you pay"
                        │
      several numbers in the sentence? ── Prism picks the price
```

| Sarvam product | What it does here | Code |
|---|---|---|
| **Saaras** (speech to text) | Hears the shopkeeper twice, in `verbatim` and `transcribe` mode | [`kitna/sarvam.py`](kitna/sarvam.py) `hear` |
| **Sarvam Prism** (decisions) | Picks the price when the sentence has several numbers: "sattar ka hai, aapke liye saath" | [`kitna/sarvam.py`](kitna/sarvam.py) `choose` |
| **Sarvam text to speech** | Speaks as the shopkeeper, and says a price back digit by digit so both sides can check | [`kitna/sarvam.py`](kitna/sarvam.py) `speak` |

**Why hear it twice?** Showing the wrong price with confidence is worse than showing none. So the app only says it is sure when both transcripts lead to the same price. The last column under Results shows how often that promise holds.

**The part in between is ours.** [`kitna/numbers.py`](kitna/numbers.py) and [`kitna/price.py`](kitna/price.py) turn spoken Hindi into an amount: 0 to 99 with their many spellings, sau, hazaar, lakh and crore, and *sava, dedh, dhaai, paune, saadhe*. They also know that *do* can mean "two" or "give", that *bees rupaye paav* is ₹80 a kilo, and that ₹10 in "das ke chaar" buys four. The tests turn 15,000 amounts into words and back in both scripts, and check the word list against a separate one by AI4Bharat.

## Results

Measured with [`tools/bench.py`](tools/bench.py), which sends recordings through the same code as the app.

<!-- results start -->
Not measured yet.
<!-- results end -->

*App voices* are machine voices made by Sarvam and heard by Sarvam, so treat them as the best case. Recordings of real people are the number that matters.

## Run it

**Windows:** double-click `run.bat`. It sets everything up, asks for your Sarvam key once, makes the voices and opens the app.

**Mac and Linux:**

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
python tools/setup.py             # asks for your Sarvam key and makes the voices
python -m uvicorn main:app --port 8000
```

Open http://localhost:8000. You can get a key from [Indus](https://indus.sarvam.ai).

On Windows you can also double-click `measure.bat`. It runs the accuracy tests below and fills in the results table. To include real people, put their recordings in a folder called `recordings` first.

| To do this | Run this |
|---|---|
| Make any voices that are missing, so visitors cost nothing | `python tools/make_clips.py` |
| Measure accuracy with the app's voices | `python tools/bench.py` |
| The same with a crowd talking | `python tools/bench.py --noise 5` |
| Measure with your own recordings, named like `69_aman.m4a` | `python tools/bench.py --folder recordings` |
| Run the tests, free and without a key | `python -m pytest` |
| Check for secrets before you push | `python -m kitna.guard` |

On Windows, write `.venv\Scripts\python` instead of `python`.

## Put it online

1. Run `make_clips.py` and push, so the voices are in the repo.
2. Import the repo on [Vercel](https://vercel.com/new) and add `SARVAM_API_KEY` as an environment variable.
3. In `public/index.html`, change `/share.png` to the full address of your site, so the picture shows when people share the link.

Phones only allow the microphone on `https` pages, so try "At the shop" on the deployed site.

## What it can't do yet

- *Sava, dhaai* and *paune* work in Hindi only. In the other ten languages the app reads plain digits and always asks you to check.
- "Ek sau do" is ₹102, but it can also mean "give me one hundred". The app picks ₹102.
- The daily limit that protects the credits is kept in memory, so every server copy counts separately.

## Credits

Fonts: Kalam and Mukta, both under the SIL Open Font License. Word list checked against [indic-numtowords](https://pypi.org/project/indic-numtowords/) by AI4Bharat. Made for the Sarvam Year-End Hackathon, December 2026.
