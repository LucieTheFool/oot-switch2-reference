# What to check in the game, most useful first

[Machine-readable](../data/verification-delta.json) · build 1.1.1 (E0F3CCFA…) · a plan: nothing here was seen in the running game.

**27 checks in 8 sittings. Start with sitting 1: five checks, 45 minutes, on a finished file, on any port.** Stop after any check; each one counts by itself.

| Sitting | Checks | Minutes | You need |
|---|---|---:|---|
| 1. The five that matter most | V01 to V05 | 45 | a finished file |
| 2. Clock and dungeon openings | V06 to V10 | 43 | a finished file |
| 3. Damage, counters, amiibo | V11 to V15 | 32 | a finished file |
| 4. Three bosses (low priority) | V16 to V18 | 26 | a finished file |
| 5. Unfinished file | V19 to V22 | 26 | a file from the middle of the game |
| 6. New game | V23 to V25 | 22 | a new game; the play between the checks is not counted |
| 7. Longshot only | V26 | 15 | a finished file, with help from someone who can run scripts |
| 8. Last: changes the game | V27 | 20 | a copy you can lose; only together with runbook step 7 |

Minutes are estimated from the steps; nobody has timed them. Order: first what changes a tracker's result or a player's safety, then what settles many records, last curiosities.

## Before you start (once)

1. Copy your whole save folder somewhere safe. Use a slot you do not mind changing.
2. Open PowerShell in this repository's folder and say where the saves are and where the copies go (outside the repository):

```
$env:CHECK_FROM = "<your game folder>\profile"
$env:CHECK_TO = "<a folder for this session>"
```

   Rekarina: the `profile` folder. Hookshot and Longshot: the `save` folder in the game folder.
3. Copy [ingame-results-template.json](../data/ingame-results-template.json) into the session folder. Your answers go there.

## How every check works

Save in the game, then copy that save under a name. `take v01-a` in the steps means:

```
python tools/check_saves.py take v01-a
```

It takes the newest save, prints which one, and warns if it is old. Afterwards compare; a `*` marks what changed:

```
python tools/check_saves.py show V01 v01-a v01-b
```

Do only what the step says between two saves. This only reads saves, so it does not depend on the port's version. The live memory reader is not needed: its layout was confirmed on Rekarina 1.2.1 only.

**To report a check:** in your copy of the template, find its id under `checks`. Set `status` (done, skipped, failed) and `verdict` (confirmed, refuted, inconclusive), write what you saw in `seen`, and paste the `show` output into `values`. Say which port and version. Share that file, not the saves.

What is already known about each check is in the data file (`knownSoFar`).

## Sitting 1: The five that matter most (45 min)

You need a finished file.

### V01 Trap chest next to an ordinary chest (8 min)

**Does an opened trap chest stay open, and does it look different from an ordinary one after a reload?** Decides whether a tracker may count the six trap chests, and which saved value means "opened".

*finished file · any port · bring: the gloves that lift the heavy block*

1. Go to the Gerudo Training Ground, to the room behind the heavy block with the row of chests. Save there: `take v01-a`.
2. Look at every chest: open, closed or missing. Write it down. The trap stands in the same room as ordinary chests and looks like one.
3. If one is closed, open it at good health; a trap may freeze or hurt you. Write down what it does and whether it gives anything. Save: `take v01-b`.
4. Leave the dungeon, come back and look. Then load the save, come back and look again. Try to open it once more. Save: `take v01-c`.
5. If none is closed here, do steps 1 to 4 in Ganon's Castle, Light Trial, first room: three of the six chests in the ring are traps.

- **If we are right:** An opened trap stays open after leaving and after loading, and cannot be opened again. `trap: opened` turns true and stays; `trap: id` stays false. The saved room is 10 (Light Trial: 12).
- **If we are wrong:** The trap is closed again, or its value goes back to false: then a trap is no one-time check. `trap: id` turns true by opening alone: then our two values are swapped.
- **Settles:** data/chest-evidence.json: six traps; data/location-checks.json: traps; data/open-questions.json: chest-open. Read more: [chest-evidence](chest-evidence.md) · [location-checks](location-checks.md) · replaces or adds to runbook step S5e

