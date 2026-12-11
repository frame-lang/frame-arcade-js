# CCA → JS port — PLAN / RESUME DOC

**Read first after any context reload.** Companion to ~/frame_port_handoff.md
(the now-complete 8-game arcade port, 8/8). This doc covers the CCA port.

## The task
Port the Godot **Colossal Cave Adventure** (`~/projects/frame-arcade/cca/`) to a
**full playable text adventure in JS**, living in `~/projects/frame-arcade-js/src/cca/`.
User-approved scope (AskUserQuestion): "Full playable, phased, in frame-arcade-js."
Godot is canonical; the JS FSMs must be **topology-identical** to the `.fgd`.

## Why this is big
CCA = a faithful 1977 Crowther/Woods re-implementation. ~28 game FSMs / ~6.7K lines
of Frame across 3 modules + a 140-room world model + a parser/driver + canon prose.
Does NOT fit the Phaser `GameDef` arcade model → it's a separate **text-terminal page**.

## Game modules (the .fgd to mirror), with system maps
- **puzzles.fgd** (1167 L, 10 sys): Lamp, Treasure(home_room,value,fragile), Item(home_room),
  EggsIncantation, CrystalBridge, Grate, RustyDoor, VendingMachine, Bottle, Plant.
- **npcs.fgd** (946 L, ~9 sys): Bird[main], Snake, Bear, Troll, Dwarf(seed), Dragon,
  Pirate(seed), Chance(seed).
- **cca.fgd** (4566 L, 10 sys): Player, DarknessGate, BackpackLimit, MagicWordTeleport,
  Endgame, Hint(threshold), ScoreLedger, PromptDispatcher, Adventure[main] (~3360 L — the
  orchestrator with all verb dispatch + cross-FSM choreography).
- aspects.fgd (521 L) = standalone AspectBus PROTOTYPE/demo (Conductor[main], Loud/Mute/Log).
  The REAL aspects (DarknessGate, MagicWordTeleport) live in cca.fgd. aspects.fgd is NOT
  needed for playability — mirror it last (optional bonus) or skip.

## Host layer to reimplement in TS (Phase 4-5)
- `godot/scripts/topology.gd`: ROOMS dict (140 rooms → {dir: dest}) + GATES dict
  (conditional motions: 8:down grate, 19:north snake, 117:over troll, 94:north rusty,
  17:over bridge, 25:climb plant_huge, 100:west plover_squeeze, ...). DATA → topology.ts.
- `godot/scripts/driver.gd`: UI + parser (verb+noun, synonyms, articles) + _intercept_*
  family (canon-order verb intercepts) + _handle_ui_verb (inventory/score/save/load/hint/
  quit/help/brief/verbose) + _dispatch_bumper (JUMP/SLIT/STREAM... via GATES) +
  _dispatch_to_fsm (fsm.do_command) + _run_per_turn_checks (lamp battery, endgame timer,
  hint observation, pirate threshold, death, render). → driver.ts + CcaTerminal UI.
- Canon prose: room descriptions + messages. Source: topology.gd ROOMS + canon/rooms.txt +
  canon/advent.dat message numbers. → canon.ts.

## PHASES (commit each)
1. **puzzles.frm** — mirror + topology diff empty + node smoke. [self-contained, do first]
2. **npcs.frm** — mirror + verify.
3. **cca.frm** — mirror (Adventure is the monster) + verify.
4. **topology.ts** (+ canon prose) ported from topology.gd.
5. **driver.ts** + **CcaTerminal** (DOM/text terminal; input + scroll log + .dot chart) → PLAYABLE.
6. polish: save/load, hints, endgame, dark pit-fall; JS smoke tests mirroring Godot tests.

## TRANSLATION RULES (.fgd → .frm) — same as the arcade port
- Header `@@[target("javascript")]`. Main system keeps `@@[main]`.
- DROP `@@[persist(...)] @@[save(...)] @@[load(...)]` and `: RefCounted` (topology-neutral;
  re-add save/load as JS-side serialization in Phase 6 if needed).
- Add `operations: current_state(): string { @@:(@@:system.state) }` to the MAIN system only.
- NO comments inside `@@system { ... }` (parser tokenizes them → errors). Comments only ABOVE @@system.
- Action bodies = JS, NO trailing semicolons: `this.` (not self.), `let x =`, `if (...) { } else if (...) { }`,
  `while (...) { }`. `@@:(expr)` tail-return; `@@:return(expr)` early-return (REQUIRED mid-handler).
