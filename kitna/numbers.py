"""Hindi numbers, both ways.

Hindi has its own word for almost every number from 1 to 99, so this is a table and not a rule.
Prices also use words that change the hundred, thousand or lakh after them:

    sava do sau       2 + 1/4 hundreds  =  225
    dedh sau          1 + 1/2 hundreds  =  150
    dhai sau          2 + 1/2 hundreds  =  250
    saadhe teen sau   3 + 1/2 hundreds  =  350
    paune do sau      2 - 1/4 hundreds  =  175
"""
import re
import unicodedata

# number ; Hindi ; how it sounds, split into "last digit" | "tens" ; other Hindi spellings ; other Hinglish spellings
_TABLE = """
0 ; शून्य ; shoonya ; ज़ीरो सिफ़र ; shunya zero
1 ; एक ; ek ; ;
2 ; दो ; do ; ;
3 ; तीन ; teen ; ;
4 ; चार ; chaar ; ;
5 ; पाँच ; paanch ; पांच पाच ; panch
6 ; छह ; chhah ; छः छे छै छ ; chhe chhai che cheh
7 ; सात ; saat ; ;
8 ; आठ ; aath ; ;
9 ; नौ ; nau ; ;
10 ; दस ; das ; ; dus
11 ; ग्यारह ; gyaarah ; ग्यारा ; gyara gyarah
12 ; बारह ; baarah ; बारा ; bara
13 ; तेरह ; terah ; ;
14 ; चौदह ; chaudah ; चौदा ; chauda
15 ; पंद्रह ; pandrah ; पन्द्रह पंद्रा ; pandra pundrah
16 ; सोलह ; solah ; सोला ; sola
17 ; सत्रह ; satrah ; सतरह सत्तरह सत्रा ; satra satarah
18 ; अठारह ; athaarah ; अट्ठारह अठ्ठारह अठारा ; athara
19 ; उन्नीस ; un|nees ; उनीस ;
20 ; बीस ; bees ; ;
21 ; इक्कीस ; ik|kees ; इकीस ;
22 ; बाईस ; baa|ees ; बाइस ;
23 ; तेईस ; te|ees ; तेइस ; teis
24 ; चौबीस ; chau|bees ; ;
25 ; पच्चीस ; pach|chees ; पचीस ; pachis
26 ; छब्बीस ; chhab|bees ; छबीस ;
27 ; सत्ताईस ; satta|ees ; सत्ताइस सताईस ;
28 ; अट्ठाईस ; attha|ees ; अठाईस अठ्ठाईस अट्ठाइस ; athais
29 ; उनतीस ; un|tees ; उन्तीस उनत्तीस ;
30 ; तीस ; tees ; ;
31 ; इकतीस ; ikat|tees ; इकत्तीस इकतिस ; iktis iktees
32 ; बत्तीस ; bat|tees ; बतीस ;
33 ; तैंतीस ; tain|tees ; तेंतीस तैतीस तेतीस ; tentis taitis
34 ; चौंतीस ; chaun|tees ; चौतीस ; chautis
35 ; पैंतीस ; pain|tees ; पैतीस पेंतीस ; paitis pentis
36 ; छत्तीस ; chhat|tees ; छतीस ;
37 ; सैंतीस ; sain|tees ; सैतीस सेंतीस ; saitis sentis
38 ; अड़तीस ; ad|tees ; अरतीस ; artis adhtis
39 ; उनतालीस ; un|taalees ; उन्तालीस उनचालीस उंतालीस ; unchalis
40 ; चालीस ; chaalees ; चालिस ;
41 ; इकतालीस ; ik|taalees ; इकतालिस ;
42 ; बयालीस ; ba|yaalees ; ब्यालीस बियालीस ; byalis biyalis
43 ; तैंतालीस ; tain|taalees ; तैतालीस तेंतालीस तिरतालीस ; taitalis tentalis
44 ; चौवालीस ; chau|vaalees ; चवालीस चौंवालीस चौआलीस चौंतालीस ; chavalis chauntalis
45 ; पैंतालीस ; pain|taalees ; पैतालीस पेंतालीस ; paitalis pentalis
46 ; छियालीस ; chhi|yaalees ; छयालीस छ्यालीस ; chhayalis
47 ; सैंतालीस ; sain|taalees ; सैतालीस सेंतालीस ; saitalis sentalis
48 ; अड़तालीस ; ad|taalees ; अरतालीस ; artalis adhtalis
49 ; उनचास ; un|chaas ; उन्चास उनंचास उनपचास ; unanchas
50 ; पचास ; pachaas ; ;
51 ; इक्यावन ; ikyaa|van ; इकावन इक्कावन ; ikavan ikkyavan
52 ; बावन ; baa|van ; ;
53 ; तिरपन ; tir|pan ; तिरेपन त्रेपन तरेपन ; tirepan trepan
54 ; चौवन ; chau|van ; चौअन चव्वन चौपन ; chavvan
55 ; पचपन ; pach|pan ; पच्चपन ;
56 ; छप्पन ; chhap|pan ; छपन ;
57 ; सत्तावन ; satta|van ; सतावन ;
58 ; अट्ठावन ; attha|van ; अठावन अठ्ठावन ; athavan
59 ; उनसठ ; un|sath ; उन्सठ उनसाठ ;
60 ; साठ ; saath ; ;
61 ; इकसठ ; ik|sath ; इकसाठ ;
62 ; बासठ ; baa|sath ; ;
63 ; तिरसठ ; tir|sath ; तिरेसठ त्रेसठ तरेसठ ; tiresath tresath
64 ; चौंसठ ; chaun|sath ; चौसठ ; chausath
65 ; पैंसठ ; pain|sath ; पैसठ पेंसठ ; paisath pensath
66 ; छियासठ ; chhiyaa|sath ; छयासठ छाछठ छासठ छ्यासठ ; chhasath chhachhath
67 ; सड़सठ ; sad|sath ; सरसठ सड़सड ; sarsath
68 ; अड़सठ ; ad|sath ; अरसठ ; arsath adhsath
69 ; उनहत्तर ; un|hattar ; उन्हत्तर उनहतर उनत्तर उन्यत्तर ; unattar unhatar
70 ; सत्तर ; sattar ; ; satar
71 ; इकहत्तर ; ik|hattar ; इकत्तर इखत्तर ; ikattar
72 ; बहत्तर ; ba|hattar ; बहतर ;
73 ; तिहत्तर ; ti|hattar ; तेहत्तर ; tehattar
74 ; चौहत्तर ; chau|hattar ; चौहतर चोहत्तर ; chohattar
75 ; पचहत्तर ; pach|hattar ; पिचहत्तर पछत्तर पिछत्तर ; pichhattar pachattar
76 ; छिहत्तर ; chhi|hattar ; छियत्तर छहत्तर ; chhahattar
77 ; सतहत्तर ; sat|hattar ; सत्तहत्तर सतत्तर ; satattar
78 ; अठहत्तर ; ath|hattar ; अठत्तर अट्ठहत्तर अठ्हत्तर ; athattar
79 ; उनासी ; un|aasi ; उन्यासी उन्नासी उनयासी उन्नयासी ; unyasi unnasi
80 ; अस्सी ; assi ; असी ;
81 ; इक्यासी ; iky|aasi ; इकासी ; ikasi
82 ; बयासी ; bay|aasi ; ब्यासी बियासी ; byasi biyasi
83 ; तिरासी ; tir|aasi ; तेरासी तीरासी ; terasi
84 ; चौरासी ; chaur|aasi ; ;
85 ; पचासी ; pach|aasi ; पिचासी पच्चासी ; pichasi
86 ; छियासी ; chhiy|aasi ; छयासी छ्यासी ; chhayasi
87 ; सत्तासी ; satt|aasi ; सतासी ;
88 ; अट्ठासी ; atth|aasi ; अठासी अठ्ठासी ; athasi
89 ; नवासी ; nav|aasi ; नौवासी ;
90 ; नब्बे ; nabbe ; ; nabe navve
91 ; इक्यानवे ; iky|aanve ; इकानवे इक्यानबे ; ikyanbe ikanve
92 ; बानवे ; b|aanve ; बानबे बयानवे ; banbe bayanve
93 ; तिरानवे ; tir|aanve ; तिरानबे ; tiranbe
94 ; चौरानवे ; chaur|aanve ; चौरानबे ; chauranbe
95 ; पचानवे ; pach|aanve ; पंचानवे पंचानबे पिचानवे ; pachanbe panchanve pichanve
96 ; छियानवे ; chhiy|aanve ; छियानबे छयानवे ; chhiyanbe
97 ; सत्तानवे ; satt|aanve ; सत्तानबे सतानवे ; sattanbe
98 ; अट्ठानवे ; atth|aanve ; अट्ठानबे अठानवे अठ्ठानवे ; atthanbe
99 ; निन्यानवे ; niny|aanve ; निन्यानबे निन्नानवे निनानवे ; ninyanbe ninanve
"""

