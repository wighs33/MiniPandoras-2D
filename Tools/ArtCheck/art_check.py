"""그림이 정한 기준에 맞는지 잰다. 기준 수치는 standard.json 한 곳에만 적는다(설명은 Docs/ART_STANDARD.md).

python art_check.py raw <받은 원본.png>            점 격자가 또렷하고 간격이 정수인지
python art_check.py people <사람.png ...>          점 하나 = 1px로 자른 사람의 머리 크기(키는 알려 주기만 한다)
python art_check.py size <그림.png> <키 몇 m>      몬스터나 소품을 점으로 읽은 그림의 높이가 뜻한 키와 맞는지
python art_check.py game [Art 아래 폴더]           게임에 들어 있는 스프라이트의 점 크기를 모아 본다. 월드 그림과 효과로 합격을 가린다

맞지 않으면 종료 코드 1이다. 수염이나 투구처럼 턱을 자동으로 못 찾는 사람은 그림 옆 head_marks.json에 "id": [꼭대기 줄, 턱 줄]로 적는다.
두꺼운 두건이 머리를 덮은 사람은 "id": {"face": [윗속눈썹 줄, 턱 줄]}로 적으면 머리 대신 얼굴 길이로 가린다.
"""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ART = HERE.parents[1] / "Assets/MiniPandoras/Art"
STANDARD = json.loads((HERE / "standard.json").read_text(encoding="utf-8"))
DOT_CM = 100 / STANDARD["dotsPerMeter"]


