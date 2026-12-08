# Crescent milestone exit sessions

From the assets checkout, source the matching file with automatic export enabled. Set the release variable to the server-readable store on the test host. Each file provides scenario inputs and expected results.

```sh
set -a
. ./exit/T-SKS-16.env
set +a
export CS_M9_EXIT_RELEASE=/path/to/composed/store
```

Use independent disposable worlds and fresh, ordinary characters. Only the helper has GM level 3. XYZ triples are world metres, XZ pairs are horizontal coordinates. All IDs are decimal. Reset the realm, character state, clock and RNG before repeating a seeded run. Run `python3 tools/check_exit_scenarios.py` to check the references against the package.

## T-SKS-16 · Bellwater Reach

A and B are friendly, nation 1, level 2. Anet Moss (204) offers skill retraining. Reed Skipper (301) is the weak target on open ground east of the well. Keep B close to A for the friendly casts. Spawn a fresh skipper when one dies. Change A's class with the helper, equip the listed class weapon, set free points with `skillpoints`, and let A spend the indicated points on the page. Start each page from zero. The largest individual cost is 12 MP. Even with zero spirit or gear power, a level-2 Crescent character has 30 MP. Recover between casts. No fixture skill costs an item.

| Check | Cast | Timing and target |
|---|---|---|
| Instant hit and cooldown | 802 Rim Strike | Target the skipper in melee. The immediate retry must fail. |
| Timed and range refusal | 805 Glasswake | 6 MP, 0.48 s, cooldown 2.8 s. Retry after cooldown at 16 m for the range refusal. |
| Area | 806 Cinder Ring | Place the centre under the skipper. Radius 2.1 m, 7 MP. |
| Friendly visible buff | 808 Quiet Ward | Centre it at B's feet. Check both status messages on application and expiry at 4.5 s. |
| Debuff and damage over time | 904 Split Pin, 911 Wickfire | The defence reduction follows a successful hit. Wickfire ticks three times over six seconds. |
| Heal, cure, revive | 807 Hearth Mend, 914 Clear Water, 916 Recall Chime | Wound B before the heal. Apply a curable negative status to B before the cure. Have the helper kill B before the revive. |

Cover the other lowest eligible kinds in the env, including self-status 801 and taunt 902. Compare cost, fire tick and effect output against the shipped rows and rules. Spawn the three AI cases separately. Provoke the moth at 6–8 m. Keep the drake in melee for up to 25 eligible strikes (25% chance each). For the healer case, wound the drake below 90%, keep the unwounded vixen within 6 m, and leave it a standing or fighting interval. Compare both runs' message streams.

## T-NQS-18 · Sedge Ferry

Start both characters at level 6. Invite B, accept both independent quests at Mara Senn (207), then summon two template 331 wallow boars beside the party. Only A deals damage. Both must stay alive within 24 m of each kill. Each gets 10 XP per boar. Give each character three reed spurs (410). The crew clerk (217) offers **Show me the contracts** for quest 16. The quay keeper (214) offers **Quests** for quest 17. Each character finishes with one completion per quest, three spurs consumed, 35 quest copper and 130 XP gained (20 + 56 + 54). Roll any ordinary corpse money separately. Tip 202 fires once on quest 16 completion. At 217 choose **Tell me about the drowned weir**. Only the speaker receives scene 21.

At the same clerk choose **Where can I find a crew?** and **Open the crew register**. Register the seeker message in the fixture, refresh, then withdraw. Have a party leader post the second message and query from a traveller in the same nation. For the field check, travel to zone 3, open map page 2 and leave a kind-0 note. The shipped town point returns the traveller to the ferry landing. The native board uses twelve rows per page. The shared recruitment profile supplies four wanted-class groups and six five-level bands. Relog and reopen the Weir page to verify the note.

The separate story route uses quests 1 → 2 → 3 → 4. Speak to Dain (205), Corren (202) and Dain again in Bellwater for 7 copper and 12 XP. Deliver two reed spurs from Dain to Mara for 10 copper. Kill three Slateback Boars (304) for 14 copper. Bring Mara one Warden Shard (416) for 28 XP and the drowned-weir scene. This route can run after the two independent quests.

## T-CSS-20 · Sedge charter hall

The two-player test reads [m11-exit.env](m11-exit.env). Source it with shell export enabled and set `CS_M11_EXIT_RELEASE` to the composed store. Its starting anchor is charter clerk 210 at Sedge Ferry. Menu choice 0 creates the clan. One reed spur (410) fits a single bag slot for the mail test. The packaged scenario uses 144 starting national points and a five-copper letter. The engine harness calculates the actual fee and donation. The separate designer rehearsal below uses fixed amounts.

