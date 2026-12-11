# Frame Arcade — JS↔Godot FSM Parity Port — HANDOFF / RESUME DOC

**Read this first after any context reload.** Self-contained status + methodology + roadmap.

## The task
Make the **JS/Phaser port** (`~/projects/frame-arcade-js`) have **FSMs identical** to the
**canonical Godot** chapters (`~/projects/frame-arcade/chXX-<game>/frame/<game>.fgd`).
Godot is the source of truth. Goal: public showcase, must be "perfect".

The two ports had **diverged by architecture** (Godot = richly multi-system; JS was a single
flat system per game with different state names + a pause feature). We are rewriting the JS
`.frm` (machine) + its `<Game>Scene.ts` (Phaser driver) to mirror Godot exactly. Only
**action-body host code** differs (JS `this.`/braces vs GDScript); the **topology** (systems,
states, events, transitions, HSM, push/pop, composition, params) must be identical.

## Decisions already made (do not re-ask)
- **Godot is canonical → rewrite JS.**
- **Add pause to Godot first** for games lacking it (push$/pop$), so canonical is complete,
  THEN mirror to JS. (Games with a hardcoded `resume() -> $Playing` are BUGGY — fix to
  push$/pop$; this is the same bug fixed in invaders.)
- **Commit per-game in BOTH repos** as each finishes (clean boundaries).
- **I cannot browser-playtest the JS Phaser games** — the USER playtests. I verify by:
  FSM topology diff + Node logic smoke + `tsc --noEmit`.

## STATUS: 8 of 8 DONE ✅ (all committed both repos, topology verified identical)
## NEXT: porting CCA (frame-arcade/cca, a text adventure) to JS — separate, larger effort.
| Game | Godot commit | JS commit | notes |
|---|---|---|---|
| pong | 8175dfb (pause added) | 005261a | 1 system |
| breakout | de709c9 (pause added) | e6ce026 | 3 sys (Ball/BrickField/Breakout) |
| invaders | a61bf5b (earlier pause fix) | 117d58c | 3 sys + HSM + actions: |
| asteroids | 1532e58 (pause push/pop fix + test _create fix) | 7c7c42e | 3 sys + HSM + difficulty param + hyperspace push/pop |
| pacman | (no Godot change — ghost-AI, scene-level pause) | 97960e7 | 3 sys, parameterized ghosts, exit handler |
| stealth | 470d2ef (pause) + 9607f02 (give_up cleanup) + 0cd43ba (P wire) | 7ac4aa9 + fb6bd01 (cleanup) | 2 sys (Guard/Stealth) + $Aware HSM + investigate push/pop + 3 composed guards; scene = maze + cones + LOS |
| platformer | f17fcd7 (pause added + P wire) | 05fcd23 | 3 sys (Locomotion/PowerUp/Platformer) — NOT 4; user chose IN-FSM $Paused (push/pop) on the orchestrator; scene = platforms + gravity + AABB + powerups |
| shooter | b487404 (pause + P wire + Enemy._create test fix) | 5a968b8 | 4 sys (Player/Enemy/Boss/Shooter); Boss 3-phase HSM; parameterized Enemy; pause push/pop from $Playing AND $BossFight; scene = side-scroller |

### REMAINING: none — all 8 arcade games done.

### RESOLVED: the stealth give_up() dead interface method was removed in a cleanup pass
(Godot 9607f02 / JS fb6bd01), along with two write-only TS fields (platformer `prev`,
visualizer `svg`). The two intentional tick()s (pong "for consistency", pacman called by
_tick_all) were kept. Dead-code scanners: /tmp/dead_iface.py, /tmp/dead_actions.py.

## METHODOLOGY — the per-game recipe
1. **Read** `~/projects/frame-arcade/chXX-<game>/frame/<game>.fgd` (all systems).
2. **Pause check**: does the Godot game-flow system have a `$Paused` (push$/pop$)? 
   - If it has a hardcoded `resume() -> $Playing`: that's a bug; fix to `pause(){push$ -> $Paused}` / `$Paused.resume(){ -> pop$ }`.
   - If it has no pause at all: ADD it to the main game `$Playing` (push$/pop$).
   - pacman is special: ghost-AI FSM has NO game pause (pause is scene-level freeze) — leave FSM alone.
   - If you change the Godot `.fgd`: `cd chXX-<game> && ./build.sh`, then
     `godot --headless --path godot/ --import` (re-import fixes class_name staleness),
     then run `godot --headless --path godot/ --script "$(pwd)/tests/test_<game>.gd"` — must PASS.
     Add a pause regression assertion to the test if natural. Commit Godot side.
