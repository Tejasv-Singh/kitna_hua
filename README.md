# Kitna Hua?

**A shopkeeper says "unhattar". Is that 59, 69 or 79? Kitna Hua? hears the price, shows it in digits, and teaches you to stop needing it.**

![A sabzi thela with a loudspeaker and a price tag that says unhattar, next to a phone that asks how much you pay](docs/stall.png)

**Try it: [kitna-hua-omega.vercel.app](https://kitna-hua-omega.vercel.app)**

Hindi has its own word for almost every number up to 99, so you cannot work out 69 from 6 and 9. Many of us who went to English-medium schools never learned them all. Then there are the market words: *paune do sau* is ₹175, not ₹200.

It used to be easy to hide. You handed over a bigger note and took the change. Now you have to type the amount into a payment app while the shopkeeper waits.

![Three phone screens: an amount that was ₹10 short, a right answer with free dhaniya, and a real sentence turned into ₹69](docs/screens.png)

## Judges, start here

1. **Take the test.** Five prices, about a minute. Pay the right amount and the sabziwala throws in some dhaniya.
2. **Open "At the shop"**, press Start listening and say: *"Do kilo le lo, unhattar lagega."* It should answer ₹69, not ₹2.
3. **Tap "Practise 69 now".** Prices you needed help with at a shop come back in Practice, mixed with their look-alikes 59 and 79.
4. **Open "Practice"** and scroll to the chart. The start of the word gives the last digit, the end gives the tens, and the 9s have the colour of the next row because *un-* means one less.

No microphone? Type *"paune do sau"* in the box on the same page.

## How it works

1. The app listens until the shopkeeper stops talking. It compares the voice with the crowd around it, so it also stops in a noisy market.
2. Saaras writes down what it heard twice: word for word, and with digits.
3. The grammar finds the amounts in both and throws out weights and counts, such as the two in *do kilo*.
4. If more than one amount could be the price, Prism picks it.
5. The tag turns green only when both transcripts agree and the grammar and Prism agree too. If not, or if the place was as loud as the voice, it says "Check before you pay".

| Sarvam product | What it does here | Code |
|---|---|---|
| **Saaras** (speech to text) | Hears the shopkeeper twice, in `verbatim` and `transcribe` mode | [`kitna/sarvam.py`](kitna/sarvam.py) `hear` |
| **Sarvam Prism** (decisions) | Picks the price when the sentence has several numbers: "sattar ka hai, aapke liye saath" | [`kitna/sarvam.py`](kitna/sarvam.py) `choose` |
| **Sarvam text to speech** | Speaks as the shopkeeper, and says a price back digit by digit so both sides can check | [`kitna/sarvam.py`](kitna/sarvam.py) `speak` |

**Why hear it twice?** Showing the wrong price with confidence is worse than showing none. The two transcripts fail in different ways. In tests, Saaras wrote "दो तीन सौ" (two or three hundred) as 2300 in digits, but word for word it was right. It also leaves *paune chaar sau* as "पौने 400", which is ₹375.

**The part in between** is in [`kitna/numbers.py`](kitna/numbers.py) and [`kitna/price.py`](kitna/price.py). They turn spoken Hindi into an amount: 0 to 99 with their many spellings, sau, hazaar, lakh and crore, and *sava, dedh, dhaai, paune, saadhe*. They also know that *do* can mean "two" or "give", that *bees rupaye paav* is ₹80 a kilo, and that ₹10 in "das ke chaar" buys four. The tests turn 15,000 amounts into words and back in both scripts, and check the word list against a separate one by AI4Bharat.

## Results

Measured with [`tools/bench.py`](tools/bench.py), which sends recordings through the same code as the app. Every answer is in [`results`](results).

<!-- results start -->
| What it listened to | Clips | Right price | Plain transcript, last number | Right when the app was sure | Typical wait |
|---|---|---|---|---|---|
| Prices | 222 | 222 of 222 (100%) | 214 of 222 (96.4%) | 222 of 222 (100%) | 0.9 s |
| Market sentences | 60 | 60 of 60 (100%) | 50 of 60 (83.3%) | 59 of 59 (100%) | 0.9 s |
| Prices, crowd half as loud | 100 | 94 of 100 (94%) | 90 of 100 (90%) | 80 of 81 (98.8%) | 1.0 s |
| Sentences, crowd half as loud | 60 | 59 of 60 (98.3%) | 51 of 60 (85%) | 50 of 50 (100%) | 0.9 s |
| Sentences, crowd just as loud | 60 | 56 of 60 (93.3%) | 49 of 60 (81.7%) | 45 of 45 (100%) | 1.0 s |
<!-- results end -->

Across these five tests the app was sure 457 times and wrong once.

The first time the app saw the 60 market sentences, it got 57 right. I fixed those three, so 60 of 60 is no longer a blind test. On its own, Prism got 54 of 57 tricky written sentences right. Prism and the grammar agreed on 54, and all 54 were right. That is why the app is only sure when they agree.

These are machine voices made by Sarvam and heard by Sarvam, so treat them as the best case. The crowd is eight other voices saying prices at the same time. Recordings of real people are the number that matters, and they come next.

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
| The same with a crowd half as loud as the speaker | `python tools/bench.py --noise 6` |
| Whole sentences instead of single prices | `python tools/bench.py --say tests/market.tsv` |
| Prism on its own, with written sentences | `python tools/bench.py --sentences` |
| Measure with your own recordings, named like `69_aman.m4a` | `python tools/bench.py --folder recordings` |
| Run the tests, free and without a key | `python -m pytest` |
| Check for secrets before you push | `python -m kitna.guard` |

On Windows, write `.venv\Scripts\python` instead of `python`.

## Put it online

1. Run `make_clips.py` and push, so the voices are in the repo.
2. Import the repo on [Vercel](https://vercel.com/new) and add `SARVAM_API_KEY` as an environment variable.
3. In `public/index.html`, change `kitna-hua-omega.vercel.app` to your own address, so the right picture shows when people share the link.

Phones only allow the microphone on `https` pages, so try "At the shop" on the deployed site.

## What it can't do yet

- *Sava, dhaai* and *paune* work in Hindi only. In the other ten languages the app reads plain digits and always asks you to check.
- "Ek sau do" is ₹102, but it can also mean "give me one hundred". The app picks ₹102.
- The daily limit that protects the credits is kept in memory, so every server copy counts separately.

## Credits

Fonts: Kalam and Mukta, and Yatra One for the sign on the cart, all under the SIL Open Font License. Word list checked against [indic-numtowords](https://pypi.org/project/indic-numtowords/) by AI4Bharat. Made for the Sarvam Year-End Hackathon, December 2026.
