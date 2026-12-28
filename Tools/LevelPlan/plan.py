"""맵 계획도: 칸 격자에 바닥·높이·충돌·구역·출구를 적고, 길을 검사하고, 도시개발계획도처럼 그린다.

맵을 짓기 전에 길부터 정하는 도구다. 여기 적은 격자(kind, height, solid)는 맵을 지을 때 그대로 밑바탕이 된다.
좌표: 칸 (x, y)는 왼쪽 위가 (0, 0)이고 아래로 +y다. 높이는 칸 단위이고, 걸어서 넘는 높이 차이는 STEP까지다(계단 칸은 STAIR까지).
"""
import math
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageFont

STEP, STAIR = 0.5, 1.01
FONT = "C:/Windows/Fonts/malgun.ttf"
BOLD = "C:/Windows/Fonts/malgunbd.ttf"

GROUND = {
    "rock": (206, 200, 188), "wall": (120, 116, 118), "grass": (214, 226, 186), "path": (233, 214, 176), "cobble": (222, 219, 212),
    "floor": (232, 224, 212), "rampart": (226, 208, 188), "stairs": (246, 240, 226), "wood": (224, 190, 146), "water": (160, 200, 222),
    "pit": (128, 126, 142), "serpent": (196, 214, 178), "stone": (222, 226, 224),
}
INK = (52, 46, 44)
BLOCKED = (206, 62, 52)
CANOPY = (54, 136, 74)
PAPER = (250, 247, 238)
ZONES = [(38, 98, 176), (176, 78, 28), (112, 62, 158), (20, 128, 118), (184, 40, 98), (96, 104, 20), (28, 110, 60), (150, 90, 0), (70, 70, 160), (130, 40, 40),
         (0, 110, 150), (120, 80, 60)]
LINKS = {
    "way": ((36, 92, 200), "드나드는 길"), "bar": ((214, 120, 0), "한쪽에서만 여는 지름길"), "drop": ((160, 40, 150), "뛰어내리는 길(되돌아오지 못함)"),
    "lift": ((0, 140, 130), "승강기"), "shut": ((150, 30, 30), "경보 뒤 닫히는 길"),
}


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else FONT, size)


