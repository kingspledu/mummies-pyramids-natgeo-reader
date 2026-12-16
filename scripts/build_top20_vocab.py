import json
import os
import re
from collections import Counter

PROJ = r'C:\Users\고보민\.gemini\antigravity\scratch\mummies-pyramids-natgeo-reader'
SCENES_PATH = os.path.join(PROJ, 'data', 'scenes_data.json')
OLD_SCRIPT = os.path.join(PROJ, 'scripts', 'build_g23_vocab.py')
OUT_JS = os.path.join(PROJ, 'data', 'vocab_data.js')

with open(SCENES_PATH, encoding='utf-8') as f:
    scenes = json.load(f)

# Load base ENTRIES from build_g23_vocab.py and enrich with any missing high-difficulty words
import importlib.util
spec = importlib.util.spec_from_file_location("old_vocab", OLD_SCRIPT)
old_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old_mod)

EXTRA_HARD_ENTRIES = [
    ("dinosaur", ["dinosaurs"], "g23", "n.", "DY-nuh-sor", "공룡", "a giant prehistoric reptile that lived millions of years ago"),
    ("locate", ["located"], "g23", "v.", "LOH-kay-tid", "위치하다, 자리를 잡다", "placed or found in a certain spot"),
    ("surround", ["surrounded"], "g23", "v.", "suh-ROWN-did", "둘러싸다", "to be all around something on every side"),
    ("suppose", ["supposed"], "g23", "v.", "suh-POHZD", "~하기로 되어 있다, 추측하다", "expected or believed to be true"),
    ("include", ["include", "included", "includes", "including"], "g23", "v.", "in-KLOOD", "포함하다", "to contain as part of a whole"),
    ("separate", ["separate"], "g23", "adj.", "SEP-uh-rit", "분리된, 별개의", "set apart; not joined together"),
    ("content", ["contents"], "g23", "n.", "KAHN-tents", "내용물, 목차", "the things held inside a tomb, box, or book"),
    ("magic", ["magic", "magically"], "g23", "n./adv.", "MAJ-ih-klee", "마법; 마법처럼", "supernatural power believed to make wonders happen"),
    ("activity", ["activities"], "g23", "n.", "ak-TIV-ih-teez", "활동", "things people do for work, learning, or fun"),
    ("interest", ["interest", "interested"], "g23", "n./adj.", "IN-trist", "관심, 흥미", "wanting to know or learn more about something"),
    ("musical", ["musical"], "g23", "adj.", "MYOO-zih-kul", "음악의", "related to playing or making music"),
    ("distant", ["distant"], "g23", "adj.", "DIS-tunt", "멀리 떨어진", "very far away in time or place"),
    ("ordinary", ["ordinary"], "g23", "adj.", "OR-dih-nair-ee", "평범한, 보통의", "usual and everyday, not royal"),
    ("eyebrow", ["eyebrows"], "g23", "n.", "EYE-browz", "눈썹", "the line of hair growing above each eye"),
    ("bedding", ["bedding"], "g23", "n.", "BED-ing", "침구류 (이불·매트)", "blankets, sheets, and cushions used on a bed"),
    ("schooling", ["schooling"], "g23", "n.", "SKOO-ling", "학교 교육", "education received in a school"),
    ("floodwater", ["floodwater", "floodwaters"], "egypt", "n.", "FLUD-waw-ter", "범람수 (강이 넘친 물)", "rising river water that spreads over farmland"),
    ("mummification", ["mummification"], "proper", "n.", "mum-ih-fih-KAY-shun", "미라 제작 과정", "the ancient process of preserving a body as a mummy"),
    ("canopic", ["canopic"], "proper", "adj.", "kuh-NOH-pik", "카노푸스의 (내장 보관 단지의)", "special jars that held a mummy's internal organs"),
    ("kohl", ["kohl"], "proper", "n.", "KOHL", "콜 (고대 이집트 검은 눈화장)", "dark mineral powder worn around the eyes to cut desert glare"),
]

# Deduplicate all candidate entries by headword
all_raw = list(old_mod.ENTRIES) + EXTRA_HARD_ENTRIES
by_head = {}
for item in all_raw:
    head = item[0]
    key = head.lower()
    if key not in by_head:
        by_head[key] = item

# Count total unique real words in the 566 sentences
PRON_FRAG = set("ahn bis buhz ee fair foo fray fur gee glif gus ho hy jip jist kah kahf koo ky lits mas mee mun nay neez noo puh py ray rez roez rus sar sfinks shahb skaar sur teez tep toe tol toot tron tuh tul yuh zo zuh".split())
word_freq = Counter()
for s in scenes:
    clean = re.sub(r'\([^)]*-[^)]*\)', ' ', s['text'])
    for w in re.findall(r"[A-Za-z]+", clean):
        low = w.lower()
        if len(low) >= 2 and low not in PRON_FRAG:
            word_freq[low] += 1

TOTAL_UNIQUE_WORDS = len(word_freq)
TARGET_TOP20 = round(TOTAL_UNIQUE_WORDS * 0.20)  # 229 -> ~230