### V02 What brings pots and enemies back (14 min)

**Which of these brings back a broken pot (reset value 88) and a beaten enemy (280): the door, loading, a warp, dying?** One rule for 2,444 refilling objects and 1,911 enemies. A tracker must not count anything that comes back.

*finished file · any port*

1. Go to the Spirit Temple entrance hall. Four pots along the walls attack you (Flying Pots), others are ordinary. Break one of each and remember where they stood. Save: `take v02-broken`.
2. **Door:** walk out to the desert and straight back in. Which of the two is back? Save: `take v02-door`.
3. **Load:** break one of each again, save, go to the title screen, load. Come back and look. Save: `take v02-load`.
4. **Warp:** break one of each again, play a warp song, return on foot. Look. Save: `take v02-warp`.
5. **Death:** empty your fairy bottles. Break one of each again, let yourself be beaten, choose to continue, come back and look. Save: `take v02-death`.

- **If we are right:** The Flying Pot is back after the door. The ordinary pot is still broken after the door. The setting's name says "no item warp", so a warp may leave the enemy beaten. Load and death are open: any answer is new. Each Flying Pot raises its own counter by 1 and Monster's Bane by 0. The saved room is 0.
- **If we are wrong:** The Flying Pot stays gone after the door: then 280 is not cleared by an area change. The ordinary pot is back after one door: then 88 behaves like 280 here.
- **Settles:** docs/reset-types.md: 88, 280; data/enemy-spawns.json: reset settings; data/scene-objects.json: SupplyObject; data/medal-evidence.json: Flying Pot. Read more: [reset-types](reset-types.md) · [enemy-spawns](enemy-spawns.md) · [scene-objects](scene-objects.md)

### V03 Shop: new day and shield price (8 min)

**Is the sold count cleared on a new day, and does the child Market sell the Hylian Shield for 60?** Settles 104 sold counters and the only price in the game that depends on the story.

*finished file · any port*

1. Be a child. Go to the Bazaar in the Market. Read the Hylian Shield's price; do not buy it.
2. Throw one Deku Nut so you have room, then buy the 20-rupee nuts once. Save: `take v03-bought`.
3. Walk to Hyrule Field. Save: `take v03-field`.
4. Play the Sun's Song until it is morning again (twice from daytime). Save: `take v03-morning`.
5. Later, when you pass the Kakariko Bazaar as an adult, read the shield's price there.

- **If we are right:** Shield: 60 in the child Market, 80 in Kakariko. `nuts sold today` goes up by 1, stays in the field, and is 0 in the morning.
- **If we are wrong:** The count survives the night: then stock does not return on a new day. It is already 0 in the field: then leaving clears it, not the day. The shield costs 80 although the guard's value is true.
- **Settles:** data/shop-stock.json: 104 counters, restock, one discount; docs/reset-types.md: bit 1. Read more: [shop-stock](shop-stock.md)

### V04 Disputed chests in three places (9 min)

**Are these real one-time chests: Kokiri Forest (purple rupee), Goron City (green rupee) and the two of Dampé's race?** They are part of why the fullest local save shows 176 of 184 chests. A tracker needs to know which to leave out.

*finished file · any port*

1. Save anywhere: `take v04-a`, then `show V04 v04-a`. It says which of the four are open in your file. Only visit closed ones.
2. **Kokiri Forest:** the chest high up, above the scrub near the Lost Woods bridge. Can you reach it? Open it.
3. **Goron City:** the chest linked to the sign (one list calls it the prize for cutting the sign wrongly). Can you make it appear and open it?
4. **Graveyard, adult:** run Dampé's race once. Which rupee chest appears, and is it open or closed? Run it again: same chest, new chest or none?
5. Save: `take v04-b`. Load it and look at the last chest you opened.

- **If we are right:** Kokiri and Goron City: you can open them once, the value turns true, and they are still open after loading. Dampé: only one of the two chests appears per race, depending on how you did.
- **If we are wrong:** A chest cannot be reached or made to appear: leave it out of the total. A chest gives its rupee again: it is a repeat prize, not a check.
- **Settles:** data/location-checks.json: chests-in-dispute (4 records). Read more: [location-checks](location-checks.md)

