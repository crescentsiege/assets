"""Resolve Crescent's explicit ENT-056 bindings, without the idle or clip-zero fallback."""


def clip_choices(bindings, kind, look, action, weapon="none"):
    weapons = (weapon, "none") if weapon != "none" else ("none",)
    for specific in (True, False):
        for hand in weapons:
            for row in bindings:
                if kind not in row["kind"] or row["action"] != action or row.get("weapon", "none") != hand:
                    continue
                looks = row.get("looks")
                if (looks is not None) != specific or (specific and look not in looks):
                    continue
                return row["clips"]
    return []
