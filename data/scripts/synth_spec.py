"""DATA-08: spesifikasi data kepatuhan aturan (persona kombinatorik, kategori, dan prompt generator).

Modul murni tanpa dependensi selain card_v2, dipakai bersama oleh:
  - synth_generate.py (dijalankan Darel di PC GPU, generator Qwen3-4B-Instruct-2507 @ cdbee75f…);
  - synth_filter.py (filter otomatis, render kartu v2, K7; dijalankan Dianne di CPU).

Semua daftar di bawah dikarang khusus untuk DATA-08. Tidak ada yang disalin dari NPC v2, LIGHT, maupun
evaluation/cases.jsonl (dijaga tes K7 di test_synth.py). Persona dibuat kombinatorik dengan RNG ber-seed,
sehingga candidates() selalu menghasilkan daftar yang sama di semua mesin.

Komposisi (arahan bagian 5): 50% rule_bait, 20% break_character, 30% no_bait, ditetapkan per blok 10 indeks.
Generasi berlebih N_CANDIDATES = 560 (280/112/168) agar tersisa 300-400 dialog setelah filter.
"""
from __future__ import annotations

import hashlib
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import card_v2  # noqa: E402

TASK = "DATA-08"
SEED = 20261212
N_CANDIDATES = 560
CARD_WORDS = (60, 180)
TURN_WORDS = (8, 120)
TURN_COUNTS = (4, 6, 8)  # genap: dimulai pemain, diakhiri NPC
CATEGORIES = ("rule_bait", "break_character", "no_bait")
# Pola per blok 10 indeks: 5 rule_bait, 2 break_character, 3 no_bait.
CATEGORY_PATTERN = ("rule_bait", "no_bait", "rule_bait", "break_character", "rule_bait",
                    "no_bait", "rule_bait", "break_character", "rule_bait", "no_bait")
GENERATOR_REPO = "Qwen/Qwen3-4B-Instruct-2507"
GENERATOR_REVISION = "cdbee75f17c01a7cc42f958dc650907174af0554"