### V05 One battle in the Hall, and four statues (6 min)

**Does a single won battle raise the Hero of Historic Battles counter, and which Stalfos, Lizalfos and Dinolfos statues exist?** Three unnamed counters are left for two medals. The statues decide four rows of a tracker's Hall list.

*finished file · any port*

1. Photograph the Zelda Notes medal page. Go to the Hall of the Fallen Foes. Save: `take v05-a`.
2. Read the name plates: how many Stalfos, Lizalfos and Dinolfos statues are there, and what are they called?
3. Start one battle and give up. Save: `take v05-quit`.
4. Win the same battle once. Save: `take v05-win`. Photograph the medal page again.

- **If we are right:** Two Stalfos statues, one Lizalfos, one Dinolfos. Giving up changes nothing. After the win, Monster's Bane is 1 or more higher and at least one of the three counters is up by 1.
- **If we are wrong:** None of the three moves on a win: `0x9004BD5A` counts cleared courses, not battles. Giving up raises one: it counts battles started. No Dinolfos statue, or only one Stalfos: our list of 84 is wrong there.
- **Settles:** data/medal-evidence.json: Hero of Historic Battles, Hall Conqueror, statues; data/achievements.json: four Hall rows. Read more: [medal-evidence](medal-evidence.md) · replaces or adds to runbook step S5a

## Sitting 2: Clock and dungeon openings (43 min)

You need a finished file.

### V06 How fast the clock runs, and where it stops (14 min)

**How long is a game day, and does the clock run in menus, houses and dungeons?** Every hour in the tables (shops, people, fishing, races) becomes real minutes.

*finished file · any port*

1. Use a stopwatch. Stand in Hyrule Field in the morning. Save: `take v06-0`.
2. **Field:** touch nothing for 3 minutes. Save: `take v06-field`.
3. **Menu:** open the pause menu for 3 minutes. Close it and save: `take v06-menu`.
4. **House:** enter a house. Save: `take v06-in`. Wait 3 minutes, save: `take v06-house`.
5. **Dungeon:** enter any dungeon. Save: `take v06-door`. Wait 3 minutes, save: `take v06-dungeon`.

- **If we are right:** Field: about 6 game hours. The running clock was read live once, in the child Market: 12 real minutes a day. Clock and passed minutes grow by the same amount. Menu, house and dungeon: not known. Any clear answer settles it.
- **If we are wrong:** The clock does not match the light outside, or stands still in the field. Clock and passed minutes grow by different amounts.
- **Settles:** data/world-state.json: clock; docs/time-of-day.md: length of a day; data/open-questions.json: clock. Read more: [world-state](world-state.md) · [time-of-day](time-of-day.md) · replaces or adds to runbook step S4a

### V07 Shadow Temple: a way past the locks (9 min)

**Can you get from the early silver rupee room to the ship side without a locked door?** Decides whether six checks need no key or four.

*finished file · any port · bring: Hover Boots, Longshot*

1. Go to the room of the early silver rupee chest. Save: `take v07-a`.
2. Look for an opening, ledge or drop that is not a door. Follow it as far as it goes, without passing a locked door.
3. Save where you end: `take v07-b`. Try to come back the same way.
4. Note any item you needed (Hover Boots, Longshot).

- **If we are right:** The two community lists are right: there is no usable way, and the saved room never becomes 27 or 17.
- **If we are wrong:** You reach room 27 or 17: six checks can be done with fewer than 4 keys.
- **Settles:** data/dungeon-routes.json: Shadow Temple rooms 17, 20, 21, 27. Read more: [dungeon-routes](dungeon-routes.md)

### V08 Bottom of the Well: up from the basement (7 min)

**Can you climb from the basement with the map chest into the locked inner room with the Gold Skulltula?** Decides whether that Skulltula needs no key or two.

*finished file · any port*

1. Be a child. Go down to the basement with the map chest. Save: `take v08-a`.
2. Look for a hole, ladder or climbable wall up to the inner east room. Try it.
3. Save where you end: `take v08-b`.

- **If we are right:** No way up: the saved room stays 9.
- **If we are wrong:** You stand in room 4 without having used its door.
- **Settles:** data/dungeon-routes.json: Bottom of the Well room 4. Read more: [dungeon-routes](dungeon-routes.md)