Use two level-5 Accord characters. Add each other as friends, exchange a private whisper in each direction, and confirm the recipient and sender acknowledgements. At clerk 210, A starts with 32 copper, creates a clan for 24 and invites B. Check duties 1 and 2. Give B 144 national points. B donates 1, leaving 143 personal points, 144 monthly and 1 clan point. At tier 1 donation is available. Have the helper set tier 2 immediately before uploading the 32 × 32 RGBA symbol, since the normal promotion threshold is 120 clan points. The symbol fee is zero.

Give A one tradable reed spur. Send B that spur and 5 copper, charging 2 postage. A ends with 1 copper. B reads and takes once, gaining exactly 5 copper and the spur. Verify the item logs and social tags. A creates a passworded room, B enters, both speak, B leaves. Advance the test clock past 900 seconds so each of rankings 1–3 computes naturally. Check ranks, timestamps, marks and recomputed clan tier on both clients.

## T-WAR-13 · Durable writes and limits

Source `exit/T-WAR-13.env` against the ordinary release and use the server test clock and T-ARCH-07 delayed-write harness. Hold each modifying write, verify that its success reply waits for acknowledgement, release it, then reload and check the WAR-130 state (including the single debit for repeat siege applications). Use separate eligible senators, voters and report authorities. Use fresh rooms and named travellers for limit cases. For bounded text use ASCII byte counts and a multibyte boundary case, testing the limit and one over. For stakes test the maximum, the next step and a nonmultiple. For list sizes use the WAR-131 wire limits alongside the supplied profile limits. The harness owns the per-class limiter and drop counter. Report, Question and LobbyChat are chat-class exceptions.

## T-WAR-14 · Scripted two-team drill

Source `exit/T-WAR-14.env`. Materialize the standalone test package into a new directory with `python3 tools/war_drill_package.py out/war-14-input`. Run `cs-pack build out/war-14-input --out out` and compose a **test channel** with `--package crescent.war-drill@0.1.0`. PKG-044 requires one complete profile per release. Point the test realm at that channel. Its scripted reward rules and extra objectives are exclusive to this drill.

Host 3, 9 and 10. Seed 24 ordinary level-20 characters per nation with 100 national points each so the first five-point debit is measurable. Make two clans of two, one per nation, give each one clan point and compute national clan ranking 1. Open war 1 for ten minutes, enter 12 per nation, verify the other 12 per nation receive `full`, then assign the chiefs. After arrival protection expires, run the same ordered kills, captures and flag interaction twice with fresh databases and the specified clock and seed. Destroy both opposing keepers last. Check timer slot 0, notices, winners’ 1,000 copper (including online winners outside the combat space), the four minimap marks, home placement, persisted result, tick timings and repeatability against T-WAR-14.

## T-WAR-16 · Siltglass Weir

Use four level-20 characters per nation (the war admits level 6, voting starts at 20). Host zones 1–4 and 9–10 for the nation and siege drill. Also host zone 8 for the same-nation company challenge. Two tier-three chiefs muster in areas 821 and 822, with spectators in area 823. Create one ranked clan per nation with at least two members and a chief. Seed each clan with 1 clan point before computing ranking 1 (minimum score 1). War 1 appoints one chief per nation to external duty 4. Timer kind 1 counts down in slot 0. Give the challenger 80 copper for registration and fund the shoppers independently. Open war 1 for ten minutes and assign commanders. Enter at the west/east musters, wait eight seconds, then arrange four distinct opposing pairs, with two killers in one party. No repeat pairs or level gaps. Keep all participants present for at least 180 seconds before closing. Check counts, awards from the packaged rules, restoring chief duties, banishment into the two home areas, and replay with the same seed. Monument indices 0, 5 and 6 identify Crown, Reedcut and Kiln. A victory pennon is conditional on the winner's existing holdings.

Set a test election and the castle registration window in the server configuration, using realm time. For example:

```toml
[war]
election = { every = "weeks:1", day = 3, time = "12:00" }
[war.siege.1]
register_from = { day = 3, time = "08:00" }
register_until = { day = 3, time = "09:00" }
start = { day = 3, time = "10:00" }
```

Exercise nomination, plan and vote at bailiff 212 (repeat vote refused). Issue a royal order as the elected ruler. Visit the national heralds for treasury operations (253 at Stillmere, 256 at Embercut). Buy at Pella's shop 1 in Bellwater or shop 3 at the Sedge quay. Check the national treasury and fund split. Register through the Weir bailiff, open war 2 and destroy the clan-held monument at index 0. For castle administration and a taxed purchase in town 0 use the bailiff's **Administer the castle** submenu in zone 3. Query his standings board after close. The two new sections are 4 and 5. Host zones 11 and 12. End all parties before two same-nation characters challenge at the Spillway tender. Check their return to the saved positions with full HP after one falls in zone 11. For the optional stadium booking, use tender 213’s court choice in zone 4. Open cooperative war 3 separately, sign up before second 20, and clear the waves at seconds 30, 60 and 95 from opening.