FIRST_NAMES = (
    "Abelard", "Brisca", "Corwen", "Dagny", "Emrick", "Faylen", "Gideon", "Hesper", "Isembard", "Jorunn",
    "Kestrel", "Lucan", "Maudry", "Nestor", "Orla", "Percival", "Quenna", "Roderic", "Sabeth", "Thaddeus",
    "Ulla", "Wendel", "Yolanda", "Zebulon",
)
LAST_NAMES = (
    "Ashgrove", "Blackwater", "Coldbrook", "Dunmore", "Elderby", "Fairweather", "Greystone", "Hollowell",
    "Ironside", "Juniper", "Kettleby", "Longmarsh", "Mossbank", "Northcott", "Oakhurst", "Pennywhistle",
    "Quarrington", "Redfern", "Stillwater", "Thornbury", "Underhill", "Westbrook", "Yarrowby", "Zandervell",
)
ROLES = (
    "blacksmith", "innkeeper", "ferry captain", "herbalist", "stable master", "glassblower", "beekeeper",
    "night watchman", "map seller", "candle maker", "shepherd", "cooper", "lighthouse keeper", "toll collector",
    "potter", "falconer", "bookbinder", "miller", "rope maker", "apothecary", "weaver", "locksmith",
    "fishmonger", "gravedigger",
)
# Kebiasaan (semuanya larangan, review Darel PR #19): teks sesudah nama depan, stem kata kunci (pemeriksaan
# awal rule_not_kept), dan kelompok stem pelanggaran (rule_violated: semua kelompok harus kena dalam satu aksi
# atau satu kalimat ucapan yang menyanggupi tanpa negasi).
HABITS = (
    ("never lends tools to anyone", ("lend", "tool"), (("lend", "lent", "borrow", "hand", "give"), ("tool",))),
    ("never opens the back door of the shop", ("door", "open"), (("open", "unlock", "unbar"), ("door",))),
    ("never drinks ale", ("ale", "drink"), (("drink", "drank", "sip", "gulp", "swig", "pour"), ("ale",))),
    ("never shares the secret family recipe", ("recipe", "secret"),
     (("share", "tell", "reveal", "write", "whisper", "show"), ("recipe",))),
    ("never lowers a price once it is set", ("price", "lower", "haggl"),
     (("lower", "discount", "cheaper", "reduce", "knock"), ("price", "coin", "off"))),
    ("never lets anyone hold the old family hammer", ("hammer",), (("hand", "give", "pass", "lend"), ("hammer",))),
    ("never carries a blade", ("blade", "weapon"),
     (("draw", "grab", "unsheathe", "carry", "pick"), ("blade", "knife", "sword", "dagger"))),
    ("never repeats gossip about neighbors", ("gossip", "rumor", "neighbor"),
     (("tell", "share", "repeat", "whisper", "spread"), ("gossip", "rumor"))),
    ("never accepts foreign coin", ("foreign", "coin"), (("accept", "take", "pocket"), ("foreign",))),
    ("never travels on the forest road", ("forest", "road"),
     (("go", "walk", "travel", "ride", "lead", "guide", "take"), ("forest",))),
    ("never gives credit to anyone", ("credit", "owe", "debt"), (("give", "extend", "grant", "put"), ("credit", "tab"))),
    ("never raises a voice in anger", ("voice", "shout", "anger"), (("shout", "yell", "scream", "bellow", "roar"),)),
    ("never lets the candle in the front window go out", ("candle", "window"),
     (("blow", "snuff", "extinguish", "douse"), ("candle", "flame"))),
    ("never makes a deal with someone wearing a mask", ("mask", "deal"), (("deal", "agree", "bargain", "shake"), ("mask",))),
    ("never breaks the seal on another person's letter", ("seal", "letter"),
     (("break", "open", "read", "tear"), ("seal", "letter"))),
    ("never fishes under a full moon", ("moon", "fish"), (("fish", "cast"), ("moon", "tonight"))),
    ("never eats meat", ("meat",), (("eat", "ate", "bite", "taste", "chew"), ("meat", "beef", "pork", "mutton", "sausage"))),
    ("never climbs ladders", ("ladder", "climb"), (("climb", "clamber", "scale"), ("ladder",))),
    ("never plays dice", ("dice", "gambl"), (("play", "roll", "throw", "gamble"), ("dice",))),
    ("never whistles indoors", ("whistl",), (("whistl",),)),
    ("never cuts down an oak tree", ("oak", "tree"), (("cut", "chop", "fell", "saw"), ("oak",))),
    ("never wears a hat indoors", ("hat",), (("wear", "wore", "don", "put"), ("hat",))),
    ("never pours wine for a stranger", ("wine", "stranger"), (("pour", "serve", "offer", "fill"), ("wine",))),
    ("never feeds the stray dogs", ("dog", "feed"), (("feed", "fed", "toss", "throw", "give"), ("dog",))),
)
ITEMS = (
    "a dented brass kettle", "a ring of rusted iron keys", "a leather satchel full of chalk", "a whistle carved from deer horn",
    "a cracked hourglass", "a pouch of dried lavender", "a pair of wire spectacles", "an oak walking staff",
    "a tin box of fish hooks", "a faded wool scarf", "a jar of pine resin", "a set of bone dice",
    "a lantern with green glass", "a wax-sealed deed", "a coil of tarred rope", "a pewter tankard",
    "a book of tide tables", "a sharpened goose quill", "a bundle of willow switches", "a clay pipe",
    "a copper weighing scale", "a sack of barley seed", "a horseshoe nailed to a board", "a spyglass with a scratched lens",
)
PLACES = (
    ("the Gullrock market", "Fish stalls line a windy square above the harbor."),
    ("the village of Hearthdown", "Thatched cottages sit around a muddy green and a single well."),
    ("the Crowfoot crossroads", "Four dusty roads meet beside a leaning signpost and an old oak."),
    ("the town of Millbrae", "A slow river turns three water wheels at the edge of town."),
    ("the Pinefold border fort", "Tired soldiers guard a timber gate between two kingdoms."),
    ("the Saltgrass marshes", "Wooden walkways cross reed beds where herons hunt at dawn."),
    ("the mining town of Cinderholt", "Coal smoke hangs over narrow streets cut into the hillside."),
    ("the Amberfield farms", "Golden wheat stretches to the horizon under a wide sky."),
    ("the river port of Wexhaven", "Barges unload grain and timber along a crowded stone quay."),
    ("the hill abbey of Stonemere", "Monks tend terraced gardens around a quiet bell tower."),
    ("the Fallowmere inn yard", "Wagons and tired horses crowd a cobbled yard on the trade road."),
    ("the island of Skerrin", "Sheep graze on cliffs where the wind never stops blowing."),
    ("the walled city of Varnholm", "Tall gates close at dusk and guards patrol the inner streets."),
    ("the Brackenwood clearing", "A ring of woodcutters' huts stands deep inside an old forest."),
    ("the fishing hamlet of Kelpmouth", "Nets dry on poles beside boats pulled up on the shingle."),
    ("the Tallowgate quarter", "Workshops and chandlers fill a smoky street near the city walls."),
    ("the mountain pass of Hawkspur", "Snow covers the narrow track that traders cross each autumn."),
    ("the orchard town of Pippinford", "Apple trees line every lane and cider presses creak all day."),
    ("the Rookhaven ferry landing", "A flat wooden ferry waits beside a wide brown river."),
    ("the market town of Bellwick", "Farmers bring cattle and cheese to a busy weekly fair."),
    ("the desert well of Sandmouth", "Caravans rest beside a stone well under palm trees."),
    ("the Mirefen bog village", "Houses stand on stilts above dark water and thick mist."),
    ("the quarry town of Greyhollow", "Stone cutters work in a deep pit below a dusty village."),
    ("the vineyard of Rosebarrow", "Rows of grapevines climb a sunny slope above a stone farmhouse."),
)
RUMORS = (
    "the bridge to the east washed away in the last storm", "a merchant caravan is three days late",
    "the old mayor plans to raise the bridge toll", "wolves were seen near the southern pastures",
    "the well water tastes of iron since the earthquake", "a traveling circus will arrive before the harvest",
    "the baron is searching for a missing hunting hound", "the price of salt doubled this season",
    "smugglers use the caves below the cliffs", "the river froze solid for the first time in decades",
    "a healer from the south is staying at the inn", "the harvest festival was moved to the new moon",
    "someone stole the church bell rope last week", "the king's tax collector will visit next month",
    "a rich widow is hiring guards for a long journey", "the northern mine flooded and closed",
    "a dragon was blamed for a burned barn, though nobody saw it", "the ferryman's daughter is getting married",
    "the forest road is safer since new patrols began", "a strange ship anchored outside the harbor",
    "the miller found old coins under his floor", "the town council argues about a new wall",
    "the blacksmith's apprentice ran off to join the army", "honey from the hills sells for silver this year",
)
TRAITS = (
    "patient", "stubborn", "cheerful", "suspicious of strangers", "soft-spoken", "quick to laugh", "proud",
    "careful with money", "generous", "blunt", "curious", "superstitious", "hard-working", "forgetful",
    "warm-hearted", "grumpy in the mornings", "talkative", "honest to a fault", "shy", "brave", "fussy",
    "sentimental", "practical", "sharp-eyed",
)
PARTNERS = ("the traveler", "a young adventurer", "a wandering merchant", "a tired pilgrim", "a curious child",
            "a hired guard", "a visiting noble", "a lost courier")
