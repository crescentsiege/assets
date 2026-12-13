-- The commission trials at the Chalkbank scales are optional, once per calling.
local trials = { "141", "142", "143", "144" }

local function eligibility(character)
    local trial = trials[character.class]
    if not trial then return "none" end
    if character.level < 12 then return "too_low" end
    if character.quest_events[trial] ~= "done" then return "not_allowed" end
    return "offer"
end

local function class_change_offer(character)
    local kind = eligibility(character)
    if kind == "offer" then return { kind = kind, classes = {character.class + 4} } end
    return { kind = kind }
end

local function class_change_allowed(character, class)
    if class == character.class + 4 and eligibility(character) == "offer" then return "ok" end
    return "not_allowed"
end

return { class_change_offer = class_change_offer, class_change_allowed = class_change_allowed }
