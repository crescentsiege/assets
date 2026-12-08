local function wear_amount(event, character, item, amount)
    if event == "attack" or (event == "defence" and amount > 0) then
        return 1
    end
    return 0
end

return { wear_amount = wear_amount }
