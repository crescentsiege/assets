# Content gaps

## World reset · 1C §4A

Assets #3, comment 8329 supersedes the zone passes and level extensions below. Twinlight Vale is the only active zone. The previous campaign and its exit fixtures are in [the archive](../archive/README.md).

- [x] **ART-042** · Post the Twinlight Vale plan, NPCs, ten quests and reuse list for review. Comment 8336 includes the map. The maintainer approved it as drawn in comment 8439.
- [x] **ART-043** · Show Night Brass and Red Vellum on the same HUD, inventory and conversation. Comment 8339 includes both sets at 1024 × 768.
- [x] **ART-044** · Open at 1600 × 900 by default and preserve the player’s override. Q-1904 supersedes the size in comment 8365.
- [x] **ART-043** · Apply Night Brass, selected in comment 8433, to the original 174 layouts. `python3 tools/check_viewports.py` now checks 175 layouts and 161 registered windows at 1600 × 900, 1920 × 1080 and 1024 × 768. The native viewer rendered 161 layouts at each size. Check the connected HUD, inventory, login and character selection in `out/quality/night-brass-pairs.jpg`. The static check covers scale 1. It cannot evaluate arbitrary live text or window movement during play.
- [x] **ART-040** · Move the twelve server records, eleven maps, previous starts, scenes, progression tables, shops, quests and tests to the archive alongside the new zone. Run the old campaign checks in an isolated tree with the shared art.
- [x] **ART-041** · Start both nations in Bellrest. The first playtest includes both loops, eight residents, six kinds of field encounters and four linked quests through *Market day*. Selling is taught in dialogue. The hand-in checks that the player reaches Pella.
- [x] Finish *A good fit* through *First light*. Orin awards a coat and leggings fitted to the traveller’s class and nation. Selling, using a skill, equipping and party practice are guided by dialogue. The server checks kills and item hand-ins. The final hand-in triggers the two pulls of the bell.
- [x] Give the ridge a broken skyline and shaded rock layers. Compare all eight sites in `out/quality/twinlight-ridges-pairs.jpg`. The walk grid is unchanged.
- [x] Archive 2,097 additional inputs in dedicated prop and terrain folders. Keep eight shared texture sheets referenced by live meshes. Regenerating Twinlight without them reproduces the same scene, walk grid and map. Replace the old help tree with six pages about the Vale.
- [x] Retain only the looks referenced by races, actors and transformations. Archive the other 39 NPC folders, including their provenance. Keep the earlier campaign text in the archive. Use the same six guide pages in both windows.
- [x] Check the model catalogue against placed scenery and the runtime loot chest and stall. Keep the Bellrest theme and the final bell scene in the live package.
- [x] Mark the four roads into Bellrest with paired lanterns, stone walls and flowering pears. Give Glasswater a reed fringe and a broken far bank. The three eight-view comparisons are `out/quality/twinlight-approaches-pairs.jpg`, `out/quality/twinlight-headlands-pairs.jpg` and `out/quality/twinlight-glasswater-pairs.jpg`. Each uses the same cameras on both sides.
- [x] Recheck the walk through both loops, every resident, each encounter band and Split Crown against the occupied cells after placing the scenery. Run `python3 tools/twinlight_walk.py` to list the route and stops. The compact Vale has 2,009 placements, 251 model IDs, 248 distinct meshes and 145,608 connected walk cells.
- [x] Use the hollow stone loop on the climb to Split Crown. Keep the shore, trees, market and weather loops in the Vale. Archive 18 other loops and check every region for gaps and overlaps.
- [x] Mark all eight residents on the atlas with hover labels for both nations. Give the bell, Crown Elm and Split Crown separate symbols. Point players to Other business when the quest list takes priority at Pella or Nara.
- [x] Keep the contest timer off the field HUD after closing the map. The Travel desk, town prompt and map labels use the Vale names.
- [x] **ART-041** · Bring the village, encounter bands and ridge inside a 400 m square with wooded slopes, farms and the far bank outside the walk. Use all twelve terrain materials and paint transitions between them. See `out/quality/twinlight-compact-vale-pairs.jpg` for the change in scale. The next pass kept the tiled surface for seven patches and cleared the views of Tavi and the hill farms. See `out/quality/twinlight-terrain-detail-pairs.jpg` for those comparisons.
- [x] Keep four character detail levels. At a 65° vertical field of view and unit scale the switches are at 20, 38 and 68 m, with a 115 m cutoff. Give the bell tower two intermediate stages and keep flowering stems together when their clusters thin out.
- [x] Show friendly resident names for both nations. Retire completed contracts from the NPC list. Show the scale beside the waxwing objective. Check the empty reward slots in `out/quality/twinlight-contracts-pairs.jpg` and the three path tabs in `out/quality/twinlight-skill-tabs-pairs.jpg`.
- [x] Draw only the active rows of the progress notice. See `out/quality/twinlight-progress-pairs.jpg` for the first and last moth.
- [x] **Assets #3, comment 8571** · Dock Local chat and Activity together at the lower left. Hold the log font at 10 px as the panels scale. Use Enter to type and 9 or 0 to cycle views. The two filled screens are `out/quality/twinlight-logs-1024-filled.png` and `out/quality/twinlight-logs-1600-filled.png`. See `out/quality/twinlight-logs-pairs.jpg` for typing and idle states.
- [x] Open the Character window from Travel and close its active page with the frame. Check the Close button and U independently.
- [x] **Assets #3, comment 8599** · Center the eight hotkeys above the XP bar and its percentage. At the lower right, Character (U), Inventory (I), Skills (K), Journal (J), Map (M), Party (P) and Options (O) show their shortcuts on hover. Use V for the travel desk, L for commands and F10 for the session menu. Check the bottom row in `out/quality/twinlight-bottom-bar-pairs.jpg` and the XP track in `out/quality/twinlight-xp-track-pairs.jpg`.
- [x] **Assets #3, comment 8599** · Show the Vale minimap at entry. N toggles it and M opens the full atlas. Track a contract from the journal checkbox. The progress list sits below the minimap, clear of the available-quest strip.
- [x] **Assets #3, comment 8599** · Put the role before each resident’s name and the actual level after a field creature’s name. Select a nearby resident with B or a hostile target with Z to see its ground circle, name and HP.
- [x] **Assets #3, comment 8599** · Use thin brass edges for vitals, the target, hotkeys and minimap. Use translucent controls along the log strips. Keep the engraved corners on Inventory, dialogue and contracts.
- [x] **Assets #3, comment 8599** · Lay fitted stone across Bellrest, add roadside grasses and bloom clumps, blend the shoulders with the fields and fade the outer slopes into haze. Preserve the walk grid and atlas.
- [x] **Assets #3, comment 8599** · Look for gold offer signs, blue progress signs and teal hand-in checks. Match item colours in inventory and loot tooltips and in the pickup message. Keep the usual money colour. A level gives a three-note chime, rising lights and two spreading rings. The reward window sits below the vitals. Show the Z and R lesson on accepting the moth contract so it stays clear of the previous reward and level-up effect.
- [x] **Assets #3, comment 8599** · Try an 8.5 m orbit and 0.53 radian starting pitch for a wider view of the ground. The zoom and pitch limits stay the same.
- [x] **ART-040** · Archive the retired environments, water sheets and standards. Check the active environment directory against the Vale's zone, sky, weather and water references.
- [x] **ART-040** · Keep Orin's eight fitted sets and the clan cloak models. Archive the 224 item icons for later bands along with their item rows, looks and three upgrade services. The shared level thresholds and rewards are unchanged.
- [x] **ART-040** · Archive 160 unused outfits and their previews. Match all 208 active garment parts to the 104 retained outfits across eight bodies. Preserve both sets of viewing distances for the archived outfits.
- [x] **ART-040** · Archive the twelve earlier map images and two story illustrations. Check the HUD, contract map and atlas against the same Vale image.
- [x] **ART-041** · Give all fifteen contract map locations their own directions. At Tavi, explain how to move and turn with the default bindings.
- [x] **Assets #3, comment 8822** · Give every ancestry three faces and three hair choices. Keep the original starter parts at zero and check each option against all fitted outfits at all four detail levels.
- [x] **ART-041** · Match the atlas key to the bell, lake, elm, ridge, turn lamps, Sen’s green cottage, Orin’s forge and Nara’s awning. Check the resident dots, both pennant routes and the Find and Charts menus in `out/quality/twinlight-scout-atlas-pairs.jpg` and its companion sheets.
- [x] **ART-004** · Keep the indigo market canopy visible from both sides at Pella’s stall and on the east road. Check the lined roof and gold and cream fringe in `out/quality/twinlight-indigo-awning-pairs.jpg` and its companion sheets.
- [x] **ART-041** · Keep the tower’s doors and route panels at all four detail levels. Check the red star from the east road and Orin, and the view back past the tea stall, in `out/quality/twinlight-east-pear-pairs.jpg` and its companion views.
- [x] **ART-041** · Mark the healer’s cottage with a rolled field dressing above the door. Check the walk past the well to Ves and the view from the west road in `out/quality/twinlight-ves-door-pairs.jpg` and the companion views. The atlas key and the map use the same roll below Ves’s dot. Compare both menus in `out/quality/twinlight-ves-atlas-menus.jpg`.
- [x] **ART-041** · Hang a gold key above Enna’s door and on both sides of the inn. Move the tea stall clear of the camera and set the flowering pear back from the lane. Compare `out/quality/twinlight-inn-storage-pairs.jpg` and `out/quality/twinlight-inn-approach-pairs.jpg`. Check the tower from the east road in `out/quality/twinlight-inn-approach-road.jpg`. Use the same key for storage on the atlas. Check the dot hint and Enna’s name in `out/quality/twinlight-inn-atlas-pairs.jpg`.
- [x] **ART-041** · Match the guide’s four town services to their landmarks and menu choices. Compare both guide pages in `out/quality/twinlight-service-guide-pairs.jpg` and `out/quality/twinlight-service-guide-healer.jpg`.
- [x] **Assets #3, comment 8841** · At the moth hand-in, give the same north turn at Pella’s market stall as in the guide and on Sen’s map. Check the full text at every hand-in in `tools/check_viewports.py`. Compare `out/quality/twinlight-stall-turn-pairs.jpg`.
- [x] **ART-041** · Reserve the indigo awning for Pella. Give the east stall saffron stripes and a scalloped hem. Check both roads in `out/quality/twinlight-saffron-stall-pairs.jpg` and the market view in `out/quality/twinlight-saffron-stall-west.jpg`.
- [x] **ART-041** · Keep the pear trunk out of the camera’s path when facing west by the saffron stall. Compare the same eight approaches and eight turns toward the red pennants, forge and tower, starting with `out/quality/twinlight-east-corner-pairs.jpg`.
- [x] **ART-041** · Name the indigo stall in *Market day* and the anvil on the way to Orin. Walk the turn north to Sen from Tavi and the east road from Pella to the forge. Compare the offer in `out/quality/twinlight-indigo-turn-pairs.jpg` and the open summary in `out/quality/twinlight-indigo-turn-strip.jpg`.
- [x] **ART-041** · Hang the five white reeds and red thread from the silk icon above Sen’s door. Check the view from Pella’s indigo stall, the road and the green cottage in `out/quality/twinlight-silk-sign-pairs.jpg` and its companion views.
- [x] **ART-041** · Keep the striped stall roof out of the view when turning toward Orin or the ridge cottage. Compare the same 16 views, beginning with `out/quality/twinlight-forge-corner-pairs.jpg`.
- [x] **ART-041** · Turn the indigo counter toward Pella to keep the reed-silk sign in sight. Check both directions between the stall and the green cottage in `out/quality/twinlight-market-sightline-pairs.jpg` and the adjoining road and counter views.
- [x] **ART-041** · Leave room to approach the moths beside the forge from the west. Check the approaches to all eight opening camps and walk from Orin to the east meadow and back. See `out/quality/twinlight-forge-meadow-pairs.jpg` and the walk record.
- [x] **ART-041** · Send the player across the inner loop in Nara’s *Shell lesson* offer. Distinguish that crossing from the turn south for *Orchard patrol*. Check the offer at both sizes in `out/quality/twinlight-shell-fork-pairs.jpg` and the way back in `out/quality/twinlight-shell-fork-strip.jpg`.
- [x] **ART-041** · Mark the Bellcap crossing with a gold shell and the orchard turn with white blossom. Check the approach from Nara and both ways home in `out/quality/twinlight-meadow-posts-pairs.jpg` and the adjoining views.
- [x] **ART-041** · Put the shell and blossom signs beside the same branches on the atlas and contract map. Check both hunts from Nara and from the fork in `out/quality/twinlight-crossing-atlas-pairs.jpg` and the accompanying map views.
- [x] **ART-041** · Give the turn at the indigo stall in *First steps*. Match the two signs at the meadow crossing to their routes in *Two road loops*. Check both guide pages in `out/quality/twinlight-road-guide-pairs.jpg` and `out/quality/twinlight-road-guide-loops.jpg`.
- [x] **Assets #3, comment 8841** · Keep the turn at Pella in private chat when the reward covers Tavi’s directions. Name the indigo canopy at the hand-in. Compare `out/quality/twinlight-market-reminder-pairs.jpg` and the reminder after closing the reward.
- [x] **ART-041** · Clear the view from Tavi when turning back towards the red pennants. Check the cottage, ladder and lane to Nara in `out/quality/twinlight-slate-turn-pairs.jpg` and the adjacent views.
- [x] **ART-041** · Keep the last red pennant and its hanging lamp out of the view of the player looking towards Pella from Tavi. Check both approaches and the view from the tower in `out/quality/twinlight-guard-lamp-pairs.jpg` and the return views.
- [x] **ART-041** · Show the gold star on the tall blue lantern when returning from the reed skippers. Check all four directions and the view at dusk in `out/quality/twinlight-lantern-back-pairs.jpg` and its companion sheets.
- [x] **ART-041** · Mark the route west from the north crossing and uphill to the rams with curled horns. Set twin peaks on the path straight ahead to Split Crown. Compare the return and both approaches in `out/quality/twinlight-ridge-signs-pairs.jpg` and the dusk views.
- [x] **ART-041** · Face the blue star on the north lamp towards the bends on Nara’s path. Check the turn and the road home to Bellrest in `out/quality/twinlight-north-star-pairs.jpg` and the adjoining views.
- [x] **ART-041** · Carry the ram signs onto the Vale map. Leave the player arrow clear at the north crossing and the uphill fork, with the Split Crown badge ahead. Check Details and Location on both hunts in `out/quality/twinlight-ram-chart-pairs.jpg` and companion sheets.
- [x] **ART-041** · Tell the two ridge hunts apart at the outer loop. Follow the horns west and uphill for the ram. Continue north past both loops to Split Crown for Hushback. Compare the offers, Details and open summaries in `out/quality/twinlight-ridge-offers-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the plain flag clear of the north lantern’s star on the road out of Bellrest. Compare both directions and the path to Nara in `out/quality/twinlight-blue-verge-pairs.jpg` and companion sheets.
- [x] **ART-041** · Show the two choices at the outer loop in *Two road loops*. Check the page and return to the Field guide contents at both sizes. See `out/quality/twinlight-ridge-guide-pairs.jpg` and companion sheets.
- [x] **ART-041** · Match the two meadow hunts to the signs east of Nara. Cross at the shell for Bellcap crawlers or turn south at the blossom for the orchard. Check offers, objective maps and summaries in `out/quality/twinlight-meadow-turns-pairs.jpg` and companion sheets.
- [x] **ART-041** · Give both turns in *Reed silk*, including the road south to Pella. Show the turn at the gold star above the map and in the journal after one skipper. Compare the offer, open summary and journal in `out/quality/twinlight-silk-star-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the next landmark in local chat when the reward covers the dialogue. From Pella head east past the bell to Orin’s forge. From Orin go north past the flag to Nara. Check both reminders in `out/quality/twinlight-forge-hints-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry Nara’s awning from the atlas onto both sides of the flag north of Orin. Keep the original post and collision. Compare the road, lane and way back in `out/quality/twinlight-awning-flag-pairs.jpg` and companion sheets.
- [x] **ART-041** · Repeat the canopy at the turn east to Nara on the way down from the ridge. Check that the lamp and the straight road to the bell tower stay clear in `out/quality/twinlight-lamp-awning-pairs.jpg` and companion views.
- [x] **ART-041** · Explain both hunt maps in *Out in the fields*. Details shows the camp and Location shows the hand-in. Check all six pages and the return to the contents at both sizes in `out/quality/twinlight-field-maps-pairs.jpg` and companion sheets.
- [x] **ART-041** · Separate the two return trips in *Travelling together*. Take the pin east at the lamp to Nara before taking on Hushback for Lio. Check the party shortcut, both menu labels and the solo option. See `out/quality/twinlight-bell-trips-pairs.jpg` and companion sheets at both sizes.
- [x] **ART-041** · Show Pella’s indigo stall below Sen’s cottage in the atlas and its key. Check the turn from Tavi and the return from Sen, the two dots, Find and Charts in `out/quality/twinlight-indigo-key-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry the orchard track south when the inner loop bends west. Walk both ways through the gap between the pears and stop the track short of the boars. Check the junction and the return in `out/quality/twinlight-orchard-path-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the four junctions on the inner loop clear where the lamp beds meet the road. Shift ten clumps onto the verges. Compare each direction around the loop in `out/quality/twinlight-gate-beds-pairs.jpg` and companion sheets.
- [x] **ART-041** · Repeat the white blossom where the orchard track leaves the inner loop south of the east road. Keep the atlas mark at the first turn. Compare both approaches in `out/quality/twinlight-flower-post-pairs.jpg` and companion sheets.
- [x] **ART-041** · Use the same warm ground colour as the meadow trail on the turn into the orchard. Keep the canopy shadows across the path. Compare the fork, pear gap and return in `out/quality/twinlight-pear-wash-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the branches clear of the default camera through the orchard turns. Check the gap from both sides and the walk past the two younger trees in `out/quality/twinlight-pear-orbit-pairs.jpg` and companion sheets.
- [x] **ART-005** · Keep the roads, grass and canopy shade continuous into the distance. Use the painted quarters of each rotated tile, including edge coverage, under the same light map as the near ground. Break up the regular bands of colour across the slopes. Check both loops and the ridge road in `out/quality/twinlight-vale-grass-pairs.jpg` and companion sheets.
- [x] **ART-041** · Leave room behind the player when turning southwest at the pear gap. Compare the flowering crown from either side of the bend and across the turn in `out/quality/twinlight-pear-arc-pairs.jpg` and companion sheets.
- [x] **ART-004** · Fit the camera collision shape over the forge roof on Orin’s route to the moths. Check the eastward walk from the wall, the return and both sides of the forge in `out/quality/twinlight-forge-rim-pairs.jpg` and companion sheets.
- [x] **ART-004** · Keep the green gable clear of the camera on the first step from Sen towards Pella. Compare the turn, the return from the market and the approaches to Sen in `out/quality/twinlight-sen-roof-pairs.jpg` and companion sheets.
- [x] **ART-041** · Move the double lantern to the west of Pella's stall. Keep the player visible turning east to Orin and the blue route visible from both sides of the market. See `out/quality/twinlight-market-flag-pairs.jpg` and companion sheets.
- [x] **ART-041** · Set the inn pear beyond the flowers and move the smaller pear by Ves south into the bed. Check the turn under both flowering pears and the views from the well in `out/quality/twinlight-south-pears-pairs.jpg` and companion sheets.
- [x] **ART-041** · Catch the camera on the indigo canopy when leaving Pella for the forge, keeping the walk grid unchanged. Check the turn at normal and low pitch in `out/quality/twinlight-indigo-roof-pairs.jpg` and companion sheets.
- [x] **ART-041** · Tuck the flowering pear beside the blue kiosk, clear of the walk from Tavi to Sen and back. Check both directions at normal and low pitch in `out/quality/twinlight-kiosk-pear-pairs.jpg` and companion sheets.
- [x] **ART-041** · Turn the two mature pears away from the high camera on the orchard return. Check the view through the branches in both directions in `out/quality/twinlight-crown-turn-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry the indigo colour down to Pella’s counter with bound rolls of silk and hanging samples. Check the walk down from Sen and the turn off the west road in `out/quality/twinlight-dyer-bolts-pairs.jpg` and companion sheets.
- [x] **ART-041** · Match Tavi’s shield to the gold star on the red pennants for *First steps*. Check the walk from the tower, the hand-in and the return from the market in `out/quality/twinlight-star-shield-pairs.jpg` and companion sheets.
- [x] **ART-041** · Give Lio the bell keeper’s cap, mantle and handbell so he can be recognised at the start and on the return from Split Crown. Check Lio and Nara in `out/quality/twinlight-keeper-chime-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry the red and gold above Tavi’s shield on the helmet. Check the walk from the tower, the salute and the return from the market in `out/quality/twinlight-captain-crest-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry the five white reeds and red binding from the green cottage onto Sen’s cape. Check the turn from the market and return with the silk in `out/quality/twinlight-sen-stitch-pairs.jpg` and companion sheets.
- [x] **ART-041** · Seat the small field map in Nara’s palm at all four detail levels. Check the hand-in at the scout’s awning and the return from the orchard in `out/quality/twinlight-nara-map-pairs.jpg` and companion sheets.
- [x] **ART-002** · Fit a leather grip between Tavi’s palm and the red shield at every detail level. Check both sides at the gate and the walk from the tower in `out/quality/twinlight-shield-grip-pairs.jpg` and companion sheets.
- [x] **ART-004** · Repeat the belfry in bronze above the doors where the tower top leaves the view. Check Lio, the first turn and the return from the ridge in `out/quality/twinlight-bell-portal-pairs.jpg` and companion sheets.
- [x] **ART-041** · Carry the blue awning’s three gold points onto Nara’s coat. Check the approach from Orin, the orchard and the ridge in `out/quality/twinlight-scout-fringe-pairs.jpg` and companion sheets.
- [x] **ART-041** · Clear the cottage window from the approach to Nara. Recheck the turn from Tavi to the tower and the lane back to the scout in `out/quality/twinlight-awning-lane-pairs.jpg` and companion sheets.
- [x] **ART-041** · Frame Tavi between the last two red pennants. Check the lamp and cloth from the east, the west turn to Pella and the approach from Lio in `out/quality/twinlight-last-lamp-pairs.jpg` and companion sheets.
- [x] **ART-041** · Mark Nara’s desk with a field chart of both loops, the ridge and Glasswater. Check the blue awning and the pottery stall south of the square in `out/quality/twinlight-scout-desk-pairs.jpg` and companion sheets.
- [x] **ART-041** · Repeat the indigo stall’s gold and cream zigzag on Pella’s apron and kerchief. Check the view from Sen, the west road and the market in `out/quality/twinlight-indigo-apron-pairs.jpg` and companion sheets.
- [x] **ART-041** · Repeat the pitched roof and three drops of the scout flag on the back of Nara’s awning. Check the return from the shell crossing and orchard in `out/quality/twinlight-awning-back-pairs.jpg` and companion sheets.
- [x] **ART-041** · Match Orin’s apron to the anvil over the forge, with red and gold sleeves visible from the east road. Compare the road, doorway and portrait in `out/quality/twinlight-forge-hide-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the low camera clear of the two silk displays on the turn at Pella. Check the short and long views against `out/quality/twinlight-silk-clear-pairs.jpg` and companion sheets.
- [x] **ART-041** · Set Orin’s hammer across the knuckles and curl the fingers around the haft. Check the grip at the forge in `out/quality/twinlight-smith-grip-pairs.jpg` and the swing across all 14 clips.
- [x] **ART-041** · Keep the ridge cottage window clear of the view south to Orin and the anvil. Check the turn, the garden and the walk to Nara in `out/quality/twinlight-ridge-window-pairs.jpg`.
- [x] **ART-041** · Fit Pella’s hand around the spindle of a bound indigo roll. Check the sleeve through all 14 clips and the shop views in `out/quality/twinlight-bolt-grip-pairs.jpg`.
- [x] **ART-041** · Close the shared glove on Lio’s bell handle and Nara’s field map. Check both sets of 14 clips and compare the tower and awning in `out/quality/twinlight-chart-grip-pairs.jpg`.
- [x] **ART-041** · Match Ves to the turquoise cottage with wrapped linen cuffs and a pale collar. Check the view from the well and west road in `out/quality/twinlight-linen-cuffs-pairs.jpg` and companion sheets.
- [x] **ART-041** · Match Enna’s cap and tabard to the plum banners and the gold storage key over the inn doors. Check the view from the lane and counter in `out/quality/twinlight-enna-key-pairs.jpg` and companion sheets.
- [x] **ART-041** · Remind travellers to open the bundle for the bell pin and dawn clapper. Match Take all to the loot window. Compare both offers and open summaries in `out/quality/twinlight-ridge-pickup-pairs.jpg` and companion sheets.
- [x] **ART-041** · Show Take all on the first bundle hunt. Check the turn at the gold star, both Details maps and the tuft count for Sen at both field sizes in `out/quality/twinlight-silk-choice-pairs.jpg` and companion sheets.
- [x] **ART-041** · Frame the linen sign with low herb beds under the two windows. Check the path to Ves and the views from the well in `out/quality/twinlight-ves-garden-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Keep the reminder to go west to Pella and north to Sen between the lamps at Tavi’s post. Check both turns beside the reward and after it closes in `out/quality/twinlight-sen-steps-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Carry the red star and blue moth from the pennants into the paving at the turn by Lio and on the west road. Check both directions in `out/quality/twinlight-bell-inlay-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Show the next contract beside the reward on the walk across Bellrest. Check the turn east from Pella and the turn north from Orin at both sizes in `out/quality/twinlight-forge-turns-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Start the return routes at the moth and skipper pins on the west road. Check Details and Location at both sizes in `out/quality/twinlight-west-pins-pairs.jpg` and companion sheets.
- [x] **ART-004** · Match the anvil on Orin’s apron and canopy with a working anvil on a banded oak block. Check the east road, counter and walk north in `out/quality/twinlight-smith-yard-pairs.jpg` and companion sheets.
- [x] **ART-041** · Clear the turn north past Orin and the view back across the anvil yard. Repeat all 16 cameras from the yard inspection in `out/quality/twinlight-smith-turn-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Check the turn to Nara against the fired brick and copper glow at Orin’s forge. Compare both hand-in sizes in `out/quality/twinlight-forge-brick-pairs.jpg` and the approach in the companion sheets.
- [x] **ART-004** · Match Sen’s sign and the tuft in the pack with five white reeds drying at each window. Check the green cottage from Pella and at the doorstep in `out/quality/twinlight-reed-racks-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Point to Nara on the left when walking north from Orin. Place her southwest of the blue awning in Location. Compare both sizes in `out/quality/twinlight-scout-place-pairs.jpg` and its map sheet.
- [x] **BLC-033, Q-2020** · Outline the tip title and directions. Check both sizes over Tavi’s lamps and Orin’s canopy in `out/quality/twinlight-tip-outline-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Turn north at Pella by following the four green stones to Sen. Match the five white reed heads on the cottage sign. Compare the bend, the west road and the way back in `out/quality/twinlight-reed-turn-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Give each leg its own line at Tavi’s hand-in. Name the stones from Pella on the way to Sen and on the return map from the skippers. Check both sizes in `out/quality/twinlight-green-stones-pairs.jpg` and companion sheets.
- [x] **ART-041** · Leave space behind the camera when turning to Pella from the reed stones. Check the double lantern, both directions on the west road and the turn east to Orin in `out/quality/twinlight-market-lamp-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Show how to turn the starting camera on accepting *First steps*. Check the left edge of the screen, the red pennants and a click on the road at both sizes in `out/quality/twinlight-turn-view-pairs.jpg` and companion sheets.
- [x] **ART-041** · Keep the bread stall roof clear of the camera at the reed stones. Check the short and long views towards Pella and the way back from Sen in `out/quality/twinlight-grain-stall-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Keep the camera turn available after the tip fades. Check Lio’s offer, Tavi’s map and the *First steps* strip at both sizes in `out/quality/twinlight-lio-edge-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Carry the red stars beyond the square to Captain Tavi. Check the dirt crossing, hand-in and return to Lio in `out/quality/twinlight-star-path-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Follow the blue moths past the market, then turn north at the last double lantern. Compare both directions, the fork to Sen and the meadow in `out/quality/twinlight-moth-lane-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Keep the last blue flag in the hunt summary. Show where to pass Pella and turn north for moths on the Details map. Compare both field sizes in `out/quality/twinlight-moth-bend-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Distinguish the reed stones at Pella from the moth stones farther west. Name the reeds at Tavi’s hand-in and on Sen’s Location map. Check both field sizes in `out/quality/twinlight-reed-guide-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Bend the blue line north past the last flag on the atlas and the moth hunt map. Keep the arrow clear of the destination and the market key. Compare both screen sizes in `out/quality/twinlight-moth-chart-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Put the north turn and both map buttons on the first line of the open contract. Keep the count and the route from the tower visible below. Compare the journal and both maps in `out/quality/twinlight-moth-brief-pairs.jpg` and companion sheets.
- [x] **Assets #3, comment 8841** · Follow the gold stars south at the tall lantern to reach the skippers. Compare the turn, the return and the separation from the moth path in `out/quality/twinlight-silk-stones-pairs.jpg` and companion sheets.
- [x] **ART-041** · Match the contract map portrait to each of the fifteen destinations. Render portraits from the same meshes and textures used in the field.
- [x] **ART-041** · Put the hand-in portrait above Location on the contract. The recipient can differ from the person offering the task. Check all seventeen step variants.
- [x] **Assets #3, comment 8822** · Tell the player to turn away from the bell. Follow red pennants with one light to Tavi and blue pennants with two lights west to the moths. Keep available markers in range through level ten. The tracker has no travel line in NQP-049, as reported in comment 8831.
- [x] **T-ART-05** · Verify the single zone and all eight starts, the connected walk, closed edges and both nations’ quest and service dependencies. Two ordinary players walked both loops, every resident, each encounter band and Split Crown. Separate runs with administrator travel and pre-fight healing completed all ten hand-ins for all four classes in each nation.
- [x] **T-ART-05** · Boot the extracted build at 1600 × 900 with fresh settings. Check login, character selection, HUD, inventory and the storage guide there and at 1024 × 768 and 1920 × 1080. Compare all three sizes in `out/quality/twinlight-inventory-pairs.jpg`. The 1024-wide inventory uses side actions. From 1536 px up, the actions sit below the pack. The overlay comparison is `out/quality/twinlight-inventory-shade-pairs.jpg`.
- [x] **Assets #3, comments 8822 and 8841** · Use soft shadows under the feet and clear the two circles at the start. Give the skipper and four other creatures distinct objective icons. Show counts as they change and a teal check when the contract is ready. Name the next contract and giver at each hand-in.
- [x] **T-ART-05** · For playtest 8965, walk the ten contracts with each of four classes in both nations. All eight characters reached level ten and handed in all ten contracts without administrator travel or healing. Reopen the extracted game at all three supported test sizes.
- [x] **ART-041** · Distinguish the destination from the player on the contract map. Compare both sizes at Lio and both Details buttons at Sen in `out/quality/twinlight-contract-destination-pairs.jpg` and its proof archive. Check the route from the east forge to Nara around the cottage.
- [x] **Assets #3, comments 8822 and 8841** · Keep the next contract and giver in local chat after each of the first nine hand-ins. Verify the private reminder on all eight class and nation routes. Keep the final bell scene after the tenth hand-in.
- [x] **ART-041** · Clear the view when turning beside Tavi and walking from Sen to Pella. Check the cottage ladder, the market approach and the eight on-foot routes in the revised walk grid.
- [x] **ART-041** · Show the path through Other business at Orin, Pella and Nara. Keep a single service button for each resident. Check that the contract list still comes first when a contract is available and that no empty contract button remains after hand-in. Keep the Party board filters within levels 1–10. Its labels match Nara’s menu.
- [x] **ART-041** · Fit the contract frame to the two or four rewards. Keep Details on requirements that open a map. Direct players to the northwest bend and the north road at Split Crown. Check that all ten summaries fit above the minimap without scrolling.
- [x] **ART-041** · Show the two turns at the west and north lamps on the shared map. Match their blue cloth and gold star in the key. Check the full key and both menus at 1024 × 768 and 1600 × 900.
- [x] **ART-041** · Draw the eight lantern posts on the shared map and explain the one-light and two-light routes in the atlas key. Find fits all fifteen names on one page. The sixteen unused optional rows 16–31 account for sixteen warnings in TST-041.
- [x] **ART-041** · Open all six topics from one Field guide menu. Give the turn away from Lio, the red return to the tower, the blue road west to the moths and the turn north to Sen after reporting to Tavi. Keep Find above Contents. Check wrapping at three sizes and compare both playtest windows in `out/quality/twinlight-first-guide-pairs.jpg`.
- [x] **ART-041** · Show a named button and full directions on the journal’s By level tab. Check title and Map separately at both field sizes. The title opens the contract and Map identifies the giver.
- [x] **ART-041** · Distinguish the two routes by emblem. Keep the star on red and use a waxwing on the blue pennants, the tower’s west panel and the atlas key. The four blue gate lights keep their stars.
- [x] **ART-041** · From Tavi, follow the red pennants back to the tower, then take blue west. The offer names the right turn at the last blue pennant. Check the selected name after pressing Z before starting combat. The strip shows the route, both moths and the return to Tavi.
- [x] **ART-041** · Match Sen’s green cottage to Tavi’s directions and the map. Check the market approach and the gable from Sen’s side of the lane.
- [x] **NQP-024, NQP-027** · Use the full 128 px portrait when the client replaces an image. Give Pella, Orin and Nara their own portraits on the contract list. Check the recipient and map portrait after opening a contract.
- [x] **ART-041** · Keep the moth lesson above the marker at Tavi. Show the turn and the keys for seven seconds and check all three lines against the minimap and tracker.
- [x] **ART-041** · Set out from Sen via Pella and turn south at the tall lantern on the west road. Check that both Details buttons in *Reed silk* show the same skipper camp and the same turn.
- [x] **NQP-044** · Separate objectives from rewards with headings. Show Close beside a single dialogue choice and check that closing leaves offers and hand-ins unchanged.
- [x] **ART-041** · Point back to Sen’s green cottage after *Reed silk*. Show the south turn to Pella in the offer, map and ready text for *Market day*. Check the walk between them and the hand-in with no silk left.
- [x] **ART-041** · Walk from Sen through the west market to the marked skipper camp and back. Each class in each nation passed Pella, the road, the turn and the lantern in both directions, then handed in at Sen. Check the route against the walk grid with `tools/check_twinlight.py`.
- [x] **BLC-032** · Show the turn to Tavi as soon as *First steps* is ready. With the strip still closed, check the red pennants and Tavi’s name above Lio at both playtest sizes.
- [x] **NQP-045** · Keep the destination star clear of the player arrow on the short walk south from Sen. Centre the pin tip on the contract point and check all fifteen locations against the map edges.
- [x] **ART-041** · Keep the west lantern and the turn south in the *Reed silk* summary. Give the open strip five lines so both counts, the ground bundle and Sen’s name fit without scrolling.
- [x] **ART-041** · Name Sen’s green cottage in the hand-in at Tavi. Keep both turns in local chat beside the XP gain at both playtest sizes.
- [x] **NQP-044** · Show a moth and “Defeat moths” in *Wings in the grass*. Keep Waxwing Scale as a separate drop. Check the offer, map and hand-in with no scales in the pack.
- [x] **ART-041** · Keep the next turn and hand-in visible in the journal. Double-click opens the contract and the gold checkbox tracks it. Check journal text, strip summaries and map captions for all ten contracts with `tools/check_viewports.py`. See `out/quality/twinlight-local-hand-ins-pairs.jpg` for Orin and Nara.
- [x] **ART-041** · Separate the moth and skipper paths on the west road. Connect Sen’s green cottage to Pella and give both turns on the way back from the skippers. Walk both ways with two players and check all 80 hand-ins across both nations and four classes. See `out/quality/twinlight-west-road-turns-pairs.jpg`, `out/quality/twinlight-market-footpath-pairs.jpg` and `out/quality/twinlight-sen-map-pairs.jpg`.
- [x] **ART-041** · From Tavi, open By level and follow the first route to Sen. Give the turn north at Pella on the same map after the skipper hunt. Check the caption against the client’s 29 px line spacing and compare both routes in `out/quality/twinlight-sen-road-visit-pairs.jpg` and `out/quality/twinlight-sen-road-visit-home.jpg`.
- [x] **ART-041** · Point west to Nara from the crawler meadow and north past the east road from the orchard. Check both directions under the count in `out/quality/twinlight-hunt-return-detail.jpg`.
- [x] **ART-041** · Give the return from the ridge fork to Nara and from Split Crown to Lio on the Location maps. Compare both objective buttons and the hand-in at both playtest sizes in `out/quality/twinlight-ridge-hand-ins-pairs.jpg` and its companion sheets.
- [x] **ART-004** · Give the market’s lane walls individual signs for grain, fruit, cloth, tea and stationery. Keep the existing stalls, counters and walking space. Compare the six placements and the view when leaving Tavi in `out/quality/twinlight-market-walls-pairs.jpg` and its companion sheets.