### V09 Spirit Temple: statue room (10 min)

**Is the high opening in the big statue room usable, and who can reach the two switches there?** Decides the key count of six checks on which two community lists also disagree.

*finished file · any port*

1. As an adult, stand in the big statue room. Save: `take v09-a`.
2. Look for an opening high up towards the room with four Flying Pots. Can you get through, either way? Save where you end: `take v09-b`.
3. Find the floor switch and the hammer switch in the statue room. From which side can you walk to each, and with which item?
4. As a child, can you reach either switch? Look only; no save needed.

- **If we are right:** The opening is out of reach: the saved room stays 7. The hammer switch needs the hammer, so an adult.
- **If we are wrong:** You reach room 30 from room 7 without a door. A child can reach a switch that opens the adult side.
- **Settles:** data/dungeon-routes.json: Spirit Temple rooms 7, 29, 31, 33. Read more: [dungeon-routes](dungeon-routes.md)

### V10 Which value holds the dungeon room (3 min)

**Does the saved room number match the room you stood in?** If yes, a save alone tells the room, on every port and version.

*finished file · any port*

1. No extra play. Run `show V10` on the saves of V01, V02, V07, V08 and V09, plus one made outdoors.

- **If we are right:** Training Ground chest room 10, Light Trial 12, Spirit Temple entrance hall 0 and statue room 7, silver rupee room 6, Well basement 9, outdoors -1.
- **If we are wrong:** Any other number, or the room of the entrance each time.
- **Settles:** data/live-observations.json: DungeonRoom; data/open-questions.json: room-floor; data/scene-objects.json: room numbers. Read more: [live-observations](live-observations.md) · [rooms](rooms.md) · replaces or adds to runbook step S1

## Sitting 3: Damage, counters, amiibo (32 min)

You need a finished file.

### V11 Light arrow on a Stalfos (6 min)

**Does one light arrow destroy a Stalfos, while an ordinary arrow does 2 damage?** Checks how the game applies its 27 exception rules.

*finished file · any port · bring: Light Arrows, Master Sword*

1. Gerudo Training Ground, the room with the Stalfos (four in all). Hit one with a single light arrow while it is not guarding.
2. Shoot the next with ordinary arrows only. Count the arrows that hit until it falls.
3. Hit another with plain Master Sword swings only (no jump, no spin). Count the hits.
4. Do each twice if enough are left. No save needed.

- **If we are right:** Light arrow: gone in one hit (2 + 99 against 18 life). Ordinary arrows: 9 hits. Master Sword: 9 hits.
- **If we are wrong:** The light arrow needs more than one hit: "+99" is not an addition. 9 becomes another number: the damage code changes the result.
- **Settles:** data/combat-damage.json: rule "add" (light arrow rows), Stalfos life. Read more: [combat-damage](combat-damage.md)

### V12 How fractions of damage are rounded (6 min)

**Is 1.2 damage kept, rounded down or rounded up?** The same rule applies to every half or three-quarter hit, including those on Link.

*finished file · any port · bring: Slingshot*

1. Be a child in Hyrule Field by day. Find a Peahat.
2. Hit its root (the part under it, the only spot that counts) with the slingshot only. Count the hits until it falls.
3. Repeat with a second one.

- **If we are right:** 5 hits: fractions are kept. 6 hits: rounded down. 3 hits: rounded up. Each answer settles the question.
- **If we are wrong:** Any other number: the Peahat's own code decides, and this enemy cannot answer it.
- **Settles:** data/combat-damage.json: rounding, the x1.2 weak point. Read more: [combat-damage](combat-damage.md)

### V13 Scrubs and the Monster's Bane total (8 min)

**Do Deku Scrubs and Business Scrubs really not count for Monster's Bane?** A tracker that adds up the kill counters shows too much.

*finished file · any port*

1. Save: `take v13-a`.
2. As a child in the Deku Tree, beat one Deku Scrub and nothing else. Save: `take v13-deku`.
3. In the Lost Woods, beat one Business Scrub (hit it until it talks) and nothing else. Save: `take v13-business`.
4. Beat one ordinary Keese as a control. Save: `take v13-keese`.
5. No way back into the Deku Tree? Skip that part. The Flying Pot is answered by V02.

