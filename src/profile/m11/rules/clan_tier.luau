local function clan_tier(clan)
    if clan.points >= 1800 then
        return 5
    end
    if clan.points >= 900 then
        return 4
    end
    if clan.points >= 360 then
        return 3
    end
    if clan.points >= 120 then
        return 2
    end
    return 1
end

return { clan_tier = clan_tier }