### Features left off in Twinlight

Paths below are relative to `package/`. Start a separate playtest database. Previously saved zone IDs and quest progress belong to the archived campaign.

| Feature | Effective setting |
|---|---|
| Other towns and exits | Both `profile/characters.toml` starts and all homes and respawns use zone 1. The only server record, `zones/twinlight.cszsrv`, has no warps or exit events. Its events give contract directions and play the dawn bell scene. In `profile/world/helper.toml`, `town.points = []`. |
| Player combat | `tables/zones.toml` selects `hostility = 1`. That row in `tables/hostility.toml` sets `players = "never"`. |
| Wars, sieges and waves | In `profile/war.toml`, `war = []` and `castle = []`. The schedules, war objectives and wave tables are absent. The ten completion scripts send nine private directions and start a private story scene after quest 10. `profile/wkc.toml` omits `war_map`, `objective_flags` and `objective_sound`. |
| Clan matches, duels and arena | `profile/war.toml` omits `clan_battle`, `duel` and `arena`. The zone table contains no match field or instance. |

## Earlier quality review

- [x] Measure the current folder package with `tools/measure_quality.py`. The JSON contains per-asset records and the Markdown report explains the distributions. Repeat from a separate output folder after each pass. In a temporary copy, all 19,798 embedded views round-tripped through the engine encoder and the Python decoder. Both reports matched the originals byte for byte.
- [x] The native client confirmed both shops and the last field rewards in 15 repeatable frames. Assets #3, comment 6212 includes the replay jobs and receipts. In a separate server session one player completed all 16 contracts from level 30 through 50 and received 1,946 copper across 20 hand-ins. An administrator set the starting level and prerequisite, moved the player between stops, equipped gear and healed. The player earned the hunt credits, collected the drops and used the depth comb.
- [x] Compare the measurements with the maintainer’s minimums on assets #3, comment 6229. The outdoor targets are at least 120 distinct shapes, at most 12 placements per shape on average and at least 650 placements per km² in the wild. Creatures need 24 bones, four parts and 14 clips including a run, a walk, a stun, two attacks and two idles. Run `python3 tools/check_budgets.py --strict-quality` to list outstanding work.
- [x] Compare shape variety, wild coverage, cliff faces, ground, trees, buildings and water at eight repeatable locations each in Bellwater Reach, Sedge Ferry, Chalkbank Reach, Lantern Fen, Copper Sluices, Siltglass Outer Terrace, the Weir, Lower Spillway, Stillmere and Embercut.
- [x] Check the shared Measure and Court gallery layout against the original collision hulls, fourteen section positions, wall and binds.
- [x] Park new level bands and the remaining zone passes for the world reset.
- [x] Bring all 34 creature looks to the articulation and motion floors in `tools/budgets.toml`. Each has 25–42 moving joints, four or five rendered parts sharing a painted atlas, and 14 clips. The source checks cover distinct poses, loop seams, visible joint weights and local ground clearance. The native viewer can play the full set. The action bindings cycle the two idles and two attacks. Some extra clips are for inspection and have no gameplay trigger.
- [x] Hold both boots in place while sitting and rising. Check all fitted garment meshes against the local ground plane, including each reduced level of detail.
- [x] Compare the eight player bodies and 264 fitted outfits in the eight fixed views below. Show the inside faces of open cuffs, shoulder plates and skirt panels as the limbs turn.
- [x] Relax the unarmed idle. Check both hands against the lower garments on all four levels of detail.
- [x] Refit the Kilnwright shirt and leggings at the waist. Compare the painted wraps in the same eight poses, then at 14.5 m from the front and back.
- [x] Fit the Sounder tails over the seated and running legs. Check the belt and the crescent below the collar.
- [x] Turn the common field buckles into their belts and check the profile views.
- [x] Tuck field shirts below the waist strap. Ease coat and robe panels over the seat. Check the same sets standing, running and seated.
- [x] Compare Ropewatch, Haulguard, Leadsman and Sunplumb at 14.5 m on eight bodies. Distinguish the Sunplumb robe from its trousers with a red facing, embroidered plumb line and dark leggings.
- [x] Match the width of field belts to the male Solar shirts. Inspect the outer ends of the strap from the back and profile.
- [x] Check the long field robes on all eight bodies in the fixed poses. Let each panel follow the thigh on its own side of the opening.
- [x] Draw elevation contours and the two pool paths on the Siltglass map. Keep the live court pins at world scale and show both entry points in a separate enlarged plan.
- [x] Open the local atlas page for all ten fields and both court instances. Check the overview links, note areas, map coordinates and finder against the journal locations.
- [x] Compare all 56 field uniforms on the two human women at 14.5 m, front and back. Separate the lamp and oilcloth trims in Lantern Fen and the crossbeam and sunrise patterns at Chalkbank.
- [x] Give the Copper and Terrace crews different shoulder and chest cuts by class. Check the changes from both directions on all eight bodies.
- [x] Compare the Bellglass storm capes and Hushsalt coats at 14.5 m. Carry the class markings around the back and break up the old shared cuts with coils, a pointed cape, stepped shoulders and a diagonal shawl.
- [x] Weight the field trouser fronts toward the hips as the wearer sits. Retest the 56 split robes in the native viewer and on the exported meshes.
- [x] Drape the rear hem from the seat, then check the boots separately from trousers in the same ten poses on 56 field robes. Check clearance at all four levels of detail through sitting and rising.
- [x] Ease the trailing edge over the lifted heel. Check the split panels against both legs and boots at every frame of the walk and run, plus the seated and stationary samples.
- [x] Check collarbone motion, upper sleeve twist and elbow folding on all ten player timelines. Compare the unarmed wave and conversation clips at the same frames on all eight bodies.
- [x] Bind three idle choices and four conversation takes to the 21 town looks. Check their loop seams, timing and distinct poses across all seven libraries.
- [x] Split the six capital uniforms into six visible pieces per resident. Keep the face, hair and hands on a separate 512² atlas and check the combined picking mesh at every distance.
- [x] Separate the eight field station outfits into head, hair, hands, upper, lower and feet. Check the portrait and work clothes at the counter and at 14.5 m.
- [x] Fit the healer’s cuffs to the sleeve weights. Seat the key ring, ledger and reel against the belt or hand and compare the same nine counter poses.
- [x] Separate the wharf, kiln, island, ore and sluice workers by headwear, hair and markings. Compare the eight portraits in front, profile, at the counter and at 14.5 m.
- [x] Curve the cuffs around both forearms and turn the edges under. Check both healers with the same nine counter views and at the stride and dressing poses.
- [x] Distinguish station coats with regional dyes and fitted shoulder wraps. Check the outlet smith’s eye plane and crest against the horn cuffs.
- [x] Keep the survey marks and straps against the work cloth below the shoulder wraps at the wharf, kiln and copper station.
- [x] Retain the moths’ leading feet and the copperthroat kite’s toes and throat at all four distances. Compare landing contact and the last fallen pose on the same frames at every level of detail.
- [x] Preserve the body, muzzle and curling horns at distance. Keep the vixens’, boars’ and rams’ paws under their ankles across all four draw distances. Check the contact frames for idle, walk, run, the species motion and the final grounded pose.
- [x] Carry the paw pads into the far meshes for eleven more four-legged looks. Check their idle, walk, run and last fallen frames at all four detail levels.
- [x] Check all six feet at distance for the two shell grazers and the sluice crab. Keep the middle ring of each pad beneath its knee.
- [x] Retain the webbed toes of both skippers and the feet of both waders in the far mesh. Compare the same contact frames at all four levels for every creature.
- [x] Carry the three central sails, webbing and eye contours through the last detail switch on the fenback. Retain the gnat’s wing bend and the lantern’s hanging beads.
- [x] Preserve the broad stone chest and shoulder blocks on both wardens at the last draw distance.
- [x] Keep the otter and fanfoot bodies broad between the near and far meshes. Compare idle and run from the same angle through both changes.
- [x] Check the head and body under the raised wings of all three moths in profile. Preserve their width through both distant meshes.
- [x] Keep the gnat’s eye sockets, the lights on the feelers and the curve of the wings through the middle distance.
- [x] Support the crawler’s feelers and jaws, the sillback’s spines and the scale-back’s eyes on rounded surfaces at the middle distance.
- [x] Keep the pool drakes’ moving dorsal crests seated on the back and tail. Support the cheek fans with a full head and jaw in the far mesh.
- [x] Preserve shoulders, joint bends, hair and hems on the eight base bodies and 32 starter fits at the two longest distances. Keep the picking mesh stable.
- [x] Preserve the bends in the sleeves and trousers of the 232 interchangeable ferry and field outfits. Check the combined costs of upper and lower parts on each body.
- [x] Check every compatible upper and lower clothing pair, including one starter piece worn with default clothing, against the four triangle budgets.
- [x] Seat each boar tusk inside the muzzle on all four meshes. Keep the hoof pads in the middle silhouette. Compare the hit pose, the run and ground contact on all three coats.
- [x] Round the middle vixen paws and ram hooves. Keep the brush and the ram brow at the last switch. Compare idle, run and hit at every level on all four coats.
- [x] Carry four jointed primaries per wing into the far kite. Compare the leading and trailing edges in flight and after a hit, then check all four meshes through landing.
- [x] Retain the eyes and broad backs of both skippers at distance. Keep the webbing in contact with the ground through the jump and landing.
- [x] Preserve all six legs and both luminous feelers on the lamp gnat. Check the closest three meshes for changes and compare all landing frames.
- [x] Keep the clubbed antennae of the Waxwing, Ashglass and Mosswing moths visible through the final bank. Compare all four silhouettes and landing contacts.
- [x] Keep the outlet drake’s eyes, jaw and seven crests visible at all three reductions. Check the tail and feet in profile, running and recoiling.
- [x] Retain all four scales, eyes and rounded jaw on the Scale-back. Check both distant switches and the lowest point in every clip.
- [x] Keep the full pads through the first otter switch and the knee bends and ear outlines through the last. Compare the two dive cycles frame by frame.
- [x] Keep the swept crowns, eyes, wing folds and long bills on both waders at distance. Check the neck curves in profile and sample both birds through the full timeline.
- [x] Show all eight ochre spines at distance on the Sillback. Check the eye and cheek triangles and their skin weights on both otters, the Sillback and both waders.
- [x] Keep both lamps, both eyes and all six legs connected in the gnat’s far recoil. Compare all 39 landing frames and check the point of each feeler.
- [x] Check the digging pads, short ears and eye contact through the last burrower switch. Check all four leg roots against the moving trunk in every clip.
- [x] Check the Fanfoot Skater’s leg roots, webbing, gill flaps and turning eyes through a heel sweep. Inspect the contact with the flank at all four mesh levels.
- [x] Check all five Chimeback plates against the trunk and each other through the shell brace and rattle. Keep both ears, sockets, eyes and the jaw.
- [x] Check both wardens in motion at four distances. Keep the fingers in the middle mesh and the two crown stones, full wrists and lit eyes in the far mesh.
- [x] Keep Bellcap and Shellcap pads attached, round the shell rims and check all four closed meshes for detached pieces.
- [x] Seat both otters’ legs inside the reduced flanks and check the Tidecrest fins against the moving tail at all four distances.
- [x] Check all four Sillback leg roots through the stride, brace and fall on each mesh.
- [x] Check the hips, shoulders and tusks of the three boars at the farthest distance.
- [x] Check the vixens through the stride. Keep both ears against the skull and fill the far chest and brush.
- [x] Keep the Hart’s face and shoulders together under all six antler branches and test the full stride.
- [x] Give all three boars a full nostril rim in the closest two meshes and test both sides against the moving muzzle.
- [x] Root both ram horns in the brow, preserve the curl through the first reduction and check the ears and horns through all 14 motions.
- [x] Keep all twelve claws seated on the Pool Drake pads and test the six teeth against the upper jaw on both variants.
- [x] Anchor the forelegs of both skippers and preserve the heel bend and web contact through the far reduction.
- [x] Keep the Fanfoot Skater webs seated when the far mesh reduces the root rings to points and check all twelve against the pads.
- [x] Anchor the wings and legs in the thorax, join the moth heads to their collars and check the moving joints across all four meshes.
- [x] Keep the crab eyes visible at a distance and check each moving claw, stalk, whisker, leg and pad across the three reductions.
- [x] Paint soft ground shade from the visible scenery in Bellwater. Check the light map at every cell edge and compare the ground beneath the green, the stalls, the woodpile and the fallen trees.
- [x] Paint layered beech leaves and cooler fir sprays and verify the 3D tree meshes and collision shapes against the previous version.
- [x] Carry the shade beneath the sheds, posts and stacked goods at Sedge Ferry into both terrain maps, keeping it out of the deeper channel.
- [x] Ground the kiln, sleds and quarried stone in the pale cartways. Check the wet margin and the joins between guarded samples.
- [x] Broaden the upper branches of the woodlot beeches and elms and break up the canopy with layered tufts. Refresh the shade they cast in Bellwater, Sedge Ferry and Chalkbank.
- [x] Break the cliff seams into offset beds and weather the outcrops with chipped ledges, iron and lichen. Compare the eight Bellwater views.
- [x] Soften the joins between the reed stacks, platforms and peat at the edge of the pools.
- [x] Paint the cool shadow of the wheel, pipe supports and ore stands over the marked haul roads.
- [x] Settle the survey frames and camp on the ash track. Verify both charts against the distant terrain colour.
- [x] Bring out branch sockets, lichen and splits in the bark. Check the cylinder join on the source atlas and four box-filtered reductions.
- [x] Ground the Weir court walls, timber galleries and piers while leaving the stream clear under the crossings.
- [x] Seat the Spillway watch houses and haul timbers in shade above the high-water stain.
- [x] Carry the shade at the Stillmere warehouses out to the survey camps. Check the harbour paving on the eight matched routes.
- [x] Set the Embercut kilns, baskets and trail camps into cool shade on the oxide tracks.
- [x] Extend the ash track shade past the pools to the outer survey camps. Verify Bellglass and Track at their original cameras and compare the other six views again.
- [x] Vary the width and fall of the exposed iron beds at the sluices. Keep the 100 cliff sections behind the closed bank and compare them from the same eight positions.
- [x] Set the foot of the ash bank back under the fluted cliff sections. Check the closed band, unchanged walk surface and eight original views, especially Float, Mast and Outlet.
- [x] Break up the Sedge Ferry willows with hanging clusters and smaller leaf patterns. Check the Ford sightline, all six collision meshes and the shade maps wherever the trees grow.
- [x] Close the exposed ends of the cut-stone courses under the Embercut parapets. Match their edges and check both Well and Forge from the original eight cameras.
- [x] Set the lake bank back beneath the limestone at Stillmere. Keep the water sheets, walked terrain and cliff profiles fixed, then repeat the eight shoreline views.
- [x] Expose the lower marl on the ferry bank at distance. Recheck the full crest, wet margins and eight existing views including Bitts and Reedbed.
- [x] Continue the Sedge shade to the outer lamp stations. Repeat the eight ferry views and add a pair at each of two distant stops on the chalk road.
- [x] Extend the scenery shade along the road to the twin jib and the wharf crane. Check two distant camps and repeat the eight original views.
- [x] Extend the scenery shade along the road to the net eaves and the spool room. Check two distant camps and repeat the eight original views.
- [x] Extend the scenery shade along the road to the pump shed and the haul beacon. Check two distant camps and repeat the eight original views.
- [x] Carry the cool shade under the trees to the far side of Bellwater. Check the eight village views and two of the outer woodlots.
- [x] Fit the two national emblems inside the Weir clock and the title bars of the public counters. Check both nations with all 31 windows.
- [x] Fit broken stone to the slopes below seven Sedge cliff sections. Check relief over the walking surface, the river and the eight ferry cameras.
- [x] Set out work yards on the Sedge lamp road and wear tracks to each of its 21 stations. Preserve spawning grounds, door approaches and the carriage road. Compare Lamphouse and Signal with the eight ferry views.
- [x] Dress the 21 outer crane and quarry stations with thorn trees, slaking boxes, tailings and cart tracks. Check the approach to each and compare Crane and Jib with the original eight views.
- [x] Lay out the outer reedwright yards, willows and worn approaches. Check all 21 doorways and compare two outer stations with the eight pool views.
- [x] Break the pale chalk heaps at the crane yards into small angular chips. Leave dense fans beside the working faces and thin them to pairs along the track. Check the buried edges against the exported ground at all 21 yards.
- [x] Use small, earth-stained marl fragments at the 21 lamp stations. Keep the large water-worn stones by the bank. Thin the scatter towards the road and check Signal and Lamphouse from the original approaches.
- [x] Set peat-stained shingle into the turf around the 21 reedwright stations. Thin the chips from a fan at each workshop to pairs at the approach. Check Eaves and Spool alongside the eight original views.
- [x] Dress the outer pump sites and beacons with ore spoil, crates and wheel tracks. Check all 21 stations and compare Pump and Haul alongside the original eight views.
- [x] Bring the orchard and elm groups down to the Bellwater road. Check the approaches with the full collision clearance and compare both woodlots with the eight village views.
- [x] Bed rust, ore and weathered copper chips at the 21 pump sites. Scale the spoil to 26–31 percent and thin each fan from eleven fragments at the working face to two by the track. Check Pump and Haul alongside the eight fixed views.
- [x] Illustrate Reed, Lantern and Floodgate for the ferry fortune draw. Conceal the three results behind a shared card back, clarify the main button on each page and compare all five native page states.
- [x] Fill long stretches of open ground beyond the Stillmere survey camps. Compare the two widest clearings and the eight original views, then check walkable ground, spawns and road clearance.
- [x] Break up the open ash flats with rocky thickets beyond the road. Measure distances to the nearest prop and check two clearings alongside the eight original views.
- [x] Plant smaller windbreaks in the most exposed gaps on the Sedge floodplain. Check Glade and Hollow beside the eight original views and measure clearance along the road.
- [x] Fill the gaps beyond the aspen belts on the terrace. Recheck the court, road, spawn reservations and the eight camp views with two more from the high ground.
- [x] Group the last open pockets of Bellwater under mixed beech and fir cover. Keep the orchard plantings, compare the two largest glades and repeat the original eight views.
- [x] Plant fir and scattered ore outcrops on the benches above the Hushsalt Steps. Compare the eight sluice views and the two widest openings, and verify the spur road.
- [x] Set off the Inkfen towpath with willow, peat shelves and marsh plants. Check the road, all reserved spawns and the pool views with two additional views of the flats.

