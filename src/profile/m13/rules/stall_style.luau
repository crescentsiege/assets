local function stall_style(owner)
    if owner.nation == 2 then
        return 1
    end
    return 0
end

return { stall_style = stall_style }
