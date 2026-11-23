"""원본 MIDI에서 채보(JSON)를 만든다.

    python tools/make_chart.py            # 2·3스테이지 채보를 다시 만듦
    python tools/make_chart.py --dry      # 파일은 안 쓰고 통계만 출력

규칙 (음악에 맞추는 기준)
1. 롱노트
   - 바이올린이 길게 끄는 음 (hold_min초 이상)
   - 바이올린의 빠른 스케일·아르페지오 (음 4개 이상이 run_gap초 안쪽 간격으로 이어짐) -> 훑고 지나가는 롱노트
   - (lh_holds) 피아노 왼손이 길게 누르는 베이스 -> 위·아래 번갈아 이어 잡는 롱노트
   롱노트는 한 번에 하나만 걸린다.
2. 단타: 바이올린 음 중에서 중요도가 높은 것부터 고른다.
   중요도 = 박 위치(마디 안에서 반주가 자주 치는 자리일수록 강박) + 베이스와 동시에 울림
            + 선율의 꼭짓점(오르다 내려가는 음) + 큰 도약 + 긴 음 + 센 음
   간격 규칙: 같은 줄 same_gap초 이상, 다른 줄 cross_gap초 이상(빠른 '따닥' 허용), 0.3초 안에 3개 금지,
   마디당 최대 max_per_bar개.
3. 줄: 주변 2초 선율의 가운데 음높이보다 높으면 위 줄(F), 낮으면 아래 줄(J). 베이스에서 온 음은 아래 줄.
4. 강박 동시치기: 센 강박에 다른 줄 노트를 하나 더 얹음 (두 마디에 한 번까지).

3스테이지 음원은 렌더링 때 170 BPM 전환이 14박 늦게(82박째) 걸렸으므로 그 템포로 시간을 계산한다.
"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from midi_read import read_midi, tick_to_sec   # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MUSIC = os.path.join(ROOT, 'rondo_fox_assets', 'music')

CONFIG = {
    'stage2_rondo': dict(
        bar_units=6, tempo_fix=None,
        hold_min=0.5, run_gap=0.085, lh_holds=False,
        same_gap=0.2, cross_gap=0.105, max_per_bar=6, hold_tap_gap=0.3,
        double_every=2,
    ),
    'stage3_coda': dict(
        bar_units=8, tempo_fix=[(0, round(60e6 / 130)), (82 * 480, round(60e6 / 170))],
        hold_min=0.5, run_gap=0.085, lh_holds=True, rh_holds=True,
        same_gap=0.2, cross_gap=0.11, max_per_bar=8, hold_tap_gap=0.3,
        double_every=2,
    ),
}


def build(name, cfg):
    tpb, tempos, tracks = read_midi(os.path.join(MUSIC, 'midi', name + '.mid'))
    if cfg['tempo_fix']:
        tempos = cfg['tempo_fix']

    def sec(tick):
        return round(tick_to_sec(tick, tpb, tempos), 3)

    U = tpb // 2                    # 8분음표
    G = U // 2                      # 16분음표 격자
    BAR = cfg['bar_units'] * U
    vio = [n for n in tracks[0]['notes']]
    lh_on = {}
    for st, en, p, vel, ch in tracks[2]['notes']:          # 화음은 가장 긴 음 하나로
        if st not in lh_on or en > lh_on[st][0]:
            lh_on[st] = (en, p, vel)
    lh_ticks = sorted(lh_on)

    # ---- 마디 안 박 세기 (반주가 자주 치는 자리 = 강박) ----
    hist = {}
    for t in lh_ticks:
        hist[(t % BAR) // G] = hist.get((t % BAR) // G, 0) + 1.0
    for n in vio:
        hist[(n[0] % BAR) // G] = hist.get((n[0] % BAR) // G, 0) + 0.3
    top = max(hist.values())
    metric = {k: v / top for k, v in hist.items()}

    def near_lh(tick, tol=40):
        return any(abs(t - tick) <= tol for t in lh_ticks)

    # ---- 1. 빠른 음 묶음(run) 찾기 ----
    runs, i = [], 0
    while i < len(vio):
        j = i
        while j + 1 < len(vio) and sec(vio[j + 1][0]) - sec(vio[j][0]) < cfg['run_gap']:
            j += 1
        if j - i + 1 >= 4:
            runs.append((i, j))
            i = j + 1
        else:
            i += 1
    in_run = set()
    for a, b in runs:
        in_run.update(range(a, b + 1))

    pitches = [(sec(n[0]), n[2]) for n in vio]

    def lane_of(t, pitch):
        around = [p for s, p in pitches if abs(s - t) <= 2.0]
        return 'up' if pitch > statistics.median(around) else 'down'

    # ---- 2. 롱노트 ----
    holds = []          # dict(t, end, lane, pri)
    for k, (st, en, p, vel, ch) in enumerate(vio):
        if k in in_run:
            continue
        d = sec(en) - sec(st)
        if d >= cfg['hold_min']:
            holds.append(dict(t=sec(st), end=round(sec(en) - 0.05, 3), lane=lane_of(sec(st), p), pri=3))
    for a, b in runs:
        t0, t1 = sec(vio[a][0]), sec(vio[b][1])
        if t1 - t0 >= 0.3:
            lane = 'up' if vio[b][2] >= vio[a][2] else 'down'     # 올라가는 음계면 위 줄
            holds.append(dict(t=t0, end=round(t1 - 0.03, 3), lane=lane, pri=4))
    if cfg['lh_holds']:
        flip = 0
        for t in lh_ticks:
            en, p, vel = lh_on[t]
            if sec(en) - sec(t) >= 0.5:
                holds.append(dict(t=sec(t), end=round(sec(en) - 0.06, 3), lane=('down', 'up')[flip % 2], pri=2))
                flip += 1
    if cfg.get('rh_holds'):
        rh_on = {}
        for st, en, p, vel, ch in tracks[1]['notes']:
            if st not in rh_on or en > rh_on[st]:
                rh_on[st] = en
        for st, en in rh_on.items():
            if sec(en) - sec(st) >= 0.5:
                holds.append(dict(t=sec(st), end=round(sec(en) - 0.06, 3), lane='up', pri=1))
    # 한 번에 롱노트 하나. 뒤 롱노트와 겹치면 앞 것을 줄여서 이어 잡게 하고, 못 줄이면 우선순위로 고름.
    holds.sort(key=lambda h: (h['t'], -h['pri']))
    chosen = []
    for h in holds:
        if chosen and chosen[-1]['t'] == h['t']:
            continue
        if chosen and chosen[-1]['end'] + 0.15 > h['t']:
            last = chosen[-1]
            if h['t'] - 0.15 - last['t'] >= 0.3:
                last['end'] = round(h['t'] - 0.15, 3)
            elif h['pri'] > last['pri']:
                chosen.pop()
            else:
                continue
        chosen.append(h)
    holds = chosen
    # 바로 이어지는 롱노트는 줄을 번갈아 (이어 잡기)
    for a, b in zip(holds, holds[1:]):
        if b['t'] - a['end'] < 0.4 and a['lane'] == b['lane']:
            b['lane'] = 'up' if a['lane'] == 'down' else 'down'
    hold_starts = {h['t'] for h in holds}

    # ---- 3. 단타 후보 ----
    cands = []
    for k, (st, en, p, vel, ch) in enumerate(vio):
        if k in in_run or st % G > 12 and G - st % G > 12:      # 장식음(격자 밖)은 뺌
            continue
        t = sec(st)
        if t in hold_starts:
            continue
        prev_p = vio[k - 1][2] if k else p
        next_p = vio[k + 1][2] if k + 1 < len(vio) else p
        score = 3 * metric.get((st % BAR) // G, 0)
        score += 1.5 if near_lh(st) else 0
        score += 1.2 if (p > prev_p and p >= next_p) or (p < prev_p and p <= next_p) else 0
        score += 0.8 if abs(p - prev_p) >= 5 else 0
        score += 0.8 if en - st >= U else 0
        score += 0.5 if vel >= 100 else 0
        score += 0.3 if st % U == 0 else 0
        cands.append(dict(t=t, lane=lane_of(t, p), score=score, bar=st // BAR, src='vio'))
    vio_ticks = [n[0] for n in vio]
    for st in lh_ticks:                                      # 바이올린이 쉬는 자리의 베이스
        if any(abs(st - v) <= 40 for v in vio_ticks):
            continue
        t = sec(st)
        if t in hold_starts:
            continue
        cands.append(dict(t=t, lane='down', score=2.5 * metric.get((st % BAR) // G, 0), bar=st // BAR, src='lh'))

    # ---- 4. 중요도 순으로 고르기 ----
    taps, per_bar = [], {}

    def ok(c, ignore_cap=False):
        t, lane = c['t'], c['lane']
        if not ignore_cap and per_bar.get(c['bar'], 0) >= cfg['max_per_bar']:
            return False
        for h in holds:
            if h['lane'] == lane and h['t'] - 0.15 <= t <= h['end'] + 0.15:
                return False
            if abs(t - h['t']) < 0.15:
                return False
            if h['t'] < t < h['end'] + 0.15:                 # 롱노트 누르는 중 다른 줄은 띄엄띄엄
                if any(h['t'] < x['t'] < h['end'] and abs(x['t'] - t) < cfg['hold_tap_gap'] for x in taps):
                    return False
        near = [x for x in taps if abs(x['t'] - t) < 0.3]
        for x in near:
            gap = abs(x['t'] - t)
            if x['lane'] == lane and gap < cfg['same_gap']:
                return False
            if x['lane'] != lane and gap < cfg['cross_gap'] and gap > 0.001:
                return False
            if gap <= 0.001:
                return False
        if len(near) >= 2:
            return False
        return True

    for c in sorted(cands, key=lambda c: (-c['score'], c['t'])):
        if ok(c):
            taps.append(c)
            per_bar[c['bar']] = per_bar.get(c['bar'], 0) + 1

    # ---- 5. 강박 동시치기 ----
    last_double_bar = -99
    for c in sorted(taps, key=lambda c: c['t']):
        if c['src'] != 'vio' or c['score'] < 4.5 or c['bar'] - last_double_bar < cfg['double_every']:
            continue
        other = 'up' if c['lane'] == 'down' else 'down'
        if any(abs(x['t'] - c['t']) < 0.25 for x in taps if x is not c):
            continue
        if any(h['t'] - 0.2 <= c['t'] <= h['end'] + 0.2 for h in holds):
            continue
        taps.append(dict(t=c['t'], lane=other, score=0, bar=c['bar'], src='double'))
        last_double_bar = c['bar']

    notes = [dict(t=c['t'], lane=c['lane'], type='tap') for c in taps]
    notes += [dict(t=h['t'], lane=h['lane'], type='long', end=h['end']) for h in holds]
    notes.sort(key=lambda n: (n['t'], n['lane']))
    return notes


def report(name, notes):
    taps = [n for n in notes if n['type'] == 'tap']
    longs = [n for n in notes if n['type'] == 'long']
    times = [n['t'] for n in notes]
    doubles = sum(1 for a, b in zip(notes, notes[1:]) if a['t'] == b['t'])
    dur = max(n.get('end', n['t']) for n in notes)
    print(f'{name}: 노트 {len(notes)} (단타 {len(taps)}, 롱 {len(longs)}, 동시 {doubles}), '
          f'위 줄 {sum(n["lane"] == "up" for n in notes)}, 길이 {dur:.1f}초, 평균 {len(notes) / dur:.2f}개/초')
    w = [sum(1 for t in times if k * 10 <= t < k * 10 + 10) for k in range(int(dur // 10) + 1)]
    print('   10초 구간별 개수:', w)
    gaps = sorted(b - a for a, b in zip(times, times[1:]) if b - a > 0.001)
    print('   가장 짧은 간격:', [round(g, 3) for g in gaps[:5]], ' 롱노트 길이:',
          round(min(n['end'] - n['t'] for n in longs), 2), '~', round(max(n['end'] - n['t'] for n in longs), 2))


def main():
    dry = '--dry' in sys.argv
    for name, cfg in CONFIG.items():
        notes = build(name, cfg)
        report(name, notes)
        if not dry:
            path = os.path.join(MUSIC, 'charts', name + '_chart.json')
            with open(path, encoding='utf-8') as f:
                old = json.load(f)
            out = {'stage': name, 'offset': old.get('offset', 0.0), 'audio': old.get('audio', name + '.mp3'),
                   'notes': notes}
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(out, f, ensure_ascii=False, indent=1)
            print('   ->', os.path.relpath(path, ROOT))


if __name__ == '__main__':
    main()