### Player detail review

Run `python3 tools/review_creature_lods.py --players --output out/player-review lunar-elf-f-stillwater solar-beast-m-base` with the native viewer on a display. Use a body name with hyphens, followed by `-base` or a hyphen and the outfit directory name. Omit the names to capture every fit.

Each row compares the same idle, running or seated pose at all four mesh levels. Look for a sleeve losing contact with the shoulder, a panel disappearing at knee height or a lock of hair collapsing into a line. The inspection and overlap measurements work as described below.

### Creature detail review

Run `python3 tools/review_creature_lods.py --output out/creature-review` with the native viewer on a display. Append one or more folder names such as `tidecrest-otter fanfoot-skater` for a subset. The first run makes a separate inspection package. The next capture reuses that release when the inputs and packer match.

Each `levels.jpg` shows idle, run and hit at the same frame and camera across all four authored meshes. The inspection package promotes each level by swapping node names. This tests geometry independently of runtime distance selection. Percentages show foreground intersection divided by union with level zero. Check visible breaks between the head, body and limbs. Thin wings and feelers can lower the score even when the body is intact. See `silhouettes.json` for screen area, overlap and the bounds of every separate region. Inspect even small clusters near eyes, feet and wing tips. Single pixels can be thin tips separated by rasterization. For the ferry otters, Sillback and waders, `tools/check_articulation.py` also checks that each eye crosses the cheek surface and shares the same rigid joint at all four levels.

