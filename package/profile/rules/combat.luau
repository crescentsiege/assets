-- Crescent class IDs in tables/classes. Force scales a basic weapon hit;
-- the associated creation stat also improves it as the character develops.
local styles = {
    { stat = "strength", force = 1.10 },
    { stat = "agility", force = 0.82 },
    { stat = "intellect", force = 1.06 },
    { stat = "spirit", force = 1.03 },
}

for base = 1, 4 do styles[base + 4] = styles[base] end

local function derive_stats(character)
    local level = character.level
    local stats = character.stats or {}
    local style = styles[character.class] or styles[1]
    local worn = character.equipment or {}
    local weapon = worn.right
    if not weapon or weapon.category ~= "weapon" then
        weapon = worn.left
        if weapon and weapon.category ~= "weapon" then weapon = nil end
    end

    local protection, power = 0, 0
    for slot, item in pairs(worn) do
        protection = protection + (item.defence or 0)
        local attack = item.attack or 0
        if slot == "left" and worn.right and worn.right.category == "weapon" and item.category == "weapon" then
            attack = attack * 0.25
        end
        power = power + attack
    end
    -- A grade is a weapon's temper. This keeps the first ferry bow an upgrade
    -- over fast creation knives, while both knives still contribute when worn.
    local grade = weapon and weapon.grade or 0
    local attack = 2 + level * 0.45 + (stats[style.stat] or 0) * 0.4
        + style.force * (power + 4 * grade)
    local interval = weapon and weapon.attack_interval or 0
    local reach = weapon and weapon.reach or 0
    return {
        hp_max = math.max(1, math.floor(65 + 9 * level + 2 * (stats.strength or 0) + 2 * protection)),
        mp_max = math.max(0, math.floor(20 + 5 * level + 2 * (stats.spirit or 0) + power + grade)),
        attack_interval = interval > 0 and math.max(0.1, interval) or 1.5,
        attack_reach = reach > 0 and reach or 1.5,
        values = {
            attack = math.max(1, math.floor(attack + 0.5)),
            defence = math.max(0, math.floor(level * 0.5 + protection)),
            accuracy = 100, evasion = 100,
            move_speed = 100, attack_speed = 100,
        },
    }
end

local function stat(entity, key)
    return (entity.stats and entity.stats[key]) or (entity.template and entity.template[key]) or 0
end

local aim_by_action = { strike = 0, ranged = -0.03, special = -0.04, skill = 0.02 }
local force_by_action = { strike = 1, ranged = 1.14, special = 1.18, skill = 1.08 }

local function hit_chance(attacker, target, action, rng)
    local gap = attacker.level - target.level
    local edge = stat(attacker, "attack") - stat(target, "defence")
    local aim = aim_by_action[action.kind] or aim_by_action.strike
    local chance = math.max(0.55, math.min(0.97, 0.84 + 0.002 * edge + 0.015 * gap + aim))
    local roll = rng:real()
    if roll >= chance then return "miss" end
    if roll < 0.05 then return "critical" end
    return "normal"
end

local function damage(attacker, target, action, rng)
    local hp = 0
    if action.grade ~= "miss" then
        local gap = attacker.level - target.level
        local base = stat(attacker, "attack") - 0.55 * stat(target, "defence") + 0.65 * gap
        local force = force_by_action[action.kind] or force_by_action.strike
        if action.grade == "critical" then force = force * 1.5 end
        hp = math.max(1, math.min(1000000000, math.floor(base * force)))
    end
    return { hp = hp, mp = 0, attacker_hp = 0, attacker_mp = 0, stun = 0 }
end

return { derive_stats = derive_stats, hit_chance = hit_chance, damage = damage }
