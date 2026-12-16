import json
import os
import sys
from PIL import Image

PROJ = r'C:\Users\고보민\.gemini\antigravity\scratch\mummies-pyramids-natgeo-reader'
ILLUS_DIR = os.path.join(PROJ, 'illustrations')
MANIFEST_JS = os.path.join(PROJ, 'data', 'illustrations_manifest.js')


def is_white_row(px, y, x0, x1, thresh=238):
    step = max(1, (x1 - x0) // 120)
    xs = range(x0, x1, step)
    white = sum(1 for x in xs if all(c >= thresh for c in px[x, y][:3]))
    return (white / max(1, len(xs))) > 0.88


def is_white_col(px, x, y0, y1, thresh=238):
    step = max(1, (y1 - y0) // 120)
    ys = range(y0, y1, step)
    white = sum(1 for y in ys if all(c >= thresh for c in px[x, y][:3]))
    return (white / max(1, len(ys))) > 0.88


def trim_white_edges(im, inset=3):
    w, h = im.size
    px = im.load()
    x0, y0, x1, y1 = 0, 0, w, h
    while x0 < x1 - 16 and is_white_col(px, x0, y0, y1):
        x0 += 1
    while x1 > x0 + 16 and is_white_col(px, x1 - 1, y0, y1):
        x1 -= 1
    while y0 < y1 - 16 and is_white_row(px, y0, x0, x1):
        y0 += 1
    while y1 > y0 + 16 and is_white_row(px, y1 - 1, x0, x1):
        y1 -= 1
    return im.crop((
        min(x0 + inset, x1 - 1),
        min(y0 + inset, y1 - 1),
        max(x1 - inset, x0 + 1),
        max(y1 - inset, y0 + 1),
    ))


def center_crop_square(im):
    w, h = im.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    return im.crop((left, top, left + side, top + side))


def split_2x2_right_margin_to_square(im):
    """
    v2 rule:
    1) Reverse-scan from 89% width to strip right 14% pure white watermark margin.
    2) Detect central white dividers and split into 4 panels.
    3) Trim white borders (inset=3).
    4) Center-crop each panel to exact 1:1 square.
    """
    im = im.convert('RGB')
    w, h = im.size
    px = im.load()

    # Reverse-scan from 89% width
    gx1 = int(w * 0.89)
    while gx1 > int(w * 0.65) and is_white_col(px, gx1 - 1, int(h * 0.08), int(h * 0.92)):
        gx1 -= 1
    gx0 = 0
    while gx0 < int(w * 0.12) and is_white_col(px, gx0, int(h * 0.08), int(h * 0.92)):
        gx0 += 1
    gy0 = 0
    while gy0 < int(h * 0.12) and is_white_row(px, gy0, gx0, gx1):
        gy0 += 1
    gy1 = h
    while gy1 > int(h * 0.88) and is_white_row(px, gy1 - 1, gx0, gx1):
        gy1 -= 1

    grid = im.crop((gx0, gy0, gx1, gy1))
    gw, gh = grid.size
    gpx = grid.load()

    vx = [x for x in range(int(gw * 0.43), int(gw * 0.57)) if is_white_col(gpx, x, 5, gh - 5)]
    hy = [y for y in range(int(gh * 0.43), int(gh * 0.57)) if is_white_row(gpx, y, 5, gw - 5)]
    sx = (vx[0] + vx[-1]) // 2 if vx else gw // 2
    sy = (hy[0] + hy[-1]) // 2 if hy else gh // 2

    boxes = [
        (0, 0, sx, sy),
        (sx, 0, gw, sy),
        (0, sy, sx, gh),
        (sx, sy, gw, gh),
    ]
    squares = []
    for b in boxes:
        panel = trim_white_edges(grid.crop(b), inset=3)
        sq = center_crop_square(panel)
        squares.append(sq)
    return squares


def rebuild_manifest():
    os.makedirs(ILLUS_DIR, exist_ok=True)
    found = {}
    for fname in sorted(os.listdir(ILLUS_DIR)):
        if fname.endswith('.webp') or fname.endswith('.png'):
            sid = os.path.splitext(fname)[0]
            if sid.startswith('s') and sid[1:].isdigit():
                found[sid] = fname
    with open(MANIFEST_JS, 'w', encoding='utf-8') as f:
        f.write('window.GENERATED_SCENES = ' + json.dumps(found, ensure_ascii=False) + ';\n')
    return len(found)


def process_sheet(sheet_path, scene_ids):
    im = Image.open(sheet_path)
    squares = split_2x2_right_margin_to_square(im)
    os.makedirs(ILLUS_DIR, exist_ok=True)
    saved = []
    for sid, sq in zip(scene_ids, squares):
        if not sid:
            continue
        out_path = os.path.join(ILLUS_DIR, f'{sid}.webp')
        sq.save(out_path, format='WEBP', quality=90, method=4)
        saved.append((sid, sq.size, os.path.getsize(out_path)))
    total = rebuild_manifest()
    return saved, total


if __name__ == '__main__':
    # Usage: python crop_2x2_to_1x1.py <sheet_path> <s001,s002,s003,s004>
    if len(sys.argv) == 2 and sys.argv[1] == '--rebuild-manifest':
        cnt = rebuild_manifest()
        print(f'Manifest rebuilt: {cnt} scenes')
    elif len(sys.argv) >= 3:
        sheet_path = sys.argv[1]
        sids = [x.strip() for x in sys.argv[2].split(',')]
        saved, total = process_sheet(sheet_path, sids)
        for sid, sz, b in saved:
            print(f'  {sid}: {sz[0]}x{sz[1]} ({b//1024}KB)')
        print(f'Total manifest scenes: {total}')
    else:
        print('Usage: python crop_2x2_to_1x1.py <sheet_path> <s001,s002,s003,s004>')
