-- Exercise the shipped server rules, including a request sent without the offer window.
local rules = dofile("package/profile/rules/commissions.luau")
for base = 1, 4 do
    local player = {class = base, level = 11, quest_events = {}}
    local trial = tostring(140 + base)
    local promoted = base + 4
    assert(rules.class_change_offer(player).kind == "too_low")
    assert(rules.class_change_allowed(player, promoted) == "not_allowed")

    player.level = 12
    for _, status in ipairs({"active", "ready", "failed"}) do
        player.quest_events[trial] = status
        assert(rules.class_change_offer(player).kind == "not_allowed")
        assert(rules.class_change_allowed(player, promoted) == "not_allowed")
    end

    player.quest_events[trial] = "done"
    local offer = rules.class_change_offer(player)
    assert(offer.kind == "offer" and #offer.classes == 1 and offer.classes[1] == promoted)
    for target = 1, 8 do
        assert(rules.class_change_allowed(player, target) == (target == promoted and "ok" or "not_allowed"))
    end
    player.class = promoted
    assert(rules.class_change_offer(player).kind == "none")
    assert(rules.class_change_allowed(player, base) == "not_allowed")
end
print("Four wharf commissions passed their level, quest and class checks.")