class Plan:
    def __init__(self, map_id, name, width, height, idea, outside="rock"):
        self.id, self.name, self.width, self.height, self.idea = map_id, name, width, height, idea
        self.kind = np.full((height, width), outside, dtype=object)
        self.level = np.zeros((height, width))
        self.solid = np.ones((height, width), dtype=bool)
        self.faces = np.zeros((height, width), dtype=bool)
        self.yy, self.xx = np.mgrid[0:height, 0:width]
        self.zones, self.props, self.trees, self.exits, self.jumps, self.rewards = [], [], [], {}, [], []

    # ── 자리 ──
    def rect(self, x0, y0, x1, y1):
        return (self.xx >= x0) & (self.xx < x1) & (self.yy >= y0) & (self.yy < y1)

    def disc(self, cx, cy, r):
        return np.hypot(self.xx + 0.5 - cx, self.yy + 0.5 - cy) <= r

    def ring(self, cx, cy, r0, r1):
        d = np.hypot(self.xx + 0.5 - cx, self.yy + 0.5 - cy)
        return (d > r0) & (d <= r1)

    def poly(self, points):
        image = Image.new("1", (self.width * 4, self.height * 4))
        ImageDraw.Draw(image).polygon([(x * 4, y * 4) for x, y in points], fill=1)
        return np.array(image, dtype=float).reshape(self.height, 4, self.width, 4).mean(axis=(1, 3)) >= 0.5

    def along(self, points, width):
        """꺾은선 둘레 너비 width의 자리와, 자리마다 선을 따라 온 몫(0~1)."""
        best = np.full(self.kind.shape, np.inf)
        share = np.zeros(self.kind.shape)
        total = sum(math.dist(a, b) for a, b in zip(points, points[1:]))
        done = 0.0
        for (ax, ay), (bx, by) in zip(points, points[1:]):
            dx, dy = bx - ax, by - ay
            length = math.hypot(dx, dy)
            if length == 0:
                continue
            t = np.clip(((self.xx + 0.5 - ax) * dx + (self.yy + 0.5 - ay) * dy) / (length * length), 0, 1)
            d = np.hypot(self.xx + 0.5 - ax - t * dx, self.yy + 0.5 - ay - t * dy)
            closer = d < best
            best[closer] = d[closer]
            share[closer] = ((done + t * length) / total)[closer]
            done += length
        return best <= width / 2, share

    # ── 바닥 ──
    def floor(self, mask, kind, level=0.0):
        self.kind[mask] = kind
        self.level[mask] = level[mask] if np.ndim(level) else level
        self.solid[mask] = False

    def ramp(self, points, width, low, high, kind):
        mask, share = self.along(points, width)
        self.floor(mask, kind, low + (high - low) * share)

    def stairs(self, x0, y0, x1, y1, toward, low, high):
        """toward(n, s, e, w) 쪽으로 low에서 high까지 오르는 계단."""
        mask = self.rect(x0, y0, x1, y1)
        count = (y1 - y0) if toward in "ns" else (x1 - x0)
        at = {"n": y1 - 1 - self.yy, "s": self.yy - y0, "e": self.xx - x0, "w": x1 - 1 - self.xx}[toward]
        self.floor(mask, "stairs", low + (high - low) * (at + 0.5) / count)

    def block(self, mask, kind="wall", level=None):
        self.kind[mask] = kind
        self.solid[mask] = True
        if level is not None:
            self.level[mask] = level

    def prop(self, *cells, w=1, h=1):
        """발밑을 막는 물건. cells는 왼쪽 위 칸들."""
        for x, y in cells:
            self.props.append((x, y, w, h))
            self.solid[y:y + h, x:x + w] = True

    def tree(self, *cells, r=1.7):
        for x, y in cells:
            self.trees.append((x, y, r))
            self.solid[y, x] = True

    def zone(self, code, name, x0, y0, x1, y1):
        self.zones.append((code, name, x0, y0, x1, y1))

    def exit(self, name, kind, code, label, *cells):
        self.exits[name] = (kind, code, label, cells)
        for x, y in cells:
            if self.kind[y, x] == "wall":                           # 벽을 뚫은 문은 문 앞 바닥 높이다
                near = [(x + dx, y + dy) for dx, dy in ((0, 1), (0, -1), (1, 0), (-1, 0))]
                level = [self.level[b, a] for a, b in near if 0 <= a < self.width and 0 <= b < self.height and not self.solid[b, a] and self.kind[b, a] != "wall"]
                self.level[y, x] = level[0] if level else 0
                self.kind[y, x] = "floor"
            self.solid[y, x] = False

    def jump(self, start, end):
        self.jumps.append((start, end))

    def reward(self, *cells):
        self.rewards.extend(cells)

    def finish(self):
        """높은 땅의 남쪽 면이 서는 자리(면 바로 아래 칸)는 걷지 못한다."""
        north = np.vstack([self.level[:1], self.level[:-1]])
        walk = ~self.solid
        above = np.vstack([walk[:1], walk[:-1]])
        stairs = self.kind == "stairs"
        near = np.vstack([stairs[:1], stairs[:-1]]) | stairs
        self.faces = walk & above & (north - self.level >= 1) & ~near & (self.kind != "serpent")
        for _, _, _, cells in self.exits.values():
            for x, y in cells:
                self.faces[y, x] = False
        self.solid |= self.faces
        return self

    # ── 검사 ──
    def neighbours(self, x, y):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < self.width and 0 <= ny < self.height and not self.solid[ny, nx]:
                gap = abs(self.level[ny, nx] - self.level[y, x])
                stairs = "stairs" in (self.kind[y, x], self.kind[ny, nx]) or "serpent" == self.kind[y, x] == self.kind[ny, nx]
                if gap <= (STAIR if stairs else STEP):
                    yield nx, ny
        for start, end in self.jumps:
            if (x, y) == start:
                yield end


def flood(maps, links, starts, shut=(), banned=lambda m, x, y: False):
    """걸어서 닿는 칸마다의 걸음 수와 바로 앞 칸. links는 (맵, 출구, 맵, 출구, 되돌아올 수 있는지, 이름)이다."""
    doors = {}
    for a, exit_a, b, exit_b, both, name in links:
        if name in shut:
            continue
        for cell in maps[a].exits[exit_a][3]:
            doors.setdefault((a, *cell), []).append((b, *maps[b].exits[exit_b][3][0]))
        if both:
            for cell in maps[b].exits[exit_b][3]:
                doors.setdefault((b, *cell), []).append((a, *maps[a].exits[exit_a][3][0]))
    steps = {start: 0 for start in starts}
    before = {start: None for start in starts}
    queue = deque(starts)
    while queue:
        node = queue.popleft()
        m, x, y = node
        for near in [(m, nx, ny) for nx, ny in maps[m].neighbours(x, y)] + doors.get(node, []):
            if near not in steps and not banned(*near):
                steps[near] = steps[node] + 1
                before[near] = node
                queue.append(near)
    return steps, before