### Outfit cameras

Use `python3 tools/review_uniforms.py` to check class coverage. To compare the four classes at one level, run the distant outfit views into a shared output directory, then point `--frames` there and select `--level 26` for the Gatewardens. Add `--body human_f` to inspect a single body. The outline measure is the fraction of the combined silhouette covered by only one outfit. The colour measure counts pixels in the shared silhouette where any RGB channel differs by more than 24. Review the actual frames alongside these values. They include hair and exposed skin.

For the two-panel field robes, `python3 tools/measure_robe_fit.py` reports intersecting triangle pairs on the exported level-zero meshes. The `triangle_pairs` counts cover trousers and robe panels. The separate `boot_pairs` counts cover boots against the same panels. Compare each cut with its earlier version at the same clip fractions. Inspect the seat and trailing edge in the viewer as well. The counts include hidden surfaces. Use `--stride` for every walk frame followed by every run frame, omitting the repeated endpoint of each loop. The `frames_per_clip` record gives the split for each fit.

Use `python3 tools/review_outfits.py --store out --output out/fit-review` on the checked unsigned release. The default channel is `asset-check`. Set `--outfit tideguard` for its four fitted versions or `--body lunar_elf_m` for one body. The default renders all eight base bodies. Each output folder contains native frames, camera settings and a sheet. Reuse the checked store for every outfit from that revision.