3. **Write** `~/projects/frame-arcade-js/src/games/<game>/<game>.frm` mirroring ALL Godot systems.
4. **Generate + verify** (see Verification below).
5. **Rewrite** `<Game>Scene.ts` to drive the canonical interface (thin driver — mirror the Godot `main.gd`).
6. **Fix** `<game>/index.ts`: `import { <MainSystemName> }`, `createMachine: () => <MainSystemName>._create()`.
7. `npx tsc --noEmit` clean; topology diff identical; commit JS side.

## JS .frm TRANSLATION RULES (hard-won — follow exactly)
- Header: `@@[target("javascript")]`. Main system gets `@@[main]`.
- **NO comments inside the `@@system { ... }` block** (interface/machine/actions/domain). The Frame
  parser tokenizes them (a comma in a comment → parse error). Only `//` comments ABOVE `@@system`.
- Action bodies = **JavaScript**: `this.` (not `self.`), `let x = ...`, `if (...) { } else if { }`,
  `while (...) { }`, `Math.random()/Math.cos/Math.sin/Math.PI*2/Math.floor`, `arr.push()`, `arr.length`.
- `@@:(expr)` = tail return value. `@@:return(expr)` = early return (MUST use this mid-handler;
  plain `@@:()` mid-handler falls through and the last one wins — bug).
- **Type annotations are dropped in JS codegen**, so `Vector2` in signatures is harmless. Represent
  vectors as plain `{ x: 0.0, y: 0.0 }` objects in bodies. `Vector2.ZERO` → `{ x: 0.0, y: 0.0 }`.
  Arrays use Frame type `list` (e.g. `asteroids: list = []`).