def grid(path):
    """받은 원본의 점 간격(px)과 또렷함을 세로, 가로 차례로 준다."""
    pixels = np.asarray(Image.open(path).convert("RGB")).astype(float)
    result = []
    for axis in (0, 1):
        edges = np.abs(np.diff(pixels, axis=axis)).sum(2).sum(1 - axis)
        x = np.arange(len(edges))
        length = pixels.shape[axis]
        wave = lambda count: abs((edges * np.exp(2j * np.pi * x * count / length)).sum())
        best = max(range(length // 24, length // 2), key=wave)
        result.append((length / best, float(wave(best) / edges.sum())))
    return result


def check_raw(path):
    (tall, clear_y), (wide, clear_x) = grid(path)
    clear = min(clear_y, clear_x) >= STANDARD["gridClarity"]
    whole = abs(tall - round(tall)) < .02 and abs(wide - round(wide)) < .02 and abs(tall - wide) < .02
    print(f"{'합격' if clear and whole else '어긋남'}  {Path(path).name}  점 간격 {tall:.2f} x {wide:.2f}px, 또렷함 {min(clear_y, clear_x):.2f}")
    return clear and whole


def runs(row, gap=0):
    """한 줄에서 이어진 구간들 [(시작, 끝)]. gap칸까지 끊긴 것은 잇는다."""
    found = []
    for x in np.flatnonzero(row):
        if found and x - found[-1][1] <= gap + 1:
            found[-1][1] = x
        else:
            found.append([x, x])
    return found


def head_of(image, scale=1):
    """머리카락, 두건, 투구의 꼭대기 줄과 턱 줄을 어림한다. 못 찾거나 터무니없으면 None. scale은 기준보다 몇 배 고운 그림인지."""
    pixels = np.asarray(image.convert("RGBA")).astype(int)
    solid = pixels[..., 3] > 0
    r, g, b = pixels[..., 0], pixels[..., 1], pixels[..., 2]
    skin = solid & (r >= 165) & (r > g + 12) & (g > b + 4) & (r - b >= 28) & (r - b <= 125) & (g >= 105)
    rows = min(len(skin), 48 * scale)
    faces = []   # 위에서부터 이어진 살색 덩어리
    for y in range(rows):
        for left, right in runs(skin[y], 3 * scale):
            if right - left + 1 < 6 * scale:
                continue
            face = next((f for f in faces if y - f[-1][0] <= 2 * scale and left <= f[-1][2] and right >= f[-1][1]), None)
            face.append((y, left, right)) if face else faces.append([(y, left, right)])
    faces = [f for f in faces if len(f) >= 4 * scale]
    if not faces:
        return None
    face = faces[0]
    widths = [right - left + 1 for _, left, right in face]
    widest = int(np.argmax(widths))
    chin = face[-1][0]
    for (y, _, _), width in zip(face[widest:], widths[widest:]):
        if width < widths[widest] * .5:
            chin = y - 1
            break
    middle = round(np.mean([(left + right) / 2 for _, left, right in face]))
    spans = {y: next((s for s in runs(solid[y]) if s[0] <= middle <= s[1]), None) for y in range(chin)}
    broad = max((s[1] - s[0] + 1 for s in spans.values() if s), default=0)
    top = next((y for y in range(chin) if spans[y] and spans[y][1] - spans[y][0] + 1 >= min(broad * .4, 11 * scale)), 0)
    width = lambda y: spans[y][1] - spans[y][0] + 1 if spans.get(y) else 0
    while top > 0 and width(top - 1) >= max(6 * scale, width(top) * .5):   # 둥근 정수리는 넣고 가는 삐친 머리는 뺀다
        top -= 1
    size = chin + 2 - top   # 턱 밑 외곽선 한 줄까지 머리로 센다
    return (top, chin + 2) if 18 * scale <= size <= 34 * scale else None


def head_marks(folder):
    file = Path(folder) / "head_marks.json"
    return json.loads(file.read_text(encoding="utf-8")) if file.exists() else {}


def check_people(paths, ruler=None):
    low, high = STANDARD["headDots"]
    slack = STANDARD["headMeasureError"]
    passed, drawn = {}, []
    for path in map(Path, paths):
        image = Image.open(path).convert("RGBA")
        image = image.crop(image.getbbox())
        mark = head_marks(path.parent).get(path.stem)
        face = isinstance(mark, dict)   # 두건 두께는 사람마다 달라 머리 크기를 가리므로 얼굴로 잰다
        found = mark["face"] if face else mark or head_of(image)
        size = found[1] - found[0] if found else 0
        least, most = (STANDARD["faceDots"],) * 2 if face else (low, high)
        meters = image.height * DOT_CM / 100
        passed[path.stem] = bool(found) and least - slack <= size <= most + slack and meters <= STANDARD["personMaxMeters"]
        drawn.append((path.stem, image, found, passed[path.stem]))
        how = "직접 잰 값" if mark else "자동"
        print(f"{'합격' if passed[path.stem] else '어긋남'}  {path.stem}  {'얼굴' if face else '머리'} {size or '못 찾음'}점({how}), 키 {image.height}점 = {meters:.2f}m{'' if meters <= STANDARD['personMaxMeters'] else ' (점이 기준보다 곱다)'}")
    if ruler:
        draw_ruler(drawn, ruler)
    return passed


def draw_ruler(people, out, zoom=6, rows=48):
    """머리 꼭대기와 턱에 줄을 그어 눈으로 다시 볼 그림을 만든다."""
    font = ImageFont.truetype("C:/Windows/Fonts/malgunbd.ttf", 16)
    cell, tall = 48 * zoom, rows * zoom + 30
    sheet = Image.new("RGB", (cell * min(6, len(people)), tall * -(-len(people) // 6)), (74, 84, 78))
    pen = ImageDraw.Draw(sheet)
    for k, (name, image, found, good) in enumerate(people):
        x, y = k % 6 * cell, k // 6 * tall
        box = image.crop((0, rows // 4, image.width, rows // 2)).getbbox() or (0, 0, image.width, 1)
        left = (box[0] + box[2]) // 2 - 24
        part = image.crop((left, 0, left + 48, rows)).resize((cell, rows * zoom), Image.NEAREST)
        sheet.paste(part, (x, y + 30), part)
        for line in found or ():
            pen.line((x + 4, y + 30 + line * zoom, x + cell - 4, y + 30 + line * zoom), fill=(255, 226, 70), width=2)
        size = f"{found[1] - found[0]}점" if found else "못 찾음"
        pen.text((x + cell / 2, y + 15), f"{name} {size} {'합격' if good else '어긋남'}", fill="white" if good else (255, 150, 130), font=font, anchor="mm")
    sheet.save(out)


def check_size(path, meters):
    image = Image.open(path).convert("RGBA")
    tall = image.crop(image.getbbox()).height
    want = meters * STANDARD["dotsPerMeter"]
    good = abs(tall - want) <= max(2, want * .1)
    print(f"{'합격' if good else '어긋남'}  {Path(path).name}  높이 {tall}점, 뜻한 높이 {want:.0f}점({meters}m)")
    return good


def block(image):
    """그림의 점 하나가 몇 px인지. 색이 바뀌는 자리가 모두 같은 간격에 놓이는 가장 큰 간격이다."""
    pixels = np.asarray(image.convert("RGBA")).astype(int)
    pixels[pixels[..., 3] == 0] = 0
    changes = [(np.abs(np.diff(pixels, axis=axis)).max(2) > 6).sum(1 - axis) for axis in (0, 1)]
    if min(c.sum() for c in changes) == 0:
        return None
    for size in (8, 6, 5, 4, 3, 2):
        if all(max(c[start::size].sum() for start in range(size)) >= c.sum() * .985 for c in changes):
            return size
    return 1


def group_of(folder):
    under = lambda names: any(folder == name or folder.startswith(name + "/") for name in names)
    return "화면 그림(기준 밖)" if under(STANDARD["screenArt"]) else "효과" if under(STANDARD["effects"]) else "월드"


def check_game(under=""):
    found, skipped = defaultdict(lambda: defaultdict(Counter)), Counter()
    for path in sorted((ART / under).rglob("*.png")):
        meta = path.with_name(path.name + ".meta")
        text = meta.read_text(encoding="utf-8", errors="replace") if meta.exists() else ""
        ppu = re.search(r"spritePixelsToUnits: ([\d.]+)", text)
        kind = re.search(r"textureType: (\d+)", text)
        parts = path.relative_to(ART).parts
        folder = "/".join(parts[:2]) if len(parts) > 2 else parts[0]
        if not ppu or not kind or kind.group(1) != "8":
            skipped[folder] += 1   # 모델이나 땅에 붙는 텍스처는 붙는 크기를 알아야 잴 수 있다
            continue
        size = block(Image.open(path))
        if size:
            found[group_of(folder)][folder][round(100 * size / float(ppu.group(1)), 2)] += 1
    if not found and not skipped:
        print(f"불합격: {ART / under}에 잴 그림이 없음. 폴더는 Art 아래 이름으로 적는다(예: DotCharacters)")
        return False
    right = lambda cm: abs(cm - DOT_CM) <= .05
    wrong = {}
    for group, folders in found.items():
        total = sum(sum(sizes.values()) for sizes in folders.values())
        wrong[group] = sum(n for sizes in folders.values() for cm, n in sizes.items() if not right(cm))
        print(f"== {group}: {total}장 가운데 {wrong[group]}장이 {DOT_CM:.2f}cm가 아님")
        for folder, sizes in folders.items():
            if not all(right(cm) for cm in sizes):
                print(f"   {folder}: " + ", ".join(f"{cm}cm {n}장" for cm, n in sizes.most_common(5)))
    if skipped:
        print("== 텍스처라 재지 못함: " + ", ".join(f"{folder} {n}장" for folder, n in skipped.items()))
    return wrong.get("월드", 0) == 0 and wrong.get("효과", 0) == 0


if __name__ == "__main__":
    command, rest = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if command == "raw":
        good = all([check_raw(path) for path in rest])
    elif command == "people":
        good = all(check_people(rest, "head_check.png" if len(rest) > 1 else None).values())
    elif command == "size":
        good = check_size(rest[0], float(rest[1]))
    elif command == "game":
        good = check_game(*rest)
    else:
        sys.exit(__doc__)
    sys.exit(0 if good else 1)