The eight samples are front, quarter, profile, back, step, run, sit and cast. Keep the target at (0, 1, 0.02) m, the camera distance at 4.93 m and the vertical field of view at 29 degrees in a 650 × 650 frame. A cropped hand fails the review. `--check-only` checks slot coverage, body-specific skeletons, clip tables, animation layers, sample frames and fit inventory without starting the viewer.

Use `--distant` for two more views of idle frame zero from 14.5 m and the corresponding crops. Use the same target, field of view and viewport with elevation 8 degrees. The front azimuth is 13 degrees and the rear is 158 degrees. Inspect the central 200 × 250 pixels at native size.

Every body folder includes `regions.json`. For each frame the list contains foreground areas in descending size, with inclusive pixel bounds `[area, left, top, right, bottom]`. The first entry normally covers the figure. Inspect any additional areas for floating fasteners or cloth seen edge-on. Pixels differing in any RGB channel from the top left background count as foreground. Diagonal contact joins areas and regions smaller than 16 pixels are omitted. An extra region is a cue for visual inspection. An overlap inside the silhouette can still hide a seam.

### Bellwater camera positions

Use Wren, level 15, nation 1, race 2, class 1, strength 20 and spirit 15, with no equipment. Start zone 1 at time 38700. Use yaw 0, pitch 10, distance 5.5 and a 1024 × 768 viewport. Record the unmasked frame at 6.4 seconds. Check the eight settings against the jobs attached to assets #3, comment 6254. Moving actors and combat values may differ.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bank | 65 | 2.58939 | 26 | -93.814 |
| Dyers | 32 | 4.69538 | 38 | -150.255 |
| Flowers | 51 | 4.75935 | 36 | -99.462 |
| Green | 35 | 4.87068 | 38 | -14.036 |
| Lane | 21 | 4.03229 | 26 | -37.875 |
| Pine | 39 | 6.96300 | 72 | -34.992 |
| Ring | 76 | 9.42593 | 79 | -23.199 |
| Timber | 31 | 6.36484 | 62 | -12.529 |