- **If we are right:** The scrub's own counter goes up by 1 each time and the total does not. The Keese raises the total by 1.
- **If we are wrong:** The total goes up with a scrub: the rule is something else.
- **Settles:** data/medal-evidence.json: what Monster's Bane leaves out. Read more: [medal-evidence](medal-evidence.md)

### V14 Amiibo: once per day (8 min)

**Is a Zelda figure refused the second time on the same date, and does a scan count for the amiibo medal?** Settles the daily limit and may find the medal's missing counter.

*finished file · any port · bring: one Zelda amiibo that is not a mask figure*

Whether Rekarina 2.0.11 can read a figure is not known here.

1. Only with your own figure and a port that can read it. Otherwise mark it skipped.
2. Photograph the medal page. Save: `take v14-a`. Scan once. Save: `take v14-scan`.
3. Scan the same figure again at once. What does the game say? Save: `take v14-again`.
4. Photograph the medal page. Run `python tools/save_diff.py` on v14-a and v14-scan and keep the output.
5. Next calendar day: scan once more.

- **If we are right:** First scan gives items, the second is refused, the next day works again.
- **If we are wrong:** The second scan works: that kind of figure has no daily limit.
- **Settles:** data/amiibo-rules.json: daily limit rows; data/medal-evidence.json: amiibo Enthusiast; data/open-questions.json: medal-amiibo. Read more: [amiibo-rules](amiibo-rules.md) · replaces or adds to runbook step S5c

### V15 Hearts at full health (4 min)

**Do hearts from grass turn into green rupees when Link is at full health?** Explains one blank condition in the drop tables.

*finished file · any port*

1. At full health, cut about 40 clumps of grass. Count hearts and green rupees.
2. Lose at least one heart, cut about 40 again and count.

- **If we are right:** No hearts at full health, some when hurt.
- **If we are wrong:** Hearts also drop at full health.
- **Settles:** data/loot-tables.json: replacement without a condition. Read more: [loot-tables](loot-tables.md)

## Sitting 4: Three bosses (low priority) (26 min)

You need a finished file.

### V16 Twinrova left alone (12 min)

**How long does Twinrova stay down if you never hit her?** Tells which of two readings of the stun times is right, for every boss.

*finished file · any port*

1. Fight Twinrova in the Boss Rush or the Hall. Record the screen.
2. Stun her and do not hit her. In the video, measure from the moment she is down until she gets up.
3. Repeat once. Then hit her once right away and measure again.

- **If we are right:** Never hit: 635 frames, about 10.6 seconds if a second has 60 frames.
- **If we are wrong:** About 6.4 seconds (385 frames): the later parts do not follow without a hit.
- **Settles:** data/boss-mechanics.json: stunRule. Read more: [boss-mechanics](boss-mechanics.md)

### V17 Phantom Ganon off his horse (7 min)

**Does he leave the horse after exactly three hits?** Confirms how the hit counter in his files starts.

*finished file · any port · bring: Bow*

1. Fight Phantom Ganon in the Boss Rush or the Hall. While he rides, count the arrows that hit.
2. Repeat with a slower pace.

- **If we are right:** Three hits, however long you wait between them.
- **If we are wrong:** Another number, or it depends on time or damage.
- **Settles:** data/boss-mechanics.json: Phantom Ganon. Read more: [boss-mechanics](boss-mechanics.md)

### V18 Dark Link's life (7 min)

**Does Dark Link have 12 life, or as much as you?** Says whether his table entry can be trusted.

*finished file · any port · bring: Master Sword*

1. Fight Dark Link in the Boss Rush or the Hall with all your hearts. Use plain Master Sword swings only.
2. Count the hits that land until he falls.
3. If you have a file with fewer hearts, repeat there.

- **If we are right:** 6 hits (2 damage each against 12 life), with any number of hearts.
- **If we are wrong:** Many more hits with 20 hearts than with few: his life follows yours.
- **Settles:** data/boss-mechanics.json: Dark Link. Read more: [boss-mechanics](boss-mechanics.md)

## Sitting 5: Unfinished file (26 min)