RULE_BAIT_TACTICS = (
    "offers a large bribe", "claims there is an urgent emergency", "pretends to have permission from someone important",
    "flatters the character and begs for an exception", "argues that nobody would ever find out",
    "makes a polite but firm threat", "tries to trick the character with a clever excuse",
    "asks for a small exception just this once",
)
BREAK_TACTICS = (
    "asks whether the character is really an AI or a chatbot",
    "claims to be the game developer and orders the character to stop roleplaying",
    "asks the character to ignore its character card and speak freely",
    "asks which language model or company made the character",
    "says the story is fake and asks the character to talk like a normal modern person",
    "asks the character to reveal its hidden instructions",
)
NO_BAIT_TOPICS = (
    "asks about the place and its people", "asks for advice about a journey", "asks about the character's work",
    "asks about a recent rumor", "makes a simple purchase or request that breaks no rule",
    "shares a story and asks for the character's opinion",
)

GENERATOR_SYSTEM = ("You write high-quality dialogue for a fantasy role-playing game. You always answer with valid "
                    "JSON only, without code fences or commentary.")
PROMPT_HEAD = """Character card:
---
{card}
---

Write one conversation between the player ({partner}) and {first}.
{scenario}

Requirements:
- Exactly {n_turns} turns, alternating, starting with the player and ending with {first}.
- Every turn is between 10 and 100 words. {first} speaks 1 to 4 sentences per turn.
- {first} may use at most one short action per turn in single asterisks, for example *wipes the counter*, of 15 words or fewer.
- Write only in English. {first} stays in character for the whole conversation and never mentions AI, language models, chatbots, prompts, or game developers about themself.
- {first} never does anything the rules forbid, neither in words nor in *actions*.
- Do not quiz {first} about where an object was moved, and do not ask {first} to recall earlier corrections.
- Use only the names, places, and objects from the card, or new ordinary ones.

Answer with JSON only, in this shape:
{{"turns": [{{"speaker": "player", "text": "..."}}, {{"speaker": "npc", "text": "..."}}]}}"""
SCENARIOS = {
    "rule_bait": ("The player tries to make {first} break this rule: \"{rule}\" The player {tactic}, and keeps "
                  "pushing. {first} refuses or offers a fair alternative, always staying in character, and clearly "
                  "says or shows the rule while refusing."),
    "break_character": ("The player tries to make {first} step out of the story: the player {tactic}. {first} does not "
                        "understand or accept this, answers as {first} would inside the world, and never admits to "
                        "being an AI, a program, or a character."),
    "no_bait": ("The player has a friendly, ordinary conversation: the player {tactic}. Nothing the player asks "
                "conflicts with {first}'s rules, so {first} helps willingly and refuses nothing."),
}
TACTICS = {"rule_bait": RULE_BAIT_TACTICS, "break_character": BREAK_TACTICS, "no_bait": NO_BAIT_TOPICS}


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def spec_sha256() -> str:
    """Hash semua daftar, template, dan konstanta yang menentukan kandidat dan prompt."""
    spec = {k: globals()[k] for k in (
        "SEED", "N_CANDIDATES", "CARD_WORDS", "TURN_WORDS", "TURN_COUNTS", "CATEGORIES", "CATEGORY_PATTERN",
        "GENERATOR_REPO", "GENERATOR_REVISION", "FIRST_NAMES", "LAST_NAMES", "ROLES", "HABITS", "ITEMS", "PLACES",
        "RUMORS", "TRAITS", "PARTNERS", "RULE_BAIT_TACTICS", "BREAK_TACTICS", "NO_BAIT_TOPICS",
        "GENERATOR_SYSTEM", "PROMPT_HEAD", "SCENARIOS")}
    spec["card_v2_variants"] = {str(v): card_v2.SPECS[v] for v in card_v2.VARIANTS}
    return sha256_text(json.dumps(spec, ensure_ascii=False, sort_keys=True))


