import json
import os
import re

PROJ = r'C:\Users\고보민\.gemini\antigravity\scratch\mummies-pyramids-natgeo-reader'
SCENES_PATH = os.path.join(PROJ, 'data', 'scenes_data.json')
CHARS_PATH = os.path.join(PROJ, 'data', 'characters.json')
BGS_PATH = os.path.join(PROJ, 'data', 'backgrounds.json')
OUT_SHEETS = os.path.join(PROJ, 'data', 'sheets_142.json')

with open(SCENES_PATH, encoding='utf-8') as f:
    scenes = json.load(f)
with open(CHARS_PATH, encoding='utf-8') as f:
    chars = {c['id']: c for c in json.load(f)['characters']}
with open(BGS_PATH, encoding='utf-8') as f:
    bgs = {b['id']: b for b in json.load(f)['locations']}

# Short identity tokens for concise, non-crowded 2x2 prompts
CHAR_TOKENS = {
    'jack': 'Jack (9yo boy, neat short light-brown hair, round wire glasses, light-blue shirt, khaki vest, backpack)',
    'annie': 'Annie (7yo girl, shoulder-length light-brown hair, terracotta t-shirt, khaki shorts)',
    'howard_carter': 'Howard Carter (48yo 1922 British archaeologist, mustache, khaki linen safari jacket, tie, fedora/pith helmet)',
    'menes': 'Pharaoh Menes (ancient Egyptian king c.3100 BCE, white-and-red Double Crown, false beard, white linen kilt)',
    'imhotep': 'Imhotep (Old Kingdom royal architect c.2650 BCE, shaven head, long white pleated linen robe, papyrus scroll)',
    'khufu': 'Pharaoh Khufu (Old Kingdom king c.2560 BCE, gold-and-lapis striped nemes headcloth, white linen kilt)',
    'tutankhamun': 'King Tutankhamun (18yo New Kingdom pharaoh c.1323 BCE, bronze skin, kohl eyes, gold-blue nemes, ornate gold collar)',
    'scribe': 'ancient Egyptian scribe (20s Egyptian man, black braided wig, white linen kilt, reed brush and wooden palette)',
    'embalmer_priest': 'ancient Egyptian embalmer priest (shaven head, white linen priestly wrap and sash, solemn)',
    'egyptian_farmer': 'ancient Egyptian farmer (sun-tanned 30s Egyptian man, simple white linen kilt, barefoot)'
}

