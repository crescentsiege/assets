-- Execute the packaged rule with instance-local pair history and positive-point tallies.
local rules = dofile("package/profile/rules/war_rewards.luau")
local war = {id = 1, state = "open"}
local a = {id = 11, character_id = "9007199254740993", nation = 1, level = 30}
local b = {id = 12, character_id = "9007199254740995", nation = 2, level = 30}
local last, points = {}, {}
local function kill(now, killer, victim, expected)
    local forward = killer.character_id .. "/" .. victim.character_id
    local reverse = victim.character_id .. "/" .. killer.character_id
    local pair = {since_kill = last[forward] and now - last[forward],
                  since_death = last[reverse] and now - last[reverse]}
    local result = rules.kill_points({killer = killer, victim = victim, war = war,
        pair = pair, killer_tally = {points = points[killer.character_id] or 0}})
    local delta = 0
    for _, row in ipairs(result) do
        assert(row.player == killer.character_id)
        delta = delta + row.amount
    end
    assert(delta == expected, ("at %d expected %d, got %d"):format(now, expected, delta))
    last[forward] = now
    points[killer.character_id] = (points[killer.character_id] or 0) + delta
end
kill(0, a, b, 2)
for t = 1, 20 do
    if t % 2 == 1 then kill(t, b, a, 0) else kill(t, a, b, 0) end
end
kill(319, a, b, 0)
for t = 619, 1819, 300 do kill(t, a, b, 2) end
kill(2119, a, b, 0)
assert(points[a.character_id] == 12 and points[b.character_id] == 0)
print("Equal-level pair: first kill +2, twenty rapid trades +0, at 299 s +0, at 300 s +2 until the 12 NP instance cap.")
last, points = {}, {}
b.level = 20
kill(0, a, b, 0)
kill(5, b, a, 0)
kill(8, a, b, 0)
b.level = 21
kill(308, a, b, 2)
print("Overlevel farm: gap 10, first kill and rapid trades total 0; gap 9 after 300 s pays 2.")
b.nation = 1
kill(608, a, b, 0)
b.nation, war.state = 2, "closing"
kill(908, a, b, 0)
war.state, war.id = "open", 2
kill(1208, a, b, 0)
war.id = 1
for nation, person in ipairs({a, b}) do
    for outcome, amount in pairs({won = 12, lost = 6, draw = 8}) do
        local grant = rules.war_reward(war, person, outcome, "hold", {seconds = 180})
        assert(grant.points == amount and grant.money == 0)
        if outcome == "won" then
            local item = grant.items[1]
            assert(#grant.items == 1 and item.item == 1800 + nation and item.count == 1 and item.unless_held)
        else assert(#grant.items == 0) end
    end
    assert(#rules.war_reward(war, person, "won", {seconds = 179}).items == 0)
end
print("Both nations: 12/6/8 settlement after 180 s; winners request one national pennon with the atomic held-item guard.")
