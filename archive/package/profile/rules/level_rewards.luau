local function level_rewards(character, new_level)
    return { stat_points = 2, skill_points = new_level % 2 == 0 and 1 or 0 }
end

return { level_rewards = level_rewards }