def detect_context(sc):
    t = sc['text']
    ch = sc['chapter_index']
    tl = t.lower()

    # Detect characters
    matched_chars = []
    if re.search(r'\bJack\b', t) or sc.get('speaker') in ('Jack', 'Jack and Annie'):
        matched_chars.append(CHAR_TOKENS['jack'])
    if re.search(r'\bAnnie\b', t) or sc.get('speaker') in ('Annie', 'Jack and Annie'):
        matched_chars.append(CHAR_TOKENS['annie'])
    if re.search(r'\b(Howard Carter|Carter)\b', t):
        matched_chars.append(CHAR_TOKENS['howard_carter'])
    if re.search(r'\bMenes\b', t):
        matched_chars.append(CHAR_TOKENS['menes'])
    if re.search(r'\bImhotep\b', t):
        matched_chars.append(CHAR_TOKENS['imhotep'])
    if re.search(r'\bKhufu\b', t):
        matched_chars.append(CHAR_TOKENS['khufu'])
    if re.search(r'\b(Tutankhamun|King Tut|Tut)\b', t):
        matched_chars.append(CHAR_TOKENS['tutankhamun'])
    if re.search(r'\bscribe', tl):
        matched_chars.append(CHAR_TOKENS['scribe'])
    if re.search(r'\b(embalmer|anubis|priest)\b', tl) and ch in (6, 7):
        matched_chars.append(CHAR_TOKENS['embalmer_priest'])
    if re.search(r'\b(farmer|worker|builder)\b', tl) and ch in (3, 4, 8):
        matched_chars.append(CHAR_TOKENS['egyptian_farmer'])

    # Detect historical era + location + specific guardrails
    if ch in (1, 2):
        era = 'Modern documentary & Ancient Egypt overview'
        loc = 'sunlit museum gallery or Egyptian desert plateau with ancient pyramids in distance'
        guard = 'authentic National Geographic photography'
    elif ch == 3:
        era = 'Ancient Egypt (c. 3100–2500 BCE)'
        if 'nile' in tl or 'flood' in tl or 'boat' in tl or 'papyrus' in tl:
            loc = 'fertile green Nile River valley with papyrus reeds, date palms, and wooden linen-sail boats'
        else:
            loc = 'ancient Nile valley contrasting dark fertile soil with golden Sahara desert'
        guard = 'NO camels, NO modern objects, authentic ancient Egyptian linen clothing'
    elif ch == 4:
        era = 'Ancient Egypt Everyday Life'
        if 'scribe' in tl or 'hieroglyph' in tl or 'school' in tl or 'papyrus' in tl:
            loc = 'sunlit ancient Egyptian temple courtyard school with papyrus scrolls and authentic carved hieroglyphs'
        else:
            loc = 'ancient Egyptian sun-dried mudbrick village with flat roofs, clay jars, and reed mats'
        guard = 'NO camels, NO modern items, authentic white linen clothing and kohl eyeliner'
    elif ch == 5:
        era = 'Ancient Egyptian Religion & Temples'
        loc = 'monumental ancient Egyptian sandstone temple with painted carved reliefs and golden desert sunbeams'
        guard = 'authentic Egyptian iconography and hieroglyphs, NO fantasy CGI, NO Greek/Roman columns'
    elif ch == 6:
        era = 'Ancient Egyptian Mummification (Per-Nefer)'
        loc = 'stone-walled Per-Nefer embalming chamber lit by oil lamps, limestone table, natron salt bowls, four alabaster canopic jars, white linen bandages'
        guard = 'respectful National Geographic archaeological documentary tone, authentic linen bandages and amulets'
    elif ch == 7:
        era = 'Ancient Egyptian Royal Funeral'
        loc = 'Nile riverbank and rocky necropolis pathway with wooden funerary barque, white-robed mourners, and offering tables'
        guard = 'authentic New/Old Kingdom funerary procession, NO camels, NO modern crowds'
    elif ch == 8:
        era = 'Old Kingdom Pyramid Age (c. 2650–2500 BCE)'
        if 'step' in tl or 'imhotep' in tl or 'saqqara' in tl:
            loc = 'Saqqara desert plateau with the six-tiered limestone Step Pyramid of Djoser'
        elif 'sphinx' in tl or 'khafre' in tl:
            loc = 'Giza limestone plateau with the Great Sphinx and smooth white-cased pyramids'
        else:
            loc = 'Old Kingdom Giza plateau with Great Pyramid covered in smooth gleaming white Tura limestone and skilled Egyptian workers pulling stone sledges on ramps'
        guard = 'organized skilled workers NOT whipped slaves, NO camels, smooth white limestone casing on newly built pyramids'
    elif ch == 9:
        era = 'New Kingdom Valley of the Kings & Tomb Protection'
        loc = 'arid limestone cliffs of the Valley of the Kings near Thebes with hidden rock-cut tomb passages and gilded burial goods'
        guard = 'strictly NO built pyramids in Valley of the Kings, authentic New Kingdom rock-cut tomb'
    elif ch == 10:
        era = '1922 Howard Carter Discovery of KV62 (Valley of the Kings)'
        loc = '1922 archaeological excavation in the arid Valley of the Kings and dimly lit rock-cut tomb KV62 packed with golden shrines, chariots, and alabaster vessels'
        guard = '1920s khaki field clothing, candles/oil lamps, wooden crates, strictly NO modern smartphones/flashlights and NO pyramids in Valley of the Kings'
    elif ch == 11:
        era = 'King Tutankhamun Royal Treasures (Egyptian Museum Documentary)'
        loc = 'National Geographic archival museum studio photography of authentic 18th Dynasty Tutankhamun artifacts with dramatic soft museum lighting'
        guard = 'exact authentic Egyptian artifact craftsmanship (ivory, gold, lapis lazuli, carnelian, inlaid wood)'
    elif ch == 12:
        era = 'Legacy of Ancient Egypt (Modern Documentary)'
        loc = 'golden-hour National Geographic documentary photography of Giza pyramids, museum artifacts, and Egyptologists studying hieroglyphs'
        guard = 'authentic modern documentary photography'
    else:
        era = 'Modern Research & Museums (Chapter 13)'
        loc = 'bright library reading table with open ancient Egypt books, Egyptian museum exhibit hall, or documentary study space'
        guard = 'clean natural documentary photography, NO garbled readable text on book covers'

    return matched_chars, era, loc, guard


