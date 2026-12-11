# Port history

Working notes from the JS port, recovered from the old development machine (2026-12-11). They are history, not current
instructions: paths like `~/projects/...` name that machine's folders.

- `frame_port_handoff.md` (2026-05-25): the JS<->Godot FSM parity port of the 8 arcade games; the port finished 8/8.
- `cca_port_plan.md` (2026-05-26): the plan for porting Colossal Cave Adventure to `src/cca/`; that work landed (see `git log -- src/cca`).

The topology checker those notes use is kept as a tool: `python3 tools/frame_fsm_sig.py FILE.fjs|.fgd|.frm` prints each
system's states, parents, handled events and transitions, ignoring host code, so two ports can be diffed.