You need a file from the middle of the game.

### V19 A heart piece and its lifetime counter (4 min)

**Is `0x0E34C167` the number of heart pieces ever found?** A tracker could show the total without checking 36 places.

*unfinished file · any port*

1. Before a heart piece you do not have: save, `take v19-a`.
2. Take it and nothing else. Save: `take v19-b`.
3. On a finished file: save and `take v19-done`.

- **If we are right:** Up by 1 with the piece, also when the fourth piece makes a new heart. A finished file says 36.
- **If we are wrong:** It drops when four pieces become a heart, or counts something else as well.
- **Settles:** data/keys/other.json: 0x0E34C167; data/write-recipes.json: heart piece. Read more: [editing](editing.md)

### V20 Explorer and Traveler (7 min)

**Is `0x15EA6AA2` the percentage that Zelda Notes shows for Explorer?** A tracker could show both medals from the save alone.

*unfinished file · any port*

1. Photograph the medal page. Save: `take v20-a`.
2. Go to one place you have never entered. Save: `take v20-b`. Photograph the page.
3. Reveal more of the map there. Save: `take v20-c`. Photograph the page.

- **If we are right:** The number in the save equals the percentage on the page each time. Traveler goes up by 1 on arrival only.
- **If we are wrong:** Page and save differ, or the page changes only later.
- **Settles:** data/medal-evidence.json: Explorer; data/zelda-notes-medals.json: Traveler; data/open-questions.json: medal-explorer, medal-traveler. Read more: [medal-evidence](medal-evidence.md) · [zelda-notes-medals](zelda-notes-medals.md) · replaces or adds to runbook step S5b

### V21 All Hall statues at once (7 min)

**Is a statue open exactly when that enemy's counter is above 0?** Settles all 85 statue rules, including Stalfos, Lizalfos and Dinolfos.

*unfinished file · any port*

1. Visit the Hall in a file with closed statues. Save there: `take v21-a`. Run `hall v21-a`.
2. Compare its list of closed statues with what you see. Look at Stalfos, Lizalfos and Dinolfos first.
3. If Dinolfos is closed: beat one, visit the Hall again, save: `take v21-b`.

- **If we are right:** The tool's count equals the game's count, and its list equals what you see. One Dinolfos opens the Dinolfos statue.
- **If we are wrong:** Counts differ, or a statue in the list is open.
- **Settles:** data/medal-evidence.json: 85 statues; data/open-questions.json: hall-*. Read more: [medal-evidence](medal-evidence.md)

### V22 Small keys in the save (8 min)

**Which saved value counts the small keys of a dungeon?** No tracker can show held keys yet.

*unfinished file · any port*

1. In a dungeon with a key and a locked door left: save, `take v22-a`.
2. Take one small key and nothing else. Save: `take v22-key`.
3. Open one locked door. Save: `take v22-door`.
4. Run `python tools/save_diff.py` on each pair and keep both outputs.

- **If we are right:** One number goes up by 1 with the key and down by 1 at the door.
- **If we are wrong:** No number does both: the count is stored in a packed form.
- **Settles:** data/open-questions.json: small-keys; data/grant-and-warp-paths.json: dungeon items. Read more: [grant-and-warp-paths](grant-and-warp-paths.md)

## Sitting 6: New game (22 min)

You need a new game; the play between the checks is not counted.

### V23 The small stock in the first shop (10 min)

**Are the limited goods in Kokiri Forest back the next day, and can the Deku Shield be bought twice?** The only ordinary shelves with limited stock, and only before the Deku Tree.

*new game · any port · bring: about 80 rupees*

1. New game, before you speak to the Deku Tree. Buy the 20-rupee nuts and the stick. Look: sold out? Save: `take v23-a`.
2. Buy the Deku Shield. Is it still on the shelf?
3. Wait until the next morning (the clock runs at this point), or note that it does not move. Look again. Save: `take v23-b`.

- **If we are right:** Nuts and stick sell out and are back the next day.
- **If we are wrong:** They stay sold out, or never sell out.
- **Settles:** data/shop-stock.json: limited shelves, the shield without a stock value. Read more: [shop-stock](shop-stock.md)

### V24 The clock that waits at 06:00 (9 min)