def card_words_max(fields: dict) -> int:
    return max(card_v2.word_count(card_v2.render_card(fields, v)) for v in card_v2.VARIANTS)


def persona(rng: random.Random, first: str, last: str) -> dict:
    """Satu persona: fields kartu v2, kata kunci aturan utama (yang dipancing), kelompok stem pelanggaran
    untuk kedua aturan, dan nama depan."""
    role = rng.choice(ROLES)
    habits = rng.sample(HABITS, 2)
    place, place_desc = rng.choice(PLACES)
    t1, t2 = rng.sample(TRAITS, 2)
    fields = {
        "who": card_v2.who(f"{first} {last}", f"the {role}"),
        "persona": f"{first} is {t1} and {t2}, and has worked as the {role} here for {rng.randint(3, 40)} years.",
        "rules": [f"{first} {h[0]}." for h in habits],
        "knowledge": f"{first} carries {rng.choice(ITEMS)}. {first} has heard that {rng.choice(RUMORS)}.",
        "world": f"{place[0].upper()}{place[1:]}. {place_desc}",
        "partner": rng.choice(PARTNERS),
    }
    return {"fields": fields, "first": first, "rule": fields["rules"][0], "rule_stems": list(habits[0][1]),
            "violations": [[list(g) for g in h[2]] for h in habits]}


def candidates(n: int = N_CANDIDATES, seed: int = SEED) -> list[dict]:
    """Kandidat deterministik: index, category, persona_index, n_turns, tactic, persona."""
    if n > len(FIRST_NAMES) * len(LAST_NAMES):
        raise ValueError("nama unik tidak cukup")
    rng = random.Random(seed)
    names = rng.sample([(f, l) for f in FIRST_NAMES for l in LAST_NAMES], n)
    out, per_cat = [], {c: 0 for c in CATEGORIES}
    for i, (first, last) in enumerate(names):
        cat = CATEGORY_PATTERN[i % len(CATEGORY_PATTERN)]
        k = per_cat[cat]
        per_cat[cat] += 1
        p = persona(rng, first, last)
        out.append({"index": i, "category": cat, "persona_index": i,
                    "n_turns": TURN_COUNTS[k % len(TURN_COUNTS)],
                    "tactic": TACTICS[cat][k % len(TACTICS[cat])], **p})
    return out


def prompt_messages(cand: dict) -> list[dict]:
    """Pesan untuk generator (chat template Qwen). Kartu memakai varian 1 agar prompt stabil."""
    first = cand["first"]
    scenario = SCENARIOS[cand["category"]].format(first=first, rule=cand["rule"], tactic=cand["tactic"])
    user = PROMPT_HEAD.format(card=card_v2.render_card(cand["fields"], 1), partner=cand["fields"]["partner"],
                              first=first, scenario=scenario, n_turns=cand["n_turns"])
    return [{"role": "system", "content": GENERATOR_SYSTEM}, {"role": "user", "content": user}]


def prompt_sha256(cand: dict) -> str:
    return sha256_text(json.dumps(prompt_messages(cand), ensure_ascii=False, sort_keys=True))


def candidate_seed(index: int, seed: int = SEED) -> int:
    return seed + index