# ── 그리기 ──

def dashed(draw, a, b, colour, width, dash=14, gap=8):
    length = math.dist(a, b)
    ux, uy = (b[0] - a[0]) / length, (b[1] - a[1]) / length
    at = 0.0
    while at < length:
        end = min(at + dash, length)
        draw.line([(a[0] + ux * at, a[1] + uy * at), (a[0] + ux * end, a[1] + uy * end)], fill=colour, width=width)
        at = end + gap


def tag(draw, x, y, text, colour, size=20):
    face = font(size, True)
    w = draw.textlength(text, font=face) + size * 0.6
    draw.rounded_rectangle((x, y, x + w, y + size * 1.35), 4, fill=colour)
    draw.text((x + size * 0.3, y - size * 0.02), text, font=face, fill="white")
    return w


def draw_plan(plan, cell=16):
    c = cell
    w, h = plan.width * c, plan.height * c
    levels = plan.level[~plan.solid]
    low, high = levels.min(), max(levels.max(), levels.min() + 1)
    ground = np.zeros((plan.height, plan.width, 3))
    for y in range(plan.height):
        for x in range(plan.width):
            colour = np.array(GROUND[plan.kind[y, x]], dtype=float)
            if plan.kind[y, x] not in ("rock", "wall", "water", "pit"):
                # 높을수록 밝고 따뜻하게, 낮을수록 어둡게.
                t = (plan.level[y, x] - low) / (high - low)
                colour = colour * (0.9 + 0.12 * t) + np.array((10, 4, -8)) * t
            ground[y, x] = colour
    image = Image.fromarray(np.clip(ground, 0, 255).astype(np.uint8)).resize((w, h), Image.NEAREST)
    draw = ImageDraw.Draw(image)

    # 충돌은 모두 빨간 빗금. 맵 밖 바위는 옅게.
    hatch = Image.new("RGBA", (w, h))
    lines = ImageDraw.Draw(hatch)
    for k in range(-h, w, 7):
        lines.line([(k, h), (k + h, 0)], fill=(*BLOCKED, 255), width=2)
    strength = np.where(plan.solid, 200, 0)
    for kind, share in (("rock", 46), ("pit", 60), ("wall", 110)):
        strength[plan.solid & (plan.kind == kind)] = share
    strength = strength.astype(np.uint8)
    mask = Image.fromarray(strength, "L").resize((w, h), Image.NEAREST)
    alpha = Image.fromarray((np.array(hatch)[..., 3] / 255 * np.array(mask)).astype(np.uint8), "L")
    image.paste(hatch.convert("RGB"), (0, 0), alpha)

    # 벽·절벽 테두리와 계단 결.
    for y in range(plan.height):
        for x in range(plan.width):
            for nx, ny, line in ((x + 1, y, ((x + 1) * c, y * c, (x + 1) * c, (y + 1) * c)), (x, y + 1, (x * c, (y + 1) * c, (x + 1) * c, (y + 1) * c))):
                if nx >= plan.width or ny >= plan.height:
                    continue
                walkable = not plan.solid[y, x] and not plan.solid[ny, nx]
                gap = abs(plan.level[y, x] - plan.level[ny, nx])
                stairs = "stairs" in (plan.kind[y, x], plan.kind[ny, nx])
                if walkable and gap > (STAIR if stairs else STEP):
                    draw.line(line, fill=INK, width=4)
                elif (plan.kind[y, x] in ("rock", "wall", "water", "pit")) != (plan.kind[ny, nx] in ("rock", "wall", "water", "pit")):
                    draw.line(line, fill=INK, width=2)
            if plan.kind[y, x] == "stairs":
                across = abs(plan.level[y, x] - plan.level[y, min(x + 1, plan.width - 1)]) < 0.01 or plan.kind[y, min(x + 1, plan.width - 1)] != "stairs" and \
                    abs(plan.level[y, x] - plan.level[y, x - 1]) < 0.01
                for k in range(0, c, 5):
                    draw.line((x * c, y * c + k, (x + 1) * c, y * c + k) if across else (x * c + k, y * c, x * c + k, (y + 1) * c), fill=(150, 138, 120), width=1)
            if plan.faces[y, x]:
                for k in range(0, c, 4):
                    draw.line((x * c + k, y * c, x * c + k, y * c + c * 0.7), fill=(90, 78, 70), width=1)
    for x, y, pw, ph in plan.props:
        draw.rectangle((x * c + 2, y * c + 2, (x + pw) * c - 3, (y + ph) * c - 3), outline=(110, 40, 30), width=2)
    for x, y, r in plan.trees:
        cx, cy = (x + 0.5) * c, (y - 0.4) * c
        steps = 18
        for k in range(0, steps, 2):
            draw.arc((cx - r * c, cy - r * c, cx + r * c, cy + r * c), k * 360 / steps, (k + 1) * 360 / steps, fill=CANOPY, width=3)
    for x, y in plan.rewards:
        cx, cy = (x + 0.5) * c, (y + 0.5) * c
        draw.polygon([(cx, cy - 9), (cx + 9, cy), (cx, cy + 9), (cx - 9, cy)], fill=(255, 208, 60), outline=INK)
    for (ax, ay), (bx, by) in plan.jumps:
        a, b = ((ax + 0.5) * c, (ay + 0.5) * c), ((bx + 0.5) * c, (by + 0.5) * c)
        colour = LINKS["drop"][0]
        draw.line([a, b], fill=colour, width=5)
        arrow(draw, a, b, colour, 13)
    for i, (code, _, x0, y0, x1, y1) in enumerate(plan.zones):
        colour = ZONES[i % len(ZONES)]
        box = [(x0 * c + 3, y0 * c + 3), (x1 * c - 3, y0 * c + 3), (x1 * c - 3, y1 * c - 3), (x0 * c + 3, y1 * c - 3)]
        for a, b in zip(box, box[1:] + box[:1]):
            dashed(draw, a, b, colour, 3)
    for i, (code, _, x0, y0, x1, y1) in enumerate(plan.zones):
        tag(draw, x0 * c + 3, y0 * c + 3, code, ZONES[i % len(ZONES)])
    for kind, code, _, cells in plan.exits.values():
        colour = LINKS[kind][0]
        xs, ys = [p[0] for p in cells], [p[1] for p in cells]
        draw.rectangle((min(xs) * c, min(ys) * c, (max(xs) + 1) * c, (max(ys) + 1) * c), fill=colour)
        cx, cy = (min(xs) + max(xs) + 1) / 2 * c, (min(ys) + max(ys) + 1) / 2 * c
        r = 15
        cx, cy = min(max(cx, r + 1), w - r - 2), min(max(cy, r + 1), h - r - 2)
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=colour, outline="white", width=3)
        face = font(17, True)
        draw.text((cx - draw.textlength(code, font=face) / 2, cy - 12), code, font=face, fill="white")
    draw.rectangle((0, 0, w - 1, h - 1), outline=INK, width=3)
    return image