### Sedge Ferry camera positions

Start in zone 2 with the same Wren, lighting, camera and frame settings as Bellwater. Leave the character still. The Hollow Wardens sometimes walk through the foreground at Drying.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bell | 91 | 3.89581 | 45 | -172.875 |
| Bitts | 24 | 3.87604 | 47 | 167.471 |
| Cover | 50 | 5.49105 | 61 | -41.987 |
| Drying | 91 | 4.80769 | 52 | 23.199 |
| Ford | 110 | 5.06331 | 37 | -180.000 |
| Reedbed | 40 | 3.75372 | 45 | 178.152 |
| Ridge | 56 | 11.69915 | 90 | 26.565 |
| Towpath | 65 | 4.10089 | 42 | 72.897 |

### Chalkbank Reach camera positions

Use the Bellwater camera and frame settings in zone 5. Set Wren to level 15 with strength 20 and spirit 15.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Beacon | 171 | 27.38567 | 178 | -40.601 |
| Datum | 86 | 11.9826 | 98 | 18.435 |
| Fork | 88 | 9.20082 | 77 | -54.462 |
| Kiln | 160 | 16.91774 | 119 | -153.435 |
| Quay | 56 | 4.66511 | 41 | 116.565 |
| Scales | 51 | 4.54694 | 40 | -45.000 |
| Shelf | 130 | 30.28855 | 154 | -26.565 |
| Sled | 110 | 26.00626 | 129 | 12.529 |

