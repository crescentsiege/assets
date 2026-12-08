local function item_gained(character, instance, source)
    if source == "mall" and instance.id == 704 then
        return { showcase = true }
    end
    return nil
end

return { item_gained = item_gained }
