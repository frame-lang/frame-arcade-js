#!/usr/bin/env python3
import re, sys

# Extract a normalized FSM topology signature from a Frame file
# (.fgd or .frm). Ignores action-body host code; keeps systems,
# states, HSM parents, the events each state handles, and the
# transition each event performs (-> $X, push$ -> $X, -> pop$,
# forwarding => $Parent / => $^).

sys_re   = re.compile(r'@@system\s+(\w+)')
# state open: $Name optionally `=> $Parent`, then `{`
state_re = re.compile(r'^\s*\$(\w+)\s*(?:=>\s*\$(\w+|\^))?\s*\{')
# handler open: name(params) optional :Type then {
hdlr_re  = re.compile(r'^\s*([a-zA-Z_]\w*)\s*\([^)]*\)\s*(?::\s*\w+)?\s*\{')
# bare forwarding line: => $^  or => $Parent
fwd_re   = re.compile(r'^\s*=>\s*\$(\w+|\^)\s*$')

def transitions(text):
    edges = []
    for m in re.finditer(r'push\$\s*->\s*\$(\w+)', text): edges.append(f'push$->{m.group(1)}')
    # plain -> $X that is not preceded by push$
    tmp = re.sub(r'push\$\s*->\s*\$\w+', '', text)
    for m in re.finditer(r'->\s*\$(\w+)', tmp): edges.append(f'->{m.group(1)}')
    if re.search(r'->\s*pop\$', text): edges.append('->pop$')
    return edges

def strip_comment(line):
    # drop gdscript (#) and js (//) line comments so commented-out
    # transition tokens aren't counted as real edges
    for marker in ('#', '//'):
        idx = line.find(marker)
        if idx != -1:
            line = line[:idx]
    return line

def parse(path):
    lines = [strip_comment(l) for l in open(path, encoding='utf-8', errors='replace').read().split('\n')]
    out = []           # (system, state, parent, [(event, [edges])], forwards)
    cur_sys = None
    i = 0
    n = len(lines)
    # find machine sections per system
    while i < n:
        line = lines[i]
        ms = sys_re.search(line)
        if ms: cur_sys = ms.group(1)
        st = state_re.match(line)
        if st and cur_sys:
            state = st.group(1); parent = st.group(2)
            # consume the state block by brace depth
            depth = line.count('{') - line.count('}')
            buf = [line]; j = i+1
            while j < n and depth > 0:
                depth += lines[j].count('{') - lines[j].count('}')
                buf.append(lines[j]); j += 1
            block = '\n'.join(buf)
            # events handled in this state
            events = []
            for bl in buf:
                hm = hdlr_re.match(bl)
                if hm and hm.group(1) not in ('if','elif','else','for','while','match'):
                    events.append(hm.group(1))
            fwds = []
            for bl in buf:
                fm = fwd_re.match(bl)
                if fm: fwds.append('=>'+fm.group(1))
            edges = transitions(block)
            out.append((cur_sys, state, parent, sorted(set(events)), sorted(set(edges)), sorted(set(fwds))))
            i = j; continue
        i += 1
    return out

def fmt(path):
    rows = parse(path)
    lines = []
    cs = None
    for sysn, state, parent, events, edges, fwds in rows:
        if sysn != cs:
            lines.append(f'SYSTEM {sysn}'); cs = sysn
        head = f'  ${state}' + (f' => ${parent}' if parent else '')
        lines.append(head)
        if events: lines.append(f'      events: {", ".join(events)}')
        if edges:  lines.append(f'      trans:  {", ".join(edges)}')
        if fwds:   lines.append(f'      fwd:    {", ".join(fwds)}')
    return '\n'.join(lines)

if __name__ == '__main__':
    print(fmt(sys.argv[1]))