- Vectors→{x,y}; gdscript `Array`→`list`; `.size()`→`.length`; `.append()`→`.push()`;
  `.remove_at(i)`→`.splice(i,1)`; `float(a)/float(b)`→`a / b`; `gdscript pass`/comment-only body → `{ }`.
- Parameterized: `@@system Foo(p: int = 0) {` domain `x: int = p`; construct `Foo._create(args)`.
- Preserve SYSTEM order and STATE order (first state = start state — matters for HSM, e.g. Boss).
- push/pop: `push$ -> $X` (single line) or `push$` then host then `-> $X` (fsm_sig treats both as ->X).

## VERIFICATION (per module, from ~/projects/frame-arcade-js)
```
framec -l javascript src/cca/<m>.frm > src/cca/<m>.machine.js   # exit 0, no stderr
framec -l graphviz   src/cca/<m>.frm > src/cca/<m>.dot
diff <(python3 ~/frame_fsm_sig.py ~/projects/frame-arcade/cca/frame/<m>.fgd) \
     <(python3 ~/frame_fsm_sig.py src/cca/<m>.frm)              # MUST be empty = IDENTICAL
python3 ~/frame_fsm_sig.py ... ; python3 /tmp/dead_iface.py ... # sanity
# node smoke: cp <m>.machine.js /tmp/x.mjs ; import & exercise vs Godot tests/test_cca_*.gd
npx tsc --noEmit   # after TS files land
npm run gen        # regenerates all (games + cca), must be clean
```
Tools: ~/frame_fsm_sig.py (topology signature), /tmp/dead_iface.py + /tmp/dead_actions.py (dead-code).