## Engine dependencies

| Step | Package or server status |
|---|---|
| M9–M12 | Fixture validation checks the actual packaged inputs. Run the multiplayer scenarios to check runtime behaviour. A successful release load alone does not exercise cast, quest, social or war transactions. |
| M10 town return | The API 1.20 server helper ships the cross-zone return from the Weir to the ferry landing in [profile/world/helper.toml](../package/profile/world/helper.toml). |
| M10 recruitment | Menu 217 and Sedge dispatch 2216 ship. The clerk keeps the co-op storytelling and hand-in choices. |
| M12 result board | The two client sections ship in `tables/board_sections`. The packaged WAR-075 `board.sections` rows bind them to `war_heroes:1` and `war_kills:1`. |

## M13 · three independent Sedge Ferry sessions

Source one M13 env per fresh shell. All three use `CS_M13_EXIT_RELEASE`. Set the seed before the first login, and restore the initial database, clock and RNG for the repeat. Start with empty bags except for the listed grants, finish arrival protection before casting, and address runtime entities and item instances by their returned IDs and serials. The two trading accounts are ordinary players of the same nation. Only the separate helper uses GM commands.

| Exit | Setup, actions and expected results |
|---|---|
| [T-BLS-09](T-BLS-09.env) | An Accord seller in Sedge Ferry (2) posts a reed spur (410) for 12 copper. A buyer in Bellwater Green (1) completes the remote trade. Both start at the runner’s zone anchors. |
| [T-FMS-12](T-FMS-12.env) | At Nim Tallow, give A the egg and two copper. Choose service 2, put the egg in role 0 and hatch it as Reedwake. The recipe needs no material and always succeeds. Expect the level-1 record at 8,300 satiety before the service result. Equip the new harness serial in worn slot 8 and cast 970. Set satiety to 50% with the helper, then feed one pouch from A’s bag before the next decay tick. Expect vitals before the feed result and 6,750 satiety. Move pannier 703 to companion area 3 place 0. Enable the stackable loot filter with minimum value 0 and select loot. Spawn boar 331 on clear ground nearby and let A kill it alone, within leash, until it drops a reed spur. Each kill gives the owner 20 XP and the otter 2. Check pickup within 2 m, inventory deltas, bundle money and progress. Cast 971, summon the Sillback with 972, cycle hold → guard → watch → hold, explicitly attack a fresh boar, then dismiss within 60 s. Check the ordered summon and dismissal messages, stance replies, target and expiry. No skill consumes an item. |
| [T-MCS-09](T-MCS-09.env) | Give A five reed spurs, B 200 copper and neither account any points. At the two indicated positions A opens a stall and lists three spurs at 100 copper each. Record B’s four-place sign and A’s locked serial. B browses and buys two, receives a new serial, then leaves. A receives 200 copper and the sold notice. One spur stays listed until A closes, leaving A with three spurs overall and B with two and zero copper. Check the closing sign, unlocked places and item log. Grant B’s account nine mall points, buy the first offer at its shown price, and close. Expect one pennant in the bag, a zero balance, zero purchases left and one mall buy log. Check message order against MSG-086. The optional Dominion repeat uses style 1. Both ordinary merchants show a board; a GM merchant is filtered by the client. |
| [T-IXS-09](T-IXS-09.env) | Create A and A2 on account 1, B on account 2, all Dominion. Keep A2 offline, clanless, without office or party. Give A2 the listed copper and reed spurs and record its ID, slot and inventory serials before logout. Leave B’s second slot empty. Near the pilot, A casts 974 and chooses row 1. Expect 975’s messages before the success and B’s view of A in form 1. Draw pick 0, accept, verify the weighted card’s own reward before success, and check same-day reopening is refused with `items.fortune.used`. Advance past UTC midnight and reopen successfully. Close the session. At the factor, grant A one blank seal. Request candidates and seal A2 with a fresh test code. A cannot select itself. Record the new bound serial, check the inventory/record/success order and that A2 left account 1’s list. Trade that serial to B, list release candidates, and unseal into B’s empty slot. Check record removal, then enter A2 on account 2 and compare character ID, level, copper and carried serials. |

Crescent ships all tables and settings these scenarios need, including both companion kinds, the supply predicate, both counter styles, four offers with bag delivery, three daily fortune picks with rewards, both national previews and native character seals. The familiar window offset and stance labels ship in the client companion profile. The six-row sale board is enabled. Source the matching fixture as described in the engine’s `docs/tools/m13-exit-test.md`.