# Everyday Grade 1-2 words that should receive a lower perceived-difficulty penalty
EASY_PENALTY = set("""
ago case favorite famous important popular mirror comb doctor library museum desert valley
brick clay soil season direction bracelet necklace brain muscle healthy strange secret
forever parade leather strip accident allow decide arrive drag steal destroy soak shave
smooth sticky solid steep nearby wonderful amazed surprising actually exactly probably
normally whether dawn reed cliff base layer force mask god gods
""".split())

def est_syllables(w):
    w = re.sub(r'[^a-z]', '', w.lower())
    w = re.sub(r'e$', '', w)
    groups = re.findall(r'[aeiouy]+', w)
    return max(1, len(groups))

scored_entries = []
for key, (head, forms, cat, pos, say, ko, en) in by_head.items():
    pat = re.compile(r'\b(?:' + '|'.join(re.escape(f) for f in forms) + r')\b', re.I)
    hits = [s['sentence_num'] for s in scenes if pat.search(s['text'])]
    if not hits:
        continue

    syl = est_syllables(head)
    # 4-factor perceived difficulty score:
    # 1) Category / Domain & Pronunciation weight
    cat_w = 24.0 if cat == 'proper' else (16.5 if cat == 'egypt' else 9.0)
    # 2) Syllable & morphological complexity
    morph_w = syl * 4.5 + len(head) * 0.9
    # 3) Rarity in book (fewer occurrences = rarer/harder)
    rarity_w = 5.0 if len(hits) <= 2 else (2.5 if len(hits) <= 5 else 0.5)
    # 4) Irregular spelling/pronunciation bonus (uppercase stress in non-first syllable or tricky clusters)
    irreg_w = 4.5 if re.search(r'(ph|kh|ae|oe|gh|sc|ch|th|qu|y[a-z])', head.lower()) or '-' in say else 0.0
    # Penalty for everyday Grade 1-2 words
    pen = -14.0 if key in EASY_PENALTY else 0.0

    raw_score = cat_w + morph_w + rarity_w + irreg_w + pen
    scored_entries.append({
        "raw_score": raw_score,
        "word": head,
        "forms": sorted(set(f.lower() for f in forms)),
        "cat": cat,
        "pos": pos,
        "say": say,
        "ko": ko,
        "en": en,
        "scenes": hits[:15],
        "count": len(hits)
    })

# Sort hardest -> easiest and take exact Top 20%
scored_entries.sort(key=lambda x: (-x["raw_score"], x["word"].lower()))
selected = scored_entries[:TARGET_TOP20]

# Normalize difficulty score to 60..99 and assign rank, topPct, and star tier (5/4/3)
max_s = selected[0]["raw_score"]
min_s = selected[-1]["raw_score"]
word_index = {}
final_entries = []

for idx, e in enumerate(selected, start=1):
    norm = 60 + round(((e["raw_score"] - min_s) / max(0.01, max_s - min_s)) * 39)
    pct = max(1, round((idx / TOTAL_UNIQUE_WORDS) * 100))
    tier = 5 if pct <= 5 else (4 if pct <= 12 else 3)
    entry = {
        "rank": idx,
        "diffScore": norm,
        "tier": tier,
        "topPct": pct,
        "word": e["word"],
        "forms": e["forms"],
        "cat": e["cat"],
        "pos": e["pos"],
        "say": e["say"],
        "ko": e["ko"],
        "en": e["en"],
        "scenes": e["scenes"],
        "count": e["count"]
    }
    final_entries.append(entry)
    for f in entry["forms"]:
        word_index[f] = entry

out_payload = {
    "meta": {
        "criterion": f"전체 고유 단어 {TOTAL_UNIQUE_WORDS}개 중 실질 난이도 상위 20% ({len(final_entries)}개 표제어)",
        "totalBookWords": TOTAL_UNIQUE_WORDS,
        "topPercent": 20,
        "totalEntries": len(final_entries),
        "totalForms": len(word_index),
        "categories": {
            "proper": "고유명사 · 외래어 (발음 주의)",
            "egypt": "고대 이집트 핵심어",
            "g23": "초등 2–3학년 고난도 어휘"
        }
    },
    "entries": final_entries,
    "index": word_index
}

with open(OUT_JS, 'w', encoding='utf-8') as f:
    f.write('window.VOCAB_PACK = ' + json.dumps(out_payload, ensure_ascii=False) + ';\n')
    f.write('window.VOCAB_DATA = window.VOCAB_PACK.index;\n')

by_cat = {c: sum(1 for e in final_entries if e['cat'] == c) for c in ('proper', 'egypt', 'g23')}
by_tier = {t: sum(1 for e in final_entries if e['tier'] == t) for t in (5, 4, 3)}
print(f"Total book unique words: {TOTAL_UNIQUE_WORDS} -> Exact Top 20%: {len(final_entries)} headwords ({len(word_index)} forms)")
print(f"By category: {by_cat} | By tier: {by_tier}")
print("Hardest 10:", [(e['rank'], e['word'], e['diffScore'], f"상위 {e['topPct']}%") for e in final_entries[:10]])
print("Cutoff 5:", [(e['rank'], e['word'], e['diffScore'], f"상위 {e['topPct']}%") for e in final_entries[-5:]])