BIG = {  # value: (Hindi, Hinglish, other spellings)
    100: ("सौ", "sau", "सो sou hundred हंड्रेड हन्ड्रेड सैकड़ा"),
    1_000: ("हज़ार", "hazaar", "हजार hajar thousand थाउजेंड थाउसेंड"),
    100_000: ("लाख", "laakh", "lac lakhs lacs"),
    10_000_000: ("करोड़", "karod", "crore crores करोड"),
}

QUARTERS = {  # word: (Hindi, Hinglish, other spellings)
    "sava": ("सवा", "sava", "सावा sawa"),
    "dedh": ("डेढ़", "dedh", "डेढ derh dedhh"),
    "dhai": ("ढाई", "dhaai", "अढ़ाई ढ़ाई adhai dhaee"),
    "paune": ("पौने", "paune", "पौना पौन पोने paun pauna pone"),
    "saadhe": ("साढ़े", "saadhe", "साढे साड़े साडे साढ़ें sade saade sadhe"),
}

_ENGLISH = """
0 zero ज़ीरो|1 one वन|2 two टू|3 three थ्री|4 four फोर|5 five फाइव|6 six सिक्स|7 seven सेवन सेवेन|8 eight एट
9 nine नाइन|10 ten टेन|11 eleven इलेवन|12 twelve ट्वेल्व|13 thirteen थर्टीन|14 fourteen फोर्टीन|15 fifteen फिफ्टीन
16 sixteen सिक्सटीन|17 seventeen सेवनटीन सेवेंटीन|18 eighteen एटीन|19 nineteen नाइनटीन|20 twenty ट्वेंटी
30 thirty थर्टी|40 forty फोर्टी fourty|50 fifty फिफ्टी|60 sixty सिक्सटी|70 seventy सेवेंटी सेवंटी
80 eighty एटी|90 ninety नाइंटी नाइनटी
"""

