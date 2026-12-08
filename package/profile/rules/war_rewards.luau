-- The launch contest uses the per-instance history supplied by WAR-041.
local function kill_points(context)
    local killer, victim = context.killer, context.victim
    local war = context.war
    if not war or war.id ~= 1 or war.state ~= "open" or killer.nation == victim.nation
        or killer.level - victim.level >= 10 then return {} end
    if not context.pair or not context.killer_tally then return {} end
    for _, elapsed in pairs(context.pair) do
        if elapsed < 300 then return {} end
    end
    local grant = math.min(2, 12 - context.killer_tally.points)
    if grant <= 0 then return {} end
    return { { player = killer.character_id, amount = grant } }
end

local function war_reward(war, character, outcome, decided_by, tally)
    local grant = { points = 0, money = 0, items = {} }
    -- WAR-062 also specifies a four-argument call with the tally in fourth place.
    tally = tally or decided_by
    if war.id == 1 and tally.seconds >= 180 then
        grant.points = ({ won = 12, lost = 6, draw = 8 })[outcome] or 0
        local pennon = ({ 1801, 1802 })[character.nation]
        if outcome == "won" and pennon then
            grant.items = { { item = pennon, count = 1, unless_held = true } }
        end
    end
    return grant
end

return { kill_points = kill_points, war_reward = war_reward }
