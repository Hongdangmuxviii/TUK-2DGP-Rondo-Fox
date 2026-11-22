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