_NASAL = "ङञणनम"


def fold(word):
    """Bring spellings of the same word together: पच्चीस/पचीस, pachchees/pachis."""
    w = unicodedata.normalize("NFC", word.lower())
    if re.search(r"[a-z]", w):
        w = re.sub(r"[^a-z]", "", w)
        w = w.replace("ee", "i").replace("oo", "u").replace("chh", "ch").replace("w", "v").replace("z", "j")
        return re.sub(r"(.)\1+", r"\1", re.sub(r"(ch)+", "ch", w))
    w = re.sub("[\u093c\u200c\u200d\u0903]", "", w)          # nukta, joiners, visarga
    w = re.sub("^उन्(?=[क-ह])", "उन", w)                      # उन्हत्तर = उनहत्तर
    w = re.sub(f"([{_NASAL}])्\\1", r"\1", w)
    w = re.sub(f"[{_NASAL}]्(?=[क-ह])", "", w)                # पन्द्रह = पंद्रह
    w = re.sub("[\u0901\u0902]", "", w)                       # पाँच = पांच = पाच
    w = re.sub("([क-ह])्\\1", r"\1", w)                       # पच्चीस = पचीस
    w = re.sub("ट्ठ|ठ्ठ", "ठ", w)
    w = w.translate(str.maketrans("ीूईऊ", "िुइउ"))
    return re.sub("नबे$", "नवे", w)


HINDI, ROMAN, PARTS = {}, {}, {}
WORDS = {}      # folded word -> number 0-99
ENGLISH = {}    # folded English word, in either script -> number
SCALE = {}      # folded word -> 100, 1000, 1 lakh, 1 crore
QUARTER = {}    # folded word -> "sava", "dedh", ...


def _load():
    for line in _TABLE.strip().splitlines():
        n, hindi, roman, more_hindi, more_roman = [c.strip() for c in line.split(";")]
        n = int(n)
        HINDI[n] = unicodedata.normalize("NFC", hindi)
        PARTS[n] = roman.split("|")
        ROMAN[n] = roman.replace("|", "")
        for w in [hindi, ROMAN[n], *more_hindi.split(), *more_roman.split()]:
            if WORDS.setdefault(fold(w), n) != n:
                raise ValueError(f"{w!r} means both {WORDS[fold(w)]} and {n}")
    for entry in re.split(r"[|\n]", _ENGLISH.strip()):
        n, *names = entry.split()
        ENGLISH.update({fold(w): int(n) for w in names})
    for value, (hindi, roman, more) in BIG.items():
        SCALE.update({fold(w): value for w in [hindi, roman, *more.split()]})
    for key, (hindi, roman, more) in QUARTERS.items():
        QUARTER.update({fold(w): key for w in [hindi, roman, *more.split()]})


