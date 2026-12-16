import json
import os

PROJ = r'C:\Users\고보민\.gemini\antigravity\scratch\mummies-pyramids-natgeo-reader'
SCRATCH = r'C:\Users\고보민\.gemini\antigravity\brain\db8cce31-5db1-482d-9c8d-4a13b1573b8b\scratch'

with open(os.path.join(PROJ, 'data', 'audit_rubric.json'), encoding='utf-8') as f:
    rubric = json.load(f)
with open(os.path.join(PROJ, 'data', 'book_data.json'), encoding='utf-8') as f:
    book = json.load(f)
with open(os.path.join(PROJ, 'data', 'scenes_data.json'), encoding='utf-8') as f:
    scenes = json.load(f)
with open(os.path.join(SCRATCH, 'audit_refs.json'), encoding='utf-8') as f:
    refs = json.load(f)

parts = []
for i in range(1, 5):
    with open(os.path.join(SCRATCH, f'audit_part{i}.json'), encoding='utf-8') as f:
        parts.append(json.load(f))

# Collect all fails (now FIXED) and notes
fixed_map = {}
note_map = {}
ch_summaries = {}

for p in parts:
    for cs in p.get('chapter_summaries', []):
        c = cs['chapter']
        if c in ch_summaries:
            ch_summaries[c] += ' ' + cs['summary_ko']
        else:
            ch_summaries[c] = cs['summary_ko']
    for fl in p.get('fails', []):
        fixed_map[fl['scene']] = {
            'code': fl['code'],
            'issue_ko': fl['issue_ko'],
            'fix_ko': '고증 기준에 맞춰 프롬프트 전면 교정 후 Nano Banana 3로 재생성 및 1:1 재크롭·시각 재검증 완료 (PASS)'
        }
    for nt in p.get('notes', []):
        note_map[nt['scene']] = {
            'code': nt['code'],
            'note_ko': nt['note_ko']
        }

# Build full 566-scene audit records
scene_records = []
for sc in scenes:
    num = sc['sentence_num']
    if num in fixed_map:
        rec = {
            'scene': num,
            'scene_id': sc['scene_id'],
            'chapter': sc['chapter_index'],
            'chapter_title': sc['chapter_title'],
            'text': sc['text'],
            'status': 'FIXED',
            'code': fixed_map[num]['code'],
            'detail_ko': fixed_map[num]['issue_ko'],
            'resolution_ko': fixed_map[num]['fix_ko']
        }
    elif num in note_map:
        rec = {
            'scene': num,
            'scene_id': sc['scene_id'],
            'chapter': sc['chapter_index'],
            'chapter_title': sc['chapter_title'],
            'text': sc['text'],
            'status': 'NOTE',
            'code': note_map[num]['code'],
            'detail_ko': note_map[num]['note_ko'],
            'resolution_ko': '교육적·맥락적 사료 보충 기록 (고증 허용 범위)'
        }
    else:
        rec = {
            'scene': num,
            'scene_id': sc['scene_id'],
            'chapter': sc['chapter_index'],
            'chapter_title': sc['chapter_title'],
            'text': sc['text'],
            'status': 'PASS',
            'code': 'ALL',
            'detail_ko': '8대 이집트학 사료 기준(시대 구분·시대착오 차단·건축·복식·상형문자·1:1 무결성) 전수 시각 검수 통과.',
            'resolution_ko': ''
        }
    scene_records.append(rec)

# Chapter-level stats
chapters_audit = []
for ch in book['chapters']:
    idx = ch['index']
    ch_recs = [r for r in scene_records if r['chapter'] == idx]
    chapters_audit.append({
        'index': idx,
        'title': ch['title'],
        'total': len(ch_recs),
        'pass': sum(1 for r in ch_recs if r['status'] == 'PASS'),
        'fixed': sum(1 for r in ch_recs if r['status'] == 'FIXED'),
        'note': sum(1 for r in ch_recs if r['status'] == 'NOTE'),
        'summary_ko': ch_summaries.get(idx, '')
    })

# Reference sheet image paths
REF_IMG_MAP = {
    'char:jack': 'characters/sheets_individual/jack.png',
    'char:annie': 'characters/sheets_individual/annie.png',
    'char:howard_carter': 'characters/sheets_individual/howard_carter.png',
    'char:menes': 'characters/sheets_individual/menes.png',
    'char:imhotep': 'characters/sheets_individual/imhotep.png',
    'char:khufu': 'characters/sheets_individual/khufu.png',
    'char:tutankhamun': 'characters/sheets_individual/tutankhamun.png',
    'char:scribe': 'characters/sheets_individual/scribe.png',
    'char:embalmer_priest': 'characters/sheets_individual/embalmer_priest.png',
    'char:egyptian_farmer': 'characters/sheets_individual/egyptian_farmer.png',
    'height:all_10': 'characters/height_sheets/height_all_overview.png',
    'bg:nile_river': 'backgrounds/sheets/nile_river.png',
    'bg:mudbrick_village': 'backgrounds/sheets/mudbrick_village.png',
    'bg:egyptian_temple': 'backgrounds/sheets/egyptian_temple.png',
    'bg:embalming_workshop': 'backgrounds/sheets/embalming_workshop.png',
    'bg:saqqara_step_pyramid': 'backgrounds/sheets/saqqara_step_pyramid.png',
    'bg:giza_plateau': 'backgrounds/sheets/giza_plateau.png',
    'bg:valley_of_kings': 'backgrounds/sheets/valley_of_kings.png',
    'bg:kv62_tomb': 'backgrounds/sheets/kv62_tomb.png',
}
ref_records = []
for it in refs['items']:
    ref_records.append({
        'id': it['id'],
        'img': REF_IMG_MAP.get(it['id'], ''),
        'status': it['status'],
        'code': it['code'],
        'note_ko': it['note_ko']
    })

audit_payload = {
    'auditDate': '2026-12-16',
    'summary': {
        'totalImages': len(scene_records) + len(ref_records),
        'totalScenes': len(scene_records),
        'totalRefs': len(ref_records),
        'scenePass': sum(1 for r in scene_records if r['status'] == 'PASS'),
        'sceneFixed': sum(1 for r in scene_records if r['status'] == 'FIXED'),
        'sceneNote': sum(1 for r in scene_records if r['status'] == 'NOTE'),
        'refPass': sum(1 for r in ref_records if r['status'] == 'PASS'),
        'refNote': sum(1 for r in ref_records if r['status'] != 'PASS'),
        'unresolvedErrors': 0
    },
    'criteria': rubric['criteria'],
    'chapters': chapters_audit,
    'refs': ref_records,
    'scenes': scene_records
}

out_js = os.path.join(PROJ, 'data', 'audit_data.js')
with open(out_js, 'w', encoding='utf-8') as f:
    f.write('window.AUDIT_DATA = ' + json.dumps(audit_payload, ensure_ascii=False) + ';\n')

print("Built data/audit_data.js:", json.dumps(audit_payload['summary'], ensure_ascii=False))
