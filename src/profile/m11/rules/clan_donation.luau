local function clan_donation(character, clan, amount)
    return { take = amount, add = amount }
end

return { clan_donation = clan_donation }