def build_panel_desc(sc):
    matched_chars, era, loc, guard = detect_context(sc)
    clean_text = re.sub(r'\s+', ' ', sc['text']).strip()
    parts = [f"Scene #{sc['sentence_num']} ({era}): Visual National Geographic documentary photograph illustrating \"{clean_text}\"."]
    if matched_chars:
        parts.append("Characters: " + "; ".join(matched_chars) + ".")
    parts.append(f"Setting: {loc}.")
    parts.append(f"Historical accuracy: {guard}.")
    return " ".join(parts)


sheets = []
for i in range(0, len(scenes), 4):
    chunk = scenes[i:i + 4]
    sheet_num = (i // 4) + 1
    sheet_id = f"sheet_{sheet_num:03d}"
    sids = [c['scene_id'] for c in chunk]
    # Pad last sheet (566 % 4 = 2 -> 2 panels + 2 complementary Egypt documentary panels ignored on crop)
    labels = ['Panel 1 (Top-Left)', 'Panel 2 (Top-Right)', 'Panel 3 (Bottom-Left)', 'Panel 4 (Bottom-Right)']
    panel_lines = []
    for idx in range(4):
        if idx < len(chunk):
            panel_lines.append(f"{labels[idx]}: {build_panel_desc(chunk[idx])}")
        else:
            panel_lines.append(f"{labels[idx]}: National Geographic golden-hour documentary photograph of the Giza pyramids and Nile palm trees under clear sky.")

    full_prompt = (
        "National Geographic documentary photography 2x2 photographic contact sheet on a 16:9 horizontal canvas. "
        "CRITICAL LAYOUT: Place the 2x2 grid of 4 distinct photographs STRICTLY inside the LEFT 86% of the canvas with thin crisp pure-white (#FFFFFF) dividing lines between the 4 panels, "
        "and leave the RIGHT 14% of the canvas completely blank pure solid white (#FFFFFF) as an empty watermark margin. "
        "CRITICAL 1:1 SAFE COMPOSITION: In EVERY panel, compose the main subject, faces, and key artifacts centered inside the central 1:1 square safe zone so center-square cropping preserves 100% of the subject without cutting off heads or objects. "
        "STYLE: Authentic National Geographic full-frame DSLR photorealistic photography, natural light, real textures, strictly NO illustration, NO cartoon, NO 3D CGI, NO text, NO captions, NO numbers, NO borders.\n"
        + "\n".join(panel_lines)
    )

    sheets.append({
        'sheet_id': sheet_id,
        'sheet_num': sheet_num,
        'scene_ids': sids,
        'prompt': full_prompt
    })

with open(OUT_SHEETS, 'w', encoding='utf-8') as f:
    json.dump(sheets, f, ensure_ascii=False, indent=2)

print(f"Built {len(sheets)} sheets covering all {len(scenes)} sentences (avg prompt len: {sum(len(s['prompt']) for s in sheets)//len(sheets)} chars)!")