### Lantern Fen camera positions

Use the Bellwater camera and frame settings in zone 6. Set Wren to level 34 with strength 102 and spirit 68.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bridge | 78 | 3.72 | 76 | -53.130 |
| House | 205 | 8.15467 | 183 | -113.962 |
| Island | 43 | 7.0753 | 142 | -45.000 |
| Lamp | 54 | 3.88238 | 58 | -54.462 |
| Midway | 105 | 3.72 | 97 | -56.310 |
| Reedwright | 34 | 3.98248 | 46 | 33.690 |
| Third | 159 | 3.72 | 138 | -52.125 |
| Wick | 38 | 4.02472 | 45 | -26.565 |

### Copper Sluices camera positions

Use the Bellwater camera and frame settings in zone 7. Set Wren to level 32 with strength 96 and spirit 64.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Gate | 208 | 25.7637 | 181 | 143.130 |
| Hopper | 42 | 7.40343 | 51 | -111.801 |
| Launder | 92 | 8.63465 | 74 | -71.565 |
| Pan | 80 | 8.76722 | 78 | -26.565 |
| Pipes | 150 | 12.56196 | 111 | -177.000 |
| Quay | 35 | 6.24033 | 45 | -108.435 |
| Samples | 64 | 8.16297 | 63 | -39.806 |
| Wheel | 133 | 11.45086 | 104 | 173.660 |

### Siltglass Outer Terrace camera positions

Use the Bellwater camera and frame settings in zone 8. Set Wren to level 32 with strength 96 and spirit 64.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bellglass | 850 | 17.65383 | 802 | 119.745 |
| Camp | 24 | 10.62687 | 35 | 45.000 |
| Float | 59 | 11.14934 | 84 | -135.000 |
| Gauge | 46 | 8.64002 | 45 | -18.435 |
| Mast | 108 | 11.11321 | 123 | -141.340 |
| Outlet | 157 | 20.41999 | 146 | -171.870 |
| Pool | 67 | 8.1864 | 62 | -48.814 |
| Track | 704 | 22.17978 | 911 | -149.036 |

### Weir camera positions

Start war 1 in zone 3 at time 38700. Use Wren at level 32 with nation 1, race 2, class 1, strength 96, spirit 64 and no equipment. Capture the full 1024 × 768 frame at 6.4 seconds with yaw 0, pitch 10 and distance 5.5. The war timer and live actors can vary.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bend | 166 | 7.04088 | 171 | -136.123 |
| Crown | 266 | 9.00014 | 251 | 121.759 |
| Gate | 204 | 8.07874 | 256 | -90.000 |
| Kiln | 262 | 9.99991 | 374 | 33.690 |
| Market | 60 | 5.78549 | 243 | -163.301 |
| Muster | 63 | 5.55514 | 267 | 171.870 |
| Reedcut | 261 | 12.99995 | 126 | 41.987 |
| Shore | 238 | 7.14269 | 194 | -73.072 |

### Lower Spillway camera positions

Start war 3 in zone 4. Use the Weir character, time, viewport, camera and frame timing. Capture before the gathering phase. Both crossings are visible from the same bank.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bitts | 55 | 3.84234 | 48 | 6.340 |
| Board | 28 | 4.25763 | 50 | -120.964 |
| East | 96 | 4.08258 | 50 | 0.000 |
| Gather | 65 | 3.99176 | 50 | -96.340 |
| Lock | 66 | 4.51984 | 79 | -69.444 |
| Timber | 28 | 4.00714 | 58 | 0.000 |
| Watch | 90 | 4.21588 | 75 | -23.962 |
| Wheel | 34 | 4.11627 | 80 | 53.130 |

### Stillmere camera positions

Use zone 9 with the Bellwater camera and lighting. Set Wren to level 32, nation 1, race 2, class 1, strength 20 and spirit 15 with no equipment. Reedbed and Survey look out over the two upper lakes. The other six views follow the marina from the market to the east gate.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Bridge | 98 | 5.9288 | 101 | -60.000 |
| Counts | 73 | 5.90268 | 90 | 85.764 |
| East | 141 | 8.6703 | 118 | -63.435 |
| Forge | 115 | 5.90976 | 111 | -167.578 |
| Market | 50 | 8.54261 | 91 | 111.855 |
| Mooring | 48 | 8.54969 | 94 | 3.612 |
| Reedbed | 514 | 7.39123 | 482 | 37.405 |
| Survey | 814 | 7.72473 | 694 | -29.358 |

### Embercut camera positions

Use zone 10 with the Bellwater camera, lighting and frame settings. Set Wren to level 32, nation 2, race 6, class 1, strength 20 and spirit 15 with no equipment. Kiln and Pass look along the outer road. Well faces the cistern from the south.

| View | X | Y | Z | Heading |
|---|---:|---:|---:|---:|
| Forge | 105 | 18.40238 | 100 | -126.870 |
| Gate | 144 | 22.45054 | 121 | -41.186 |
| Kiln | 553 | 15.94043 | 419 | 11.310 |
| Pass | 902 | 16.69166 | 834 | 98.427 |
| Start | 42 | 5.11385 | 52 | -86.186 |
| Switch | 111 | 11.56097 | 59 | 77.471 |
| Wash | 101 | 12.65522 | 80 | -153.435 |
| Well | 96 | 17.61355 | 99 | -153.435 |

## Level 51–60 · Inkfen Narrows (on hold)

- [x] Follow the north-bank towpath from the Copper causeway to the netters’ house. Willow creels and drying fans mark the peat backwater. A shallow gravel ford crosses to the nesting bank. The field chart, sound field, return arch and enclosed fen rim cover the survey.
- [ ] Populate the nesting bank and backwater with wildlife, drops and a deep encounter.
- [ ] Extend the level table, field contracts and all four class schools. Outfit both national crews.
- [ ] Play the towpath, ford and netters’ house in the native client.

## Field journal

- [x] The contract and reward windows show the copper coin and an open journal for experience. The display binding uses a separate experience row. Rewards remain numeric. Native hand-ins at Ilven, Aven and Nera show the amounts beside the new icons.
- [x] The conversation list shows “· Active” and “· Ready” after each title. Native captures of Ilven’s first contract now show both labels in full at 1024 × 768. The social route check measures all titles against the fourteen choice buttons.
- [x] Widen the quest strip caption to 288 px and allow two lines for long contract titles. The first native Bellglass hand-in showed the end of the title clipped after “slack li”.

## Sedge Ferry nursery

- [x] Nim sells a speckled Reedspoon egg for 26 copper and hatches it for two. Its harness supports naming and all three familiar stances. At familiar level three the bird sifts the reeds to restore six mana to its keeper.

## Level 41–50 · Hushsalt Steps

- [x] Follow the marked brine track from the Terrace transfer at the Copper Sluices. Eroded salt fins stand above the dry spring. Wooden measuring combs mark each bench and the last pump shelter. The field chart, walk grid, environmental sounds and closed copper rim cover the same route.
- [x] Three groups of level-41 fanfoot skaters forage beside the first benches. Their webbed feet turn into a raking heel strike. The 16 skaters drop serrated salt combs.
- [x] Ten brine lanterns hover beside the spent spring. Eight larger level-49 choristers gather in two groups beyond the middle gauges. Both close their six petals in a chorus fold and shed hollow choir beads.
- [x] The ten advances from 41 through 50 grant twenty attribute points and five page points. Level 41 starts at 55,078 XP and level 50 at 109,798 XP. Two new five-level filters appear in crew registration.
- [x] Eight public contracts follow Nera’s spring register from the terrace ferry to the low choir and back. Ten hand-ins combine three hunts, two collections and a marked strip lifted from the third depth comb. The native client placed the salt strip in the bag and opened the contract-progress window.
- [x] Four level-44 field skills extend the base and commissioned journals. Gauge Break opens an opponent’s guard, Wake Thread slows a target, Deep Upwelling leaves a timed wound, and Clear the Vent lifts a harmful effect. Each has a journal icon and an animated field mark.
- [x] Aven carries sixteen spring arms and sixteen gauge-coat pieces. At level 43 the two nations can fit every body. At level 48 a hollow choir bead and 156 copper inlay any of the sixteen arms. The spring register pays for all eight class and nation loadouts.
- [x] The first native walk showed the choristers hovering over dry, unbroken ground. Three shallow seeps now follow the remaining vents, with green wet beds and narrow pale rims. The shelter and the foot route stay dry.
- [x] The skaters rasp their heel pads and the brine lanterns answer with beating chimes. Each species has five positional cues for breathing, attacking, taking a hit and two falls.
- [x] The native client showed 6,400 XP and 169 copper from Aven for *The low choir*, then 2,800 XP and 88 copper from Nera for *A page that can get wet*. The same contract continued to Evin in the server run for 3,250 XP and 160 copper. A separate visit to Aven through **Other business** bought a Fin Sabre for 162 copper, leaving 1,038.

## Level 31–40 · Bellglass Cut

The level-30 survey party follows a disused line of signal masts across the outer terrace. The last bell rings after its wire has gone slack. Both nations can follow the marked track from the Sedge road.

