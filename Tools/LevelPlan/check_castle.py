"""뱀성 계획의 길을 검사한다: 경보 전·후에 닿는 곳, 두 갈래로 오를 수 있는지, 갇히는 곳이 없는지, 얼마나 걷는지.

사용: python Tools/LevelPlan/check_castle.py
"""
import snake_castle_plan as castle
from plan import flood

WALK = 5.0625   # 1초에 걷는 칸(TopDownMover.tilesPerSecond)


def reverse_reach(maps, links, goal, shut):
    """goal에 닿을 수 있는 칸 모두. 길을 거꾸로 훑는다."""
    back = {}
    doors = {}
    for a, ea, b, eb, both, name in links:
        if name in shut:
            continue
        for cell in maps[a].exits[ea][3]:
            doors.setdefault((a, *cell), []).append((b, *maps[b].exits[eb][3][0]))
        if both:
            for cell in maps[b].exits[eb][3]:
                doors.setdefault((b, *cell), []).append((a, *maps[a].exits[ea][3][0]))
    for m, plan in maps.items():
        for y in range(plan.height):
            for x in range(plan.width):
                if not plan.solid[y, x]:
                    for near in [(m, *n) for n in plan.neighbours(x, y)] + doors.get((m, x, y), []):
                        back.setdefault(near, []).append((m, x, y))
    seen, stack = {goal}, [goal]
    while stack:
        for node in back.get(stack.pop(), []):
            if node not in seen:
                seen.add(node)
                stack.append(node)
    return seen


def cell(maps, m, name):
    return (m, *maps[m].exits[name][3][0])


def zone_ban(maps, m, code):
    _, _, x0, y0, x1, y1 = next(z for z in maps[m].zones if z[0] == code)
    return lambda mm, x, y: mm == m and x0 <= x < x1 and y0 <= y < y1


def main():
    maps = castle.build()
    links = castle.LINKS
    bars = {"꼬리 문", "성벽 다리", "부엌 계단", "큰 계단", "쇠창살", "승강기 1", "승강기 2", "승강기 3"}
    start = cell(maps, "castle", "south")
    hall, roof = cell(maps, "castleHall", "entrance"), cell(maps, "castleRoof", "arrive")

    # 경보 전: 산길·마당·지하는 돌아다니되, 탑에는 문으로만 들어간다.
    before, _ = flood(maps, links, [start], bars)
    # 탑 문에 닿는 순간 이야기가 시작되므로 그 안은 닿지 않은 것으로 본다.
    outside, _ = flood(maps, links, [start], bars | {"탑 문"})
    print("경보 전 닿는 맵:", sorted({n[0] for n in outside}))
    assert hall in before and not any(n[0] in ("castleHall", "castleBarracks", "castleVault", "castleCoil", "castleNeck") for n in outside)
    for name, others in (("큰길", [("castle", "H"), ("castle", "I")]), ("벼랑 샛길", [("castle", "D"), ("castle", "I")])):
        bans = [zone_ban(maps, *o) for o in others]
        steps, _ = flood(maps, links, [start], bars, lambda m, x, y: any(b(m, x, y) for b in bans))
        print(f"  {name}로 탑 문까지 {steps[cell(maps, 'castleYard', 'keep')]}칸 = {steps[cell(maps, 'castleYard', 'keep')] / WALK:.0f}초")
    tail, _ = flood(maps, links, [start], bars, lambda m, x, y: zone_ban(maps, "castle", "F")(m, x, y) and x < 44)
    print("  꼬리를 타고 둘째 단을 건너뛰어 성문까지:", tail.get(cell(maps, "castle", "gate")))

    # 경보 뒤: 밖으로 나가는 문은 닫히고, 부엌 밑 계단은 안에서 연다. 승강기는 간수방 손잡이를 돌려야 움직인다.
    sealed = {"큰 성문", "하수구", "꼬리 문", "탑 문"}
    inside = (("castleHall"), 24, 30)
    waiting = sealed | {"성벽 다리", "큰 계단", "쇠창살", "승강기 1", "승강기 2", "승강기 3"}
    climb, _ = flood(maps, links, [inside], waiting | {"부엌 계단"})
    print("경보 뒤, 하인 계단으로 꼭대기까지:", climb[roof], "칸 =", round(climb[roof] / WALK), "초")
    lever, _ = flood(maps, links, [inside], waiting)
    guard = ("castleUnder", 46, 17)
    lift, _ = flood(maps, links, [guard], waiting - {"승강기 2"} | {"하인 계단"})
    print("경보 뒤, 부엌 → 지하 → 승강기로 꼭대기까지:", lever[guard] + lift[roof], "칸 =", round((lever[guard] + lift[roof]) / WALK), "초")
    # 갇히는 곳: 경보 뒤 어디로 떨어져도(성벽 다리 빗장, 구멍, 벼랑 턱) 꼭대기로 돌아갈 수 있어야 한다.
    loose = sealed | {"큰 계단"}
    everywhere, _ = flood(maps, links, [inside], loose)
    home = reverse_reach(maps, links, roof, loose)
    lost = [n for n in everywhere if n not in home]
    print("갇히는 칸:", len(lost), lost[:5])

    # 보상 자리는 모두 닿는다(지름길을 다 연 뒤).
    full, _ = flood(maps, links, [start], set())
    missing = [(m, r) for m, plan in maps.items() for r in plan.rewards if (m, *r) not in full]
    print("닿지 않는 보상 자리:", missing)
    dead = [(m, name) for m, plan in maps.items() for name in plan.exits if not any((m, *c) in full for c in plan.exits[name][3]) and name not in ("shelf",)]
    print("닿지 않는 출구:", dead)
    area = sum(int((~plan.solid).sum()) for plan in maps.values())
    reach = {m: sum(1 for n in full if n[0] == m) for m in maps}
    print("걷는 칸", area, "닿는 칸", sum(reach.values()), {m: f"{reach[m]}/{int((~p.solid).sum())}" for m, p in maps.items()})
    for m, plan in maps.items():
        cells = [n for n in ((m, x, y) for y in range(plan.height) for x in range(plan.width) if not plan.solid[y, x]) if n not in full]
        if cells:
            print("  외딴 칸", m, len(cells), cells[:6])


if __name__ == "__main__":
    main()
