"""외부 라이브러리 없이 표준 MIDI 파일(.mid)을 읽는 최소 파서.

read_midi(path) -> (ticks_per_beat, tempos, tracks)
- tempos: [(tick, 초당 마이크로초)]  (템포 변화 목록)
- tracks: [{'name': str, 'notes': [(시작 tick, 끝 tick, 음높이, 세기, 채널)]}]
tick_to_sec(tick, tpb, tempos) 로 초 단위로 바꾼다.
"""
import struct


def _varlen(data, i):
    v = 0
    while True:
        b = data[i]
        i += 1
        v = (v << 7) | (b & 0x7F)
        if not b & 0x80:
            return v, i


def read_midi(path):
    with open(path, 'rb') as f:
        data = f.read()
    assert data[:4] == b'MThd', 'MIDI 파일이 아님'
    hlen, fmt, ntrk, tpb = struct.unpack('>IHHH', data[4:14])
    i = 8 + hlen
    tempos, tracks = [], []
    for _ in range(ntrk):
        assert data[i:i + 4] == b'MTrk'
        tlen = struct.unpack('>I', data[i + 4:i + 8])[0]
        j, end = i + 8, i + 8 + tlen
        tick, status, name = 0, 0, ''
        on, notes = {}, []
        while j < end:
            dt, j = _varlen(data, j)
            tick += dt
            b = data[j]
            if b & 0x80:
                status = b
                j += 1
            if status == 0xFF:
                mtype = data[j]
                ln, j = _varlen(data, j + 1)
                body = data[j:j + ln]
                j += ln
                if mtype == 0x51:
                    tempos.append((tick, int.from_bytes(body, 'big')))
                elif mtype == 0x03:
                    name = body.decode('latin-1', 'replace')
            elif status in (0xF0, 0xF7):
                ln, j = _varlen(data, j)
                j += ln
            else:
                kind, ch = status & 0xF0, status & 0x0F
                if kind in (0xC0, 0xD0):
                    j += 1
                    continue
                a, b2 = data[j], data[j + 1]
                j += 2
                if kind == 0x90 and b2 > 0:
                    on[(ch, a)] = (tick, b2)
                elif kind in (0x80, 0x90) and (ch, a) in on:
                    st, vel = on.pop((ch, a))
                    notes.append((st, tick, a, vel, ch))
        notes.sort()
        tracks.append({'name': name, 'notes': notes})
        i = end
    tempos.sort()
    if not tempos or tempos[0][0] != 0:
        tempos.insert(0, (0, 500000))
    return tpb, tempos, tracks


def tick_to_sec(tick, tpb, tempos):
    sec, last_tick, us = 0.0, 0, tempos[0][1]
    for t, u in tempos[1:]:
        if t >= tick:
            break
        sec += (t - last_tick) / tpb * us / 1e6
        last_tick, us = t, u
    return sec + (tick - last_tick) / tpb * us / 1e6
