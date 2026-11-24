"""채보를 마디별 16분음표 격자 글자로 보여 줌 (위 줄 / 아래 줄). F·J = 단타, = = 롱노트 누르는 중."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_chart import CONFIG, MUSIC, build      # noqa: E402
from midi_read import read_midi, tick_to_sec      # noqa: E402


def view(name, notes, bars=None):
    cfg = CONFIG[name]
    tpb, tempos, _ = read_midi(os.path.join(MUSIC, 'midi', name + '.mid'))
    tempos = cfg['tempo_fix'] or tempos
    G, BAR = tpb // 4, cfg['bar_units'] * tpb // 2
    nb = int(max(n.get('end', n['t']) for n in notes) / 0.4) + 2
    cells = BAR // G
    grid_t = [[tick_to_sec(b * BAR + c * G, tpb, tempos) for c in range(cells)] for b in range(nb)]
    for b in range(nb):
        if bars and b not in bars:
            continue
        rows = {'up': ['.'] * cells, 'down': ['.'] * cells}
        for n in notes:
            for c in range(cells):
                t = grid_t[b][c]
                if n['type'] == 'long' and n['t'] + 0.02 < t <= n['end']:
                    rows[n['lane']][c] = '='
                if abs(n['t'] - t) < 0.03:
                    rows[n['lane']][c] = ('F' if n['lane'] == 'up' else 'J') if n['type'] == 'tap' else '['
        if any(ch != '.' for r in rows.values() for ch in r):
            sep = lambda r: '|'.join(''.join(r[i:i + 4]) for i in range(0, cells, 4))
            print(f'{b:3d} {grid_t[b][0]:6.2f}s  F {sep(rows["up"])}   J {sep(rows["down"])}')


if __name__ == '__main__':
    name = sys.argv[1]
    view(name, build(name, CONFIG[name]))
