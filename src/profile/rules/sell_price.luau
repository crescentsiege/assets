local function sell_price(character, item, instance)
    if item.price == 0 then
        return 0
    end
    return math.max(1, math.floor(item.price / 2))
end

return { sell_price = sell_price }
