-- Source rehearsal. The input contains only authored rows, loadouts and seeds.
local cases = dofile(arg[1])
local rules = dofile("package/profile/rules/combat.luau")
local wear = dofile("package/profile/rules/wear_amount.luau").wear_amount

local function stream(seed)
    return { real = function()
        seed = seed * 48271 % 2147483647
        return seed / 2147483647
    end }
end

local function check_actions(player, foe)
    local function sample(kind, grade, roll)
        local action = { kind = kind, grade = grade, number = 0 }
        local rng = { real = function() return roll end }
        return rules.hit_chance(player, foe, action, rng), rules.damage(player, foe, action, rng).hp
    end
    for _, kind in ipairs({"strike", "ranged", "special", "skill", "unknown"}) do
        local hit, normal = sample(kind, "normal", 0.5)
        local crit, boosted = sample(kind, "critical", 0)
        local miss, zero = sample(kind, "miss", 0.999)
        assert(hit == "normal" and crit == "critical" and miss == "miss")
        assert(normal > 0 and boosted >= normal and zero == 0)
    end
    for i = 0, 100 do
        local a, b = sample("strike", "success", i / 101)
        local x, y = sample("unknown", "success", i / 101)
        assert(a == x and b == y)
    end
end

local function fight(player, foe, kind, seed)
    local rng = stream(seed)
    local hp, swings, hits = foe.template.hp_max, 0, 0
    while hp > 0 do
        local action = { kind = kind, number = 0 }
        action.grade = rules.hit_chance(player, foe, action, rng)
        local dealt = rules.damage(player, foe, action, rng).hp
        hp = hp - dealt
        if dealt > 0 then hits = hits + 1 end
        swings = swings + 1
        assert(swings < 10000)
    end
    return swings, hits
end

-- Isolate the combat inputs that move together on a real route.
local a = { level = 10, stats = { attack = 30, defence = 10 } }
local b = { level = 10, template = { attack = 30, defence = 20 } }
local strike = { kind = "strike", grade = "normal" }
local function odds()
    local hits = 0
    for i = 0, 999 do
        local rng = { real = function() return i / 1000 end }
        if rules.hit_chance(a, b, strike, rng) ~= "miss" then hits = hits + 1 end
    end
    return hits
end
local normal, baseline = rules.damage(a, b, strike, nil).hp, odds()
b.level = 15
assert(rules.damage(a, b, strike, nil).hp < normal and odds() < baseline)
b.level, b.template.defence = 10, 30
assert(rules.damage(a, b, strike, nil).hp < normal and odds() < baseline)
local shield_only = { class = 4, level = 1, equipment = {
    left = { category = "shield", defence = 4, attack_interval = 2, reach = 4 }
} }
local shield = rules.derive_stats(shield_only)
assert(shield.attack_interval == 1.5 and shield.attack_reach == 1.5 and shield.values.defence == 4)

for _, case in ipairs(cases.rows) do
    local player = case.player
    local derived = rules.derive_stats(player)
    assert(derived.values.move_speed == 100 and derived.values.attack_speed == 100)
    local empty = rules.derive_stats({class = player.class, level = player.level, stats = player.stats})
    assert(derived.hp_max > empty.hp_max and derived.mp_max > empty.mp_max)
    assert(derived.values.attack > empty.values.attack and derived.values.defence > empty.values.defence)
    local weapon = player.equipment.right or player.equipment.left
    assert(derived.attack_interval == weapon.attack_interval and derived.attack_reach == weapon.reach)
    local decorated
    if case.pennon then
        player.equipment.pennant = case.pennon
        local marked = rules.derive_stats(player)
        for _, field in ipairs({"hp_max", "mp_max", "attack_reach", "attack_interval"}) do
            assert(marked[field] == derived[field], field)
        end
        for key, value in pairs(derived.values) do assert(marked.values[key] == value, key) end
        decorated = {class = player.class, level = player.level, kind = player.kind,
                     stats = marked.values, equipment = {}}
        for slot, item in pairs(player.equipment) do decorated.equipment[slot] = item end
        player.equipment.pennant = nil
    end
    player.stats = derived.values
    local foe = case.foe
    check_actions(player, foe)
    local incoming = rules.damage(foe, player, {kind = "strike", grade = "normal"}, nil).hp
    local seconds, landed, max_quote = 0, 0, 0
    for _, seed in ipairs(cases.seeds) do
        local swings, hits = fight(player, foe, case.kind, seed)
        if decorated then
            local count, landed_with_pennon = fight(decorated, foe, case.kind, seed)
            assert(count == swings and landed_with_pennon == hits)
        end
        seconds = seconds + (swings - 1) * derived.attack_interval
        landed = landed + hits
        local quote = 0
        for _, item in pairs(player.equipment) do
            local loss = 0
            if item.wear == "attack" then
                -- Crescent's ISV-040 rule charges one per damaging basic contact.
                loss = hits * wear("attack", player, item, 1)
            elseif item.wear == "defence" then
                loss = wear("defence", player, item, incoming)
            end
            if item.durability_max > 0 then
                quote = quote + math.ceil(item.price * math.min(loss, item.durability_max)
                    / (item.durability_max * cases.divisor))
            end
        end
        max_quote = math.max(quote, max_quote)
    end
    print(table.concat({seconds / #cases.seeds, landed / #cases.seeds, max_quote, derived.values.attack,
        derived.values.defence, derived.attack_interval, derived.attack_reach, derived.hp_max,
        derived.mp_max, incoming}, ","))
end