def arrow(draw, a, b, colour, size):
    angle = math.atan2(b[1] - a[1], b[0] - a[0])
    draw.polygon([b] + [(b[0] - size * math.cos(angle + s), b[1] - size * math.sin(angle + s)) for s in (0.5, -0.5)], fill=colour)


def sheet(plan, facts=(), cell=16):
    """왼쪽은 계획도, 오른쪽 칸은 이름·생각·구역표·출구표·범례·방위·축척."""
    picture = draw_plan(plan, cell)
    side, margin = 470, 28
    height = max(picture.height, 330 + 27 * len(plan.zones) + 27 * len(plan.exits) + 26 * len(facts) + 330) + margin * 2
    page = Image.new("RGB", (picture.width + side + margin * 3, height), PAPER)
    page.paste(picture, (margin, margin))
    draw = ImageDraw.Draw(page)
    x, y = picture.width + margin * 2, margin - 6
    draw.text((x, y), plan.name, font=font(30, True), fill=INK)
    y += 44
    draw.text((x, y), f"{plan.width} × {plan.height}칸", font=font(18), fill=(110, 100, 92))
    y += 30
    for line in wrap(draw, plan.idea, font(18), side - 10):
        draw.text((x, y), line, font=font(18), fill=INK)
        y += 26
    y = heading(draw, x, y + 10, "구역", side)
    for i, (code, name, *_) in enumerate(plan.zones):
        tag(draw, x, y, code, ZONES[i % len(ZONES)], 16)
        draw.text((x + 40, y - 2), name, font=font(17), fill=INK)
        y += 27
    y = heading(draw, x, y + 8, "드나드는 곳", side)
    for kind, code, label, _ in plan.exits.values():
        colour = LINKS[kind][0]
        draw.ellipse((x, y, x + 23, y + 23), fill=colour)
        face = font(14, True)
        draw.text((x + 11.5 - draw.textlength(code, font=face) / 2, y + 1), code, font=face, fill="white")
        draw.text((x + 40, y - 1), label, font=font(17), fill=INK)
        y += 27
    if facts:
        y = heading(draw, x, y + 8, "검사한 길", side)
        for fact in facts:
            draw.text((x, y), fact, font=font(16), fill=INK)
            y += 26
    y = heading(draw, x, y + 8, "범례", side)
    used = {kind for kind, *_ in plan.exits.values()}
    entries = [("hatch", "걷지 못하는 곳(벽·절벽·물·물건)"), ("edge", "높이가 다른 땅의 경계"), ("stairs", "계단"), ("reward", "보상 자리")]
    if plan.trees:
        entries.insert(1, ("tree", "나무 윗부분(뒤로 지나감)"))
    if plan.jumps:
        entries.append(("jump", "뛰어내리는 길(한쪽으로만)"))
    entries += [(kind, LINKS[kind][1]) for kind in LINKS if kind in used]
    for kind, label in entries:
        box = (x, y + 2, x + 30, y + 20)
        if kind == "hatch":
            draw.rectangle(box, fill=GROUND["wall"])
            for k in range(-18, 30, 7):
                draw.line([(max(x, x + k), y + 20 - max(0, -k)), (min(x + 30, x + k + 18), y + 20 - min(18, 30 - k))], fill=BLOCKED, width=2)
        elif kind == "tree":
            for k in range(0, 14, 2):
                draw.arc((x + 5, y, x + 26, y + 21), k * 360 / 14, (k + 1) * 360 / 14, fill=CANOPY, width=3)
        elif kind == "edge":
            draw.line((x, y + 11, x + 30, y + 11), fill=INK, width=4)
        elif kind == "stairs":
            draw.rectangle(box, fill=GROUND["stairs"], outline=INK)
            for k in range(4, 18, 5):
                draw.line((x, y + 2 + k, x + 30, y + 2 + k), fill=(150, 138, 120))
        elif kind == "reward":
            draw.polygon([(x + 15, y + 1), (x + 25, y + 11), (x + 15, y + 21), (x + 5, y + 11)], fill=(255, 208, 60), outline=INK)
        elif kind == "jump":
            draw.line((x, y + 11, x + 28, y + 11), fill=LINKS["drop"][0], width=5)
            arrow(draw, (x, y + 11), (x + 30, y + 11), LINKS["drop"][0], 13)
        else:
            draw.ellipse((x + 4, y, x + 26, y + 22), fill=LINKS[kind][0])
        draw.text((x + 42, y - 1), label, font=font(16), fill=INK)
        y += 27
    y += 12
    draw.polygon([(x + 16, y), (x + 26, y + 34), (x + 16, y + 26), (x + 6, y + 34)], fill=INK)
    draw.text((x + 9, y + 34), "북", font=font(15, True), fill=INK)
    draw.line((x + 70, y + 24, x + 70 + 10 * cell, y + 24), fill=INK, width=4)
    for k in (0, 5, 10):
        draw.line((x + 70 + k * cell, y + 16, x + 70 + k * cell, y + 24), fill=INK, width=3)
    draw.text((x + 70, y + 28), "10칸 (약 10m)", font=font(15), fill=INK)
    return page


def heading(draw, x, y, text, width):
    draw.text((x, y), text, font=font(19, True), fill=INK)
    draw.line((x, y + 28, x + width - 10, y + 28), fill=(170, 160, 146), width=2)
    return y + 37


def wrap(draw, text, face, width):
    lines, line = [], ""
    for word in text.split(" "):
        longer = f"{line} {word}".strip()
        if draw.textlength(longer, font=face) > width:
            lines.append(line)
            line = word
        else:
            line = longer
    return lines + [line]