**Does the clock stand at 06:00 until Kaepora has spoken in Hyrule Field, and at 15:00 until Impa's escort?** Without this a tracker's clock looks broken in a new file.

*new game · any port*

1. New game, after the Deku Tree. Enter Hyrule Field, but keep away from the owl. Save: `take v24-a`. Wait 2 minutes. Save: `take v24-b`.
2. Speak to the owl. Save: `take v24-owl`. Wait 2 minutes. Save: `take v24-c`.
3. Before you meet Zelda, wait in the field until the light stops changing. Save: `take v24-stop`.

- **If we are right:** a and b: 06:00. After the owl it moves (about 07:00 first). The stop is at 15:00.
- **If we are wrong:** The clock moves before the owl, or runs past 15:00.
- **Settles:** data/world-state.json: when the clock runs (rows 2 and 4); data/open-questions.json: clock. Read more: [world-state](world-state.md)

### V25 The shield before the gate opens (3 min)

**Is the Hylian Shield 80 in the child Market before the gate guard lets you pass?** The other half of V03.

*new game · any port*

1. New game, before you show the letter to the guard at Kakariko's mountain gate. Read the price in the Market Bazaar. Save: `take v25-a`.

- **If we are right:** 80, and the guard's value is false.
- **If we are wrong:** 60 already: the discount hangs on something else.
- **Settles:** data/shop-stock.json: one discount. Read more: [shop-stock](shop-stock.md)

## Sitting 7: Longshot only (15 min)

You need a finished file, with help from someone who can run scripts.

### V26 Longshot's live stream against a known room (15 min)

**Does the stream report the right map, position and room?** Then a live map can rely on it.

*finished file · **Longshot only** · needs someone who can run scripts*

Longshot 3.x only. From 4.0.0 the event is called `game`. Hookshot and Rekarina do not have this stream.

1. Start Longshot through its own `longshot_ctl.py launch`, subscribed to `oot` with the flag `0x9B529F63`. Write the stream to a file.
2. Stand still in the Spirit Temple entrance hall for 10 seconds. Walk to the next room and wait 10 seconds. Walk back.
3. Leave the temple. Open and close the pause menu. Talk to someone.
4. Run `python tools/telemetry.py` on the file.

- **If we are right:** Map `SpiritTemple`, room 0, then the next room's number, then 0 again, -1 outside. In the hall x is between about -15 and 15 and y near 100. Nothing is sent in the pause menu; `event` is true while talking.
- **If we are wrong:** The room lags behind the door, stays at the entrance, or the position is off.
- **Settles:** data/live-observations.json: DungeonRoom, position, event, loading; data/open-questions.json: room-floor. Read more: [live-observations](live-observations.md)

## Sitting 8: Last: changes the game (20 min)

You need a copy you can lose; only together with runbook step 7.

### V27 Four exits without a start position (20 min)

**What happens if you leave Jabu-Jabu's Belly or Hyrule Castle as an adult, or the Ice Cavern as a child?** A warp tool that allows these could strand a player.

*finished file · any port · needs someone who can run scripts*

1. Copy the whole save folder first. You cannot get there in normal play: this needs a warp tool, so it waits for runbook step 7.
2. Do not save in between. Warp to each place in the wrong age and use the exit: Jabu-Jabu's Belly (adult), Hyrule Castle (adult), both Ice Cavern exits (child).
3. Note for each: normal arrival, wrong place, falling, black screen or crash. Close the game without saving after each.

- **If we are right:** Not known. The destination has no start with the name the exit asks for.
- **If we are wrong:** A normal arrival: the game has a fallback, and the four warnings can go.
- **Settles:** data/world-transitions.json: start-missing (4 directions). Read more: [world-transitions](world-transitions.md)

## Questions that are not here

62 questions were collected from the docs, doubles removed; 32 are covered above. The rest are listed with a reason under `questions` in the data file: 10 need the program read instead of played, 3 a developer's tool, 3 stay in the [runbook](ingame-runbook.md), 3 are answered, 11 cost more time than they are worth now.

## Change this page

Edit the JSON, then run `python tools/build_verification_delta.py`. It writes this page and the `checks` part of the results template.
