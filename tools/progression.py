"""Time the six-band launch rehearsal using the shipped encounters, rewards and shop receipts."""
from spawn_geometry import centre
import argparse
from collections import defaultdict
import csv
import math
from pathlib import Path
import tomllib
from functools import cache

from check_launch import ROUTES, index, level, server, strike_drills, travel


@cache
def anchors(zone):
    result = defaultdict(list)
    for spawn in server(zone).get("spawn", []):
        x, _, z = centre(spawn)
        for i in range(spawn.get("count", 1)):
            result[spawn["template"]].append(((x, z), spawn["respawn"], i))
    return result


class Clock:
    def __init__(self, combat, curve=None):
        self.curve = curve
        self.combat = combat
        self.time = self.xp = 0
        self.tier = -1
        self.ready = {}
        self.points = []
        self.kills = defaultdict(int)
        self.journal = defaultdict(int)
        self.mob_xp = defaultdict(int)

    def walk(self, point):
        self.time += 1.25 * math.dist(self.pos, point) / 4
        self.pos = point

    def __call__(self, zone, action, subject, xp, cash):
        band = next(i for i, r in enumerate(ROUTES) if r[1] == zone)
        if action == "arrival":
            x, _, z = server(zone)["start"]["position"]
            self.pos = (x, z)
            self.time += 12 if band else 0
        elif action in ("fight", "offer", "handin"):
            points = anchors(zone)[subject]
            if not points and action == "offer":
                # The ferry charter is offered by the surveyor before leaving Bellwater.
                self.time += 15
                return
            def arrival(p):
                move = self.time + math.dist(self.pos, p[0]) * 1.25 / 4
                return max(move, self.ready.get((zone, subject, p), 0))
            p = min(points, key=arrival)
            self.walk(p[0])
            if action == "fight":
                current = self.tier == band
                trial = self.combat[zone, "current" if current else "behind"]
                signature = index("npc_combat")[trial[4]]
                mob = index("npc_combat")[subject]
                # Anchor the estimate to the shipped rules' paired combat trial.
                self.time = max(self.time, self.ready.get((zone, subject, p), 0))
                self.time += 3 + max(trial[11], trial[7] * mob["hp_max"] / signature["hp_max"])
                self.ready[zone, subject, p] = self.time + p[1]
                self.kills[zone] += 1
                self.mob_xp[zone] += xp - self.xp
            else:
                self.time += 10 if action == "offer" else 8
        elif action == "collect":
            r = index("quest_locations")[subject]
            if r.get("points"):
                p = r["points"][0]
                self.walk((p["x"], p["z"]))
            self.time += 5
        elif action == "rewards":
            self.journal[zone] += xp - self.xp
        elif action == "equip":
            self.tier = band
            self.time += 20
        self.xp = xp
        self.points.append((level(xp, self.curve), self.time, zone, self.tier, cash, xp, action))


def run(path, seeds, curve):
    path.mkdir(parents=True, exist_ok=True)
    routes = [r for n in (1, 2) for c in range(1, 5) for r in travel(n, c, curve=curve)]
    timings = strike_drills(routes)
    files = {}
    def record(name, columns, row):
        if name not in files:
            f = (path / (name + ".csv")).open("w", newline="")
            files[name] = f, csv.writer(f)
            files[name][1].writerow(columns.split(","))
        files[name][1].writerow(row)
    try:
        for n in (1, 2):
            for c in range(1, 5):
                combat = {(r[2], r[5]): r for r in timings if r[:2] == (n, c)}
                repairs = {zone: max(r[9] for (z, kit),r in combat.items() if z == zone and kit in ("proof","current")) for _,zone,_ in ROUTES}
                for seed in range(seeds):
                    clock = Clock(combat, curve)
                    ledger = travel(n, c, seed, repairs, clock, curve)
                    last = 0
                    for lvl in range(1, 31):
                        # Cap includes the final transaction. All earlier rows end at the ding.
                        stop = next((r for r in clock.points if r[0] > lvl),clock.points[-1])
                        _, t, zone, tier, cash, xp, action = stop
                        record("levels","nation,class,seed,level,minutes,zone,tier,copper,earned_xp", (n,c,seed,lvl,round((t-last)/60,3),zone,tier,cash,xp))
                        last = t
                    for r in ledger:
                        z=r[2]
                        record("bands","nation,class,seed,zone,kills,monster_xp,quest_xp,income,shopping,repairs,balance,gate_hunts,cap_hunts",
                               (n,c,seed,z,clock.kills[z],clock.mob_xp[z],clock.journal[z],r[6],r[7]-repairs[z],repairs[z],r[8],r[11],r[12]))
    finally:
        for f, _ in files.values():
            f.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output", type=Path)
    cli.add_argument("--seeds", type=int, default=8)
    cli.add_argument("--levels", type=Path, help="historical levels table to compare; cap must match the shipped cap")
    args = cli.parse_args()
    curve = None
    if args.levels:
        curve = tuple(r["experience"] for r in tomllib.loads(args.levels.read_text())["row"])
        from check_launch import thresholds
        if len(curve) != len(thresholds()) or curve[-1] != thresholds()[-1]:
            cli.error("comparison must use the same level cap and XP ceiling")
    run(args.output, args.seeds, curve)