## REPO WIRING (done in setup)
- src/cca/ created. .gitignore: added src/cca/*.machine.js + *.dot. gen.sh: added src/cca/*.frm
  to the loop (+ `shopt -s nullglob`). CCA is NOT in src/games/index.ts GAMES (it's a text page,
  wired separately in Phase 5 — likely its own route/entry in main.ts or a CcaTerminal mount).

## CRITICAL FINDING (verified /tmp/test_import.frm) — cross-file linking WORKS for JS
framec's JS target PASSES THROUGH top-of-file `import { X } from "./y.machine.js"` lines
verbatim into the generated .machine.js, AND generates `X._create()` for a cross-file
`@@X()` domain composition. So the Godot RFC-0024 preload architecture (cca.fgd does
`const Bird = preload("res://scripts/npcs.gd")` etc.) maps to ES imports in the JS port.
=> Keep the 3-module split. cca.frm starts with (above the first @@system):
```
import { Bird, Snake, Bear, Troll, Dwarf, Dragon, Pirate, Chance } from "./npcs.machine.js"
import { Lamp, Treasure, Item, EggsIncantation, CrystalBridge, Grate, RustyDoor, VendingMachine, Bottle, Plant } from "./puzzles.machine.js"
import { AspectBus } from "./aspects.machine.js"
```
framec JS exports ALL systems (main + inner) from a module, so these named imports resolve.

## ASPECTS needed: Adventure composes `bus = @@AspectBus()` (cca.fgd:4143). AspectBus lives
in aspects.fgd (Godot: `const AspectBus = preload(".../aspects.gd").AspectBus`). So port
aspects.frm too (AspectBus + the Conductor/Loud/Mute/Log demo — 521 L, 5 sys) BEFORE cca.frm.

## cca.fgd system map (lines): Player 94, DarknessGate 283, BackpackLimit 366,
MagicWordTeleport 418, Endgame 531, Hint(threshold) 852, ScoreLedger 965,
PromptDispatcher 1057, Adventure[main] 1206-4566. Adventure domain composition starts ~4143
(bus/lamp/player/darkness/backpack/magic/score_ledger/bird/snake/bear/troll/dwarf1-5/endgame/
hints×6/dragon/pirate(99)/chance(1)/eggs_chant/crystal_bridge/grate/rusty_door/vending/bottle/
plant/15 treasures/~13 items). Adventure is the ~3360-line orchestrator (do_command verb
dispatch + cross-FSM choreography) — the largest single translation; may span context windows.

## STATUS
- Setup: DONE.
- Phase 1 (puzzles.frm): DONE — IDENTICAL, smoke 43/43, commit 66d9596.
- Phase 2 (npcs.frm): DONE — IDENTICAL, smoke 36/36, commit 15e71f0.
- Phase 2.5 (aspects.frm): DONE — IDENTICAL, smoke 11/11, commit eb8c520.
- Phase 3 (cca.frm): IN PROGRESS — delegated to a background subagent (full 10-system
  mirror incl. Adventure, with the 3 ES import lines at top). Gate: gen clean + topology
  diff vs cca.fgd empty. When it returns: review unsure spots, run a node smoke mirroring
  cca/tests/test_cca_*.gd (esp. do_command verb dispatch, take/drop, deposit→endgame), commit.
- Phase 4 (topology.ts): IN PROGRESS — delegated to a background subagent (port
  topology.gd's ROOMS[140] + GATES + helpers, exact data). Gate: tsc syntax-clean + 140 rooms +
  spot-checks. When it returns: tsc-check, spot-check rooms 1/3/8/19, commit.
### PHASE 5 DETAIL (driver.ts + UI) — driver.gd is 2738 lines; KEY INSIGHT: Adventure's
### do_command(verb,noun) already returns canon prose (verified: do_command("look") returned
### the room-1 description). So the FSM owns descriptions + verb results; the driver is mostly
### parse + movement-resolution + per-turn ticks + UI. driver.gd function map to mirror:
###   _parse(text) -> [verb, noun] (synonyms via _build_verb_synonyms_5, 5-char truncation _truncate5)
###   _process_input: order = _intercept_* family (17 fns, canon-order, first match wins) ->
###     _handle_ui_verb (inventory/score/save/load/hint/quit/help/brief/verbose) ->
###     _dispatch_bumper (JUMP/SLIT/STREAM... via topology GATES) -> movement (_handle_movement,
###     resolves dir->dest via ROOMS/GATES, gate guards via Adventure queries: troll_blocking()/
###     grate (is_locked?)/rusty/bridge/plant/snake/plover) -> else _dispatch_to_fsm =
###     a.do_command(verb,noun); print result -> _run_per_turn_checks (a.tick(); _step_dwarves;
###     _check_pirate_*; _check_lamp_warnings; _check_dwarf_axe; _check_player_death;
###     _check_endgame_phase_change; _maybe_print_room_after_move/_print_room).
###   Other: list_actions_here (2155-2404, big), _resolve_object_id, _format_inventory, save/load.
### Adventure exposes most needed queries (player_room, player_state, troll_blocking, bird_state,
### living_dwarves, attack_dwarf_in_room, etc. — see `sed -n '/@@\[main\]/,/machine:/p' cca.frm`).
### APPROACH: (5a) thin MINIMAL-playable driver first — parse + movement(ROOMS/GATES + gate guards)
### + do_command passthrough + per-turn a.tick()/lamp/death/endgame + _print_room; DOM terminal
### (input + scroll log + StateChart from src/visualizer.ts showing cca.dot). Commit = playable.
### (5b) then layer the 17 _intercept_* special-cases + dwarf/pirate stepping + dark pit-fall +
### hints (Phase 6). UI: NOT a Phaser GameDef — a separate page/route. Add a CCA entry in main.ts
### (or a dedicated index.html) mounting a CcaTerminal that holds Adventure._create()+topology.
- Phase 5 (driver.ts + text terminal UI): NEXT (the integration — needs cca.frm + topology.ts).
  Read cca/godot/scripts/driver.gd (parser, _intercept_* family, _handle_ui_verb, _dispatch_bumper
  via GATES, _dispatch_to_fsm = fsm.do_command, _run_per_turn_checks). Build driver.ts + a DOM
  text terminal (input + scroll log + the cca.dot state chart via the existing StateChart in
  src/visualizer.ts). Room prose: start from canon/rooms.txt (140 first-lines) → canon.ts; full
  long/short descriptions from canon/advent.dat is a polish item. Wire a CCA entry (NOT in
  src/games/index.ts GAMES — it's a text page; mount separately, e.g. its own route in main.ts).
- Phase 5a (minimal-playable driver + terminal UI): DONE — commit 45b275b. src/cca/driver.ts
  (parse + movement w/ gate-guards + do_command passthrough + per-turn tick/lamp/reprint),
  src/cca/cca-main.ts + cca.html (2nd Vite page: log + input + StateChart), vite.config multi-page,
  index.html link. Verified: tsc clean, vite build (both pages), node driver smoke. Playable at
  `npm run dev` -> /cca.html (move/look/take/drop/lamp/xyzzy/plugh/plover/score/help).
  driver smoke: /tmp/cca_driver_smoke.ts (esbuild-bundle then node). Driver exposes room()/
  score()/currentState() accessors for the UI/tests.
### PHASE 6 PROGRESS (all in driver.ts, JS-only commits):
###   6b DONE (4aae278): INVENTORY (_format_inventory port w/ ID constants) + death/revive
###     (driver owns a PromptDispatcher; drop-at-death iterates item/treasure subs; YES->revive,
###     NO->permadeath; closing-death ends game). deadEnd flag.
###   6c DONE (4fc328e): the self-contained _intercept_* chain (attack bird/bear, take bear/knife,
###     unlock chain, break mirror, bridge-cross collapse, enter stream, take scenery, throw axe
###     dragon/troll/bear catches, plover-emerald, calm, eat, feed). Wired in canon order in
###     processInput (enter-stream/bridge-cross before directions; rest after).
### REMAINING (biggest first):
###   - DWARF/PIRATE per-turn stepping (driver.gd _step_dwarves 765-818, _candidate_exits 819-824,
###     _dwarf_state 831-837; FSM methods: dwarf_room_of/dwarf_is_seen/dwarf_pick_destination/
###     dwarf_step_to/dwarf_prev_room_of/dwarf_snap_to_player/dwarf_unsee, pirate_* equivalents,
###     dwarf1..5.get_state(); FORCED_ROOMS=[16,22,26,32,40,59,79,89,90,113],
###     FORBIDDEN_PIRATE_ROOMS=[101,117,122]) + wake trigger (grep driver.gd for wake_dwarves) +
###     axe-throw ladder (_check_dwarf_axe 1893-1960: dwarf_count_in_room/dwarf_attack_count/
###     dwarf_hit_count) + _check_player_death integration (dwarf hits can kill). fsm.tick()
###     resolves the attack (resolve_dwarf_attack). dwarf_at_room blocks moves (1827-1842).
###   - dark-pit hazard (_check_dark_pit_hazard 1798-1826) — DarknessGate warned_room + Chance 35%.
###   - _intercept_scenery_read (1357-1442) — long read/examine table, room-gated.
###   - other modal prompts: QUIT/SUSPEND/oyster/hint (driver.gd _process_input 538-621 +
###     _handle_ui_verb 868-1116 + _check_hint_prompts 844-867). save/load (Adventure has no JS
###     @@persist — serialize a JS snapshot of sub-system get_state()s, or add a save API).
###   - bumper-chain gates (_dispatch_bumper 703-712 + _try_bumper_rule 1658-1766; multi-rule
###     GATES arrays w/ pct probability via Chance).
###   - BACK/RETREAT, brief mode, find/say/rub/map/cave/hours easter eggs.
###   - CORRECTNESS GATE: port cca/tests/test_cca_canonical.gd (52-stage playthrough) to a node
###     smoke driving the CcaDriver through the canonical win path.
- Phase 6 (full fidelity) original notes: port the rest of driver.gd (2738 L). Order by player-visibility:
  (1) inventory listing (driver _format_inventory 2479-2565) + a few UI verbs; (2) modal prompts
  via PromptDispatcher — quit/suspend/oyster/revive(death!)/hint (driver instantiates a
  PromptDispatcher; _process_input lines 538-621); (3) the 17 _intercept_* handlers (1117-1442,
  canon-order, first-match-wins) — attack bird/bear, drop bird, take knife/bear, unlock chain,
  throw axe, bridge cross, enter stream, eat, feed, calm, scenery read, break mirror, plover
  emerald; (4) per-turn _step_dwarves (765-818) + _check_pirate_* + _check_dwarf_axe +
  _check_dark_pit_hazard + _check_hint_prompts + _check_player_death (full death/revive) +
  _check_endgame_phase_change; (5) _dispatch_bumper chains (multi-rule GATES arrays) +
  _try_bumper_rule (1658-1766); (6) save/load (JS state serialize — Adventure has save_state?
  no @@persist in JS; serialize via a JS snapshot of sub-system states, or add a save API);
  (7) brief mode, BACK/RETREAT, find/say/rub/map/cave easter eggs. + JS smoke tests mirroring
  cca/tests/test_cca_canonical.gd (the 52-stage playthrough) as the "if this passes it works" gate.
- framec is 4.2.1 at ~/.cargo/bin/framec (cca/ARCHITECTURE.md says 4.0.0 — stale).
- Per-module verify recipe: framec -l javascript; topology diff vs .fgd (MUST be empty);
  node smoke. CCA is JS-only commits (Godot CCA is unmodified canonical — turn-based, no pause).
  Each module = its own commit.