- `gdscript pass` → empty body `{ }`.
- Exit handler `<$() { ... }` works. Enter handler `$>() { ... }` and enter-args `-> (a,b) $S` + `$>(a,b)` work.
- State vars `$.x: float = 0.0` work. HSM `$Child => $Parent {` + `=> $^` (forward) work.
- push/pop: `pause() { push$ -> $Paused }` / `$Paused.resume() { -> pop$ }`. Single-line `push$ -> $X`
  works in framec 4.2.1 (Issue #42 fixed). (`push$` then `-> $X` on next line also fine.)
- Composition: `child = @@Child()` in domain. Parameterized: `@@system Foo(p: int = 2) {` with
  `domain: p2: int = p`. Construct via `Foo._create(args)`. Sub-systems are PUBLIC: `m.child.method()`.
- **REQUIRED host-viz helper** (every game): add an `operations:` block BEFORE `interface:`:
  ```
  operations:
      current_state(): string { @@:(@@:system.state) }
  ```
  The arcade visualizer's `FrameMachine` type (src/games/types.ts) requires `current_state()`
  (raw Frame state name for .dot highlighting). Game logic uses `get_state()` (semantic string).

## VERIFICATION (run from `~/projects/frame-arcade-js`)
```
framec -l javascript src/games/<g>/<g>.frm > src/games/<g>/<g>.machine.js
framec -l graphviz   src/games/<g>/<g>.frm > src/games/<g>/<g>.dot
# Node smoke (repo is type:module; copy to .mjs so /tmp node treats it as ESM):
cp src/games/<g>/<g>.machine.js /tmp/x.machine.mjs   # then import { MainSys, ... } from '/tmp/x.machine.mjs'
npx tsc --noEmit          # MUST be clean
```
Topology diff (the proof of "identical"):
```
diff <(python3 /tmp/fsm_sig.py ~/projects/frame-arcade/chXX-<g>/frame/<g>.fgd) \
     <(python3 /tmp/fsm_sig.py ~/projects/frame-arcade-js/src/games/<g>/<g>.frm)
# must print nothing → IDENTICAL
```
`/tmp/fsm_sig.py` may be gone after reload — recreate it (source at bottom of this doc).

## COMMITTING
- JS repo: generated `*.machine.js` / `*.dot` are **gitignored** (regenerated by `npm run gen`).
  Commit only `src/games/<g>/<g>.frm`, `<Game>Scene.ts`, `index.ts`.
- Godot repo: generated `*.gd` gitignored. Commit only `frame/<g>.fgd`, `godot/scripts/main.gd`
  (if pause wired), `tests/test_<g>.gd`.
- Messages: JS = "<g>: rewrite to mirror the canonical Godot N-system FSM"; 
  Godot = "<g>: add pause via push$/pop$ ...". Co-Authored-By: Claude Opus 4.7 <noreply@anthropic.com>.

## SCENE REWRITE NOTES
The `<Game>Scene.ts` must become a **thin driver** mirroring Godot `chXX/godot/scripts/main.gd`:
- Read game state via `m.get_state()` (lowercase strings like "playing"/"attract"/"paused").
- When the FSM owns entity data (ball velocity, asteroid/fleet/ghost positions), the scene READS
  it from the machine each frame (`m.field.position(i)`, `m.ball_vx()`, `m.fleet.is_alive(i)`,
  `m.ghost_state(i)`) and REPORTS collisions back (the machine mutates its own state).
- P key = pause toggle (rising-edge). For FSMs with a $Paused: `m.pause()`/`m.resume()`. For pacman
  (no FSM pause): a scene-level `paused` boolean that gates `m.tick()`.
- Read the existing `<Game>Scene.ts` first for canvas size (W/H), colors, input style to reuse.

## ROADMAP — remaining 3
### stealth (ch08-stealth) — 2 systems, BIG scene
- `Guard` (NOT parameterized; `init(patrol: Array, speed)` sets route): states `$Idle`, `$Aware`(HSM
  parent), `$Patrolling => $Aware` (hear_sound → push$ → $Investigating), `$Investigating => $Aware`
  (timer → pop$), `$Alerted => $Aware` (overrides spot_player), `$Searching => $Aware`, `$Engaged`.
  Has `actions: _resume_patrol`. Has `@@[persist]/@@[save]/@@[load]` — **DROP these attrs in JS** (no
  persistence in JS arcade; topology unaffected).
- `Stealth` (@@[main], owns guard1/2/3 = @@Guard()): `$Attract`/`$Playing`/`$Caught`/`$Escaped`.
  start(p1,p2,p3 arrays); tick(dt,pos1,pos2,pos3); guard_caught_player(i); player_at_exit.
  **NO $Paused in canonical** → per pause decision, ADD pause to Godot `Stealth.$Playing`
  (push$ -> $Paused / pop$) + wire P in ch08 main.gd + JS. (Or, if time-boxed, mirror as-is and
  note pause deferred — but user wants pause everywhere.)
- Vectors → {x,y}. `Array` patrol param → `list`. JS scene: maze + player nav + 3 guards steering to
  `m.guardN`... NOTE: Stealth exposes guards as `m.guard1/guard2/guard3` (named, not indexed) — the
  Godot main.gd reads guard targets/states via the Guard queries through Stealth? CHECK ch08 main.gd
  for how it accesses guards (likely `fsm.guard1.get_target()` etc.). Vision cones + LOS in scene.
### platformer (ch06-platformer) — 4 systems (Locomotion/PowerUp/Player/Platformer)
- Platformer game-flow had only `$Playing` (per audit) → ADD pause. Read ch06 .fgd fully first.
### shooter (ch07-shooter) — 4 systems (Player/Enemy/Boss/Shooter), ~24 states, multi-phase boss HSM
- Biggest. Shooter game states Attract/Playing/BossFight/Victory/GameOver → ADD pause. Read fully.

## framec / repo facts
- framec is 4.2.1 (`~/.cargo/bin/framec`), `-l javascript` / `-l graphviz`.
- framec bug log: `~/projects/framec/_scratch/FRAMEC_BUGS.md` (Issue #42 push/pop FIXED;
  Issue #41 multi-line domain-literal mangling — keep domain literals single-line if needed).
- JS repo build: `npm run gen` (scripts/gen.sh runs framec for all games), `npm run dev` (vite, for playtest).

## /tmp/fsm_sig.py (recreate if missing)
A Python script: for a .fgd/.frm, prints SYSTEM/$State/events/trans(->X, push$->X, ->pop$)/fwd,
stripping `#` and `//` comments. Parses `@@system NAME`, `^\s*\$NAME (=> $PARENT)? {`, handler
`^\s*ident(...) (: type)? {`, and transition tokens via regex. Event-name based (ignores param
types, so Vector2-vs-{x,y} doesn't matter). If gone, re-derive from this description or from the
prior diffs — it just needs to produce a stable per-state event+transition signature to diff.