_load()


def words(n, script="hindi"):
    """175 -> एक सौ पचहत्तर, the way a bank would say it."""
    if not 0 <= n < 1_000_000_000 or n != int(n):
        raise ValueError(n)
    n, col = int(n), 0 if script == "hindi" else 1
    small = HINDI if script == "hindi" else ROMAN
    if n < 100:
        return small[n]
    if n == 100:
        return BIG[100][col]
    out = []
    for value in sorted(BIG, reverse=True):
        count, n = divmod(n, value)
        if count:
            out += [words(count, script), BIG[value][col]]
    return " ".join(out + ([small[n]] if n else []))


def bazaar(n, script="hindi"):
    """175 -> पौने दो सौ, the way a shopkeeper would say it. None if there is no such form."""
    col = 0 if script == "hindi" else 1
    small = HINDI if script == "hindi" else ROMAN
    for value in sorted(BIG, reverse=True):
        quarters, rest = divmod(n * 4, value)
        if rest or not 4 < quarters < 400 or quarters % 4 == 0:
            continue
        whole, part = divmod(quarters, 4)
        if part == 3:
            if whole + 1 > 10:
                return None
            name = [QUARTERS["paune"][col], small[whole + 1]]
        elif part == 2:
            name = {1: [QUARTERS["dedh"][col]], 2: [QUARTERS["dhai"][col]]}.get(
                whole, [QUARTERS["saadhe"][col], small[whole]])
        else:
            name = [QUARTERS["sava"][col]] + ([small[whole]] if whole > 1 else [])
        return " ".join(name + [BIG[value][col]])
    return None


def indian(n):
    """100549 -> 1,00,549"""
    whole, _, paise = f"{n:.2f}".partition(".")
    head, tail = whole[:-3], whole[-3:]
    head = re.sub(r"(?<=\d)(?=(\d\d)+$)", ",", head)
    return (head + "," if head else "") + tail + ("" if paise == "00" else "." + paise)


def spelled(n):
    """69 -> छह, नौ. Digits one by one, which nobody can mishear."""
    return ", ".join(HINDI[int(d)] for d in str(int(n)))


def tip(n):
    """One line that explains why the word means this number. Empty when there is nothing to explain."""
    if n >= 100:
        return _bazaar_tip(n)
    if n < 19 or n % 10 == 0:
        return _LOOKALIKE.get(n, "")
    first, last = PARTS[n]
    ten = n // 10 * 10
    if n == 89 or n == 99:
        return f"{first}- is 9 and -{last} is the {ten}s. This one breaks the un- rule."
    if n % 10 == 9:
        return f"un- means one less. {ROMAN[ten + 10].capitalize()} is {ten + 10}, so {ROMAN[n]} is {n}."
    return f"{first}- is {n % 10} and -{last} is the {ten}s."


_LOOKALIKE = {
    7: "Saat is 7. Saath, with a breath at the end, is 60.",
    17: "Satrah is 17, sattar is 70 and sathattar is 77.",
    50: "Pachaas is 50, pachpan is 55 and pachaasi is 85.",
    60: "Saath, with a breath at the end, is 60. Saat is 7.",
    70: "Sattar is 70, satrah is 17 and sathattar is 77.",
    80: "Assi is 80. Any word ending in -aasi is in the 80s, except unaasi, which is 79.",
    90: "Nabbe is 90. Any word ending in -aanve is in the 90s.",
}


def _bazaar_tip(n):
    name = bazaar(n, "roman")
    if not name:
        return ""
    value = next(v for v in sorted(BIG, reverse=True) if n * 4 % v == 0 and n > v)
    quarter, *rest = name.split()
    rest = " ".join(rest).capitalize()
    if quarter == QUARTERS["dedh"][1]:
        return f"Dedh means one and a half. One and a half times {indian(value)} is {indian(n)}."
    if quarter == QUARTERS["dhai"][1]:
        return f"Dhaai means two and a half. Two and a half times {indian(value)} is {indian(n)}."
    if quarter == QUARTERS["paune"][1]:
        meaning, change, verb = "a quarter less", value // 4, "take away"
        base = n + change
    else:
        half = quarter == QUARTERS["saadhe"][1]
        meaning, change, verb = ("a half" if half else "a quarter") + " more", value // (2 if half else 4), "add"
        base = n - change
    return (f"{quarter.capitalize()} means {meaning}. {rest} is {indian(base)}, "
            f"{verb} {indian(change)} and you get {indian(n)}.")