- [x] Place the arrival banner at y=150. At 1024 × 768 the full terrace name clears the upper-left map panel. Engine #92 records the original overlap.
- [x] Lay out the approach and survey camp. The terrain and field chart show the same 359 m fork. Wire masts lead between gravel banks to a bell frame, shelter and float cradle. The walk grid has a clear four-metre corridor from the fork to the camp. The approach carries the terrace wind and the camp has its own bell cue.
- [x] Stock the first three clearings with 16 level-31 chimeback grazers. Their articulated sounding plates rise during the brace, and they drop ringing scutes.
- [x] Two flocks of level-35 copperthroat kites and two level-39 keeper flocks occupy the gravel banks. The keepers dive at close range. Both drop banded pinions.
- [x] Extend the cumulative level table through 40. Level 31 begins at 21,078 XP and level 40 at 50,598 XP. The ten advances grant twenty attribute points and five page points. The Sedge crew register includes levels 31–35 and 36–40. All eight national and class rehearsals finish the old route eligible for the level-30 proof.
- [x] Evin Vale hands the finished level-30 survey to Bell Keeper Ilven Marr and line runner Ren Sill. Their eight contracts and ten hand-ins follow the loose wire to the roosts and back to Evin. Each has a charter entry, field notice and surveyed journal points. A traveller who starts at exactly level 30 reaches level 40, even with every collection item already in the bag.
- [x] At level 34 the Warrior learns Line Anchor, the Rogue learns Skimming Cut, the Mage learns Ridge Echo and the Priest learns Keeper’s Measure. Each appears in the base journal of both its original and commissioned class, with a distinct field effect and inventory-size icon.
- [x] Ilven Marr stocks sixteen signal arms and sixteen storm-mantle pieces at level 33. All eight bodies have fitted garments. From level 38, one ringing scute and 112 copper bind any of the sixteen arms.
- [x] At the last mast, the hollow crosswind carries grit and two whistle pitches. The 90-second field song *After the Last Wire* answers in five-beat phrases. The old terrace keeps its own score.
- [x] The native client walked into the grazer meadow at level 33 and the keeper roost at level 39. The first meadow capture showed a bare field of scree. Low oat tussocks and pockets of soil now distinguish the feeding grounds. In two embedded fights the activity log awarded 460 XP for the grazer and 690 XP for the keeper.
- [x] The player finished all ten Bellglass hand-ins for 752 copper. Ilven paid 1,250 XP and 40 copper for the first step of *One clear note* in the native client. In the server run Evin paid the remaining 1,500 XP and 110 copper at level 40.
- [x] After the fix in engine #91, Ilven’s active contract menu opened **Other business** and all four choices at the bell post. In the native client a Bellhook appeared in the bag, weight rose from 34 to 45 and the balance fell from 1,200 to 1,069 copper.

Issues #7, #8 and #9 closed on release 3 (`a606772e`). Their issue threads identify the fixes and the paired TST-041 and TST-042 receipts.

The maintainer's December 11 playtest takes priority over the A3 and A4 audit. At assets revision `2e6117b`, the twelve hosted zones had 115 spawn rows. All 60 ordinary monster rows placed one creature. Stillmere and Embercut offered one quest each. The Accord creation profile also pointed to Bellwater despite its Stillmere national home.

| Order | Work | Completion evidence |
| --- | --- | --- |
| 1 | #8 Populate the six shared hunting grounds and the existing Embercut encounter. Keep residents single. | 60 reachable camps now hold 243 monsters. Bellwater has 32, Sedge 47, Chalkbank 43, Fen 40, Copper 40, Terrace 36 and Embercut 5. The hosted-zone check resolves every kill marker and verifies that a pack can satisfy its objective in one visit. |
| 2 | #9 Close exposed edges on every zone at its current scale. | Bellwater now has a 15 m outer band, inward-facing player and arrival walls, a wooded ridge and a saddle above the west approach. A second three-skipper camp beside the fork raises the Bellwater count to 35 and gives new arrivals melee practice before the ranged moths. Fighting space extends past each camp’s placement area. The opening 30 m has 2 m of clearance from every solid roaming camp. The low reed skippers and flying waxwing moths remain targetable while travellers can pass through them. A roadside skipper’s fighting space includes the verge. Its resurveyed charts and 396 edge sight lines are checked. The nine other outdoor scenes have their own closed bands and terrain crests. Measure and Court share one geographical scene and walk grid. Fourteen stone retaining sections enclose their 48 × 33 m field. |
| 3 | #8/#9 Enlarge Embercut and give the Dominion a level 1–10 canyon campaign. | Embercut now covers 1,152 × 1,152 m. Twelve linked contracts follow the water convoy to Chalkbank, with three side contracts, four named givers and five regional wildlife looks. The campaign rehearsal reaches level 10 with 1,285 XP even when every collection drop succeeds immediately. |
| 4 | #8/#9 Enlarge Stillmere and give the Accord a distinct level 1–10 lake campaign. | Accord creation now enters Stillmere. Its 1,152 × 1,152 m lake district has two upper pools, ferry stations, five regional wildlife looks, 12 linked survey contracts and three side quests. The last hand-in is on the shared Chalkbank wharf. Stock-viewer review caught two flooded outstations. Both upper lakes now have a pile landing at the water, a canvas shelter and stores on the dry side of the road, and mixed shoreline woods between the fishing clearings. |
| 5 | #9 Enlarge the shared hunting zones individually. | Bellwater, Sedge, Chalkbank, Lantern Fen and Copper Sluices each cover 1,024 × 1,024 m. Siltglass Terrace covers 1,152 × 1,152 m. Each district has a surveyed onward road and return landing, camps and field hand-ins along the route, and a local chart in the expanded coordinates. |
| 6 | Audit the shipped package against the A1–A4 brief and roadmap. | The audit below records the remaining A3 and A4 work. |

Each content commit requires a package build and both TST-041 and TST-042 on the same release and engine revision.

## Brief and roadmap audit

Audit of the shipping package after the six shared-zone surveys against §4 of `specs/1C-content-brief.md` and the asset milestones in `specs/01-roadmap.md`, spec revision `d363344`, with the promotion, nursery and battlefield decisions from `97acd787`. The checkboxes follow the player through character selection, the field HUD and the later services.

## Conditional controls in the native playtest

The log for Embercut release `feb4b2f3` reported six unresolved window roles. The live class commission and event notices appear in the work list. Q-1763, spec revision `fcf585a`, settles the four conditional roles below.

| Window | Launch profile key | Player experience |
| --- | --- | --- |
| `resurrection` | Items have no `use_dead` flag. | HUD-173’s ordinary prompt returns the player to town or the bind point. |
| `map_vote` | `ruler.map_vote` is unset. | The Weir and Lower Spillway open on their authored schedules with their own objectives. |
| `catapult` | `wkc.catapult.forms` is empty. | Players keep their own combat form during the siege. |
| `cloak_palette` | `clans.cloak_palette` lists four colours. | The four dye swatches are available directly in the cloak shop. |

## Work list

- [x] A3 · Each nation has its own history on the selection screen and a separate creation prompt in `strings/en/nation`.
- [x] A3 · All eight creation choices resolve ancestry help in `tables/races` and `strings/en/race`. Both genders share the description of their people and homeland.
- [x] A3 · The four class buttons explain their starter equipment, signature skills and favoured attribute through `tables/classes` and `strings/en/class`.
- [x] A3 · Both selection scenes bind waiting, in-view and chosen to separate clips. All eight characters resolve the two loops and the one-shot salute.
- [x] A3 · The client `ui` profile part publishes the 14 HUD restore entries, including target, party and familiar conditions. The HUD check reads the shipping file.
- [x] A4 · All 12 hosted zones resolve HUD-151 charts. The two match courts share a terrain-aligned chart showing their playable shelf and national starts. See `tables/zones` and `ui/terrace/match-court.png`.
- [x] A4 / M9 · Sen Orrel at the Chalkbank scales issues four voluntary level-12 commissions after class-specific trials. Each retains its two inherited pages and gains a two-skill discipline (Q-1754).
- [x] A4 / M10 · Anet Moss offers attribute retraining alongside skill retraining. Menu 204, the shared quote and its nine attribute-reset outcomes have English text.
- [x] A4 / M10 · The Sedge crew clerk offers both homeward passages with destination names and eligibility notices. The routes reuse the national arch destinations and restrictions in `zones/sedge.cszsrv`.
- [x] A4 / M10 · All eight crew rows display a member’s level beside their name and their class emblem beside their health. Each commission keeps the emblem of its base class. See `profile/ui/quests_party.toml` and `ui/layouts/party.cslayout` (NQP-060).
- [x] A4 / M12 · The shipping clan profile binds the First Seal artwork to ruler title 1. The HUD check resolves the title from the war profile and verifies its transparent nameplate texture.
- [x] A4 / M13 · Nim Tallow sells copper name tags and accepts a stowed harness, one tag and the new name at the reed nursery. The confirmed rename keeps the existing familiar record.
- [x] A4 / M13 · Nim’s blue tide stone transforms a stowed level-four Wick Otter into a Tidecrest. Its new harness summons the crested familiar, retains its record and still accepts a name tag.

- [x] A4 / M10–M11 · Bellwater’s opening quest and both nations’ first and final charter contracts appear on the field strip. Clan notices use the company seal. Both styles open the scrollable `event_content` panel and restore active notices with the HUD (WKC-050–052).

- [x] T-ART-02 can verify independent generators concurrently. Each runs in its own temporary tree and must reproduce every declared output byte for byte.

## Package coverage at audit

| Milestone | Shipping evidence |
| --- | --- |
| A1 / M1 | The Lunar human woman has six parts, three armour sets and the base clips. The two weapon plugs, five roadside props and 13 base terrain kinds meet the A1 counts. See `package/chr/human_f`, `item`, `obj` and `terrain`. |
| A2 / M2–M3 | Bellwater Reach joins the village, road, wood edge, ruined watchtower and cave. Its 13 ground kinds use transition tiles. Weather, four ambient beds and two original scores ship with the scene. See `package/zones/reach.zone.toml`, `terrain`, `environment`, `sound` and `music`. |
| A3 / M4–M7 | Two nations, eight bodies, four classes and 32 equipped starts. Six resident roles and eight starter creature species have skinned looks and action bindings. Eight starter skills have 19 effect stages. All 263 items and 60 skills have icon bindings. The registry has 156 windows and the sound table has 266 rows. See `package/tables`, `profile/ui/windows.toml` and `profile/entities`. |
| A4 / M8–M10 | The six levelling bands reach level 30. There are 48 learnable class skills, 98 contracts with 139 steps, 13 shops, 179 offers and 21 service recipes. The party board and town return have shipping profile files. See `package/tables`, `profile/quests_party.toml` and `profile/world/helper.toml`. |
| A4 / M11–M13 | Five clan tiers, eight duties, six priced cloaks, three wars, 20 objectives and three waves ship. The ferry has a familiar, a guard, two stall styles, four mall offers, three fortune cards and sealed-character services. See `package/profile`, `package/tables` and `exit/README.md`. |

Run `tools/check` for budgets, generator replay and package joins. The server's TST-041 and the client's six-step TST-042 use the same release and engine revision. Per-candidate digests and logs are posted on crescentsiege/assets#3. The M8–M13 multiplayer exit scenarios listed in `exit/README.md` have separate acceptance criteria.
