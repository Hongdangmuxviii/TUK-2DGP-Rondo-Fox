"""여러 화면이 같이 쓰는 그리기 도구 (어두운 판, 테두리, 줄바꿈, 무대 꾸미기)."""
import assets
import game_framework
import game_world
from config import H, W
from stage_scene import Background, Conductor, PitForeground

_wrap_cache = {}


def dim(alpha, x=W / 2, y=H / 2, w=W, h=H):
    img = assets.image('ui', 'dim.png')
    img.opacify(alpha)
    img.draw(x, y, w, h)
    img.opacify(1.0)


def gold_line(x, y, w, h=2, alpha=0.8):
    img = assets.image('ui', 'progress_fill.png')
    img.opacify(alpha)
    img.draw(x, y, w, h)
    img.opacify(1.0)


def panel(x, y, w, h, alpha=0.62, border=True):
    """(x, y) 중심의 어두운 상자 + 위아래 가는 금색 선"""
    dim(alpha, x, y, w, h)
    if border:
        gold_line(x, y + h / 2, w, 2, 0.75)
        gold_line(x, y - h / 2, w, 2, 0.75)


def wrap(size, s, max_w):
    """띄어쓰기 기준으로 max_w 안에 들어오게 여러 줄로 나눔. 마지막 줄만 짧게 남지 않도록 줄 길이를 고르게 맞춤."""
    key = (size, s, max_w)
    if key in _wrap_cache:
        return _wrap_cache[key]
    lines = _greedy(size, s, max_w)
    if len(lines) > 1 and '\n' not in s:
        target = assets.text_width(size, s) / len(lines) * 1.12
        while target < max_w:
            balanced = _greedy(size, s, target)
            if len(balanced) == len(lines):
                lines = balanced
                break
            target += 20
    _wrap_cache[key] = lines
    return lines


def _greedy(size, s, max_w):
    lines = []
    for para in s.split('\n'):
        cur = ''
        for word in para.split(' '):
            cand = word if not cur else cur + ' ' + word
            if cur and assets.text_width(size, cand) > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = cand
        lines.append(cur)
    return lines


def text_lines(size, lines, x, top_baseline, color, gap=None, align='center', alpha=1.0, outline_px=2):
    gap = gap or int(size * 1.55)
    for i, line in enumerate(lines):
        assets.text(size, line, x, top_baseline - i * gap, color, align=align, alpha=alpha, outline_px=outline_px)


class RealClock:
    """음악과 상관없이 흐르는 시계. 플레이 밖에서 지휘자 손을 움직일 때 씀."""

    def __init__(self):
        self.time = 0.0

    def update(self):
        self.time += game_framework.frame_time

    def draw(self):
        pass


def build_stage(stage_info, fox=None):
    """배경 + 피트 + 지휘자 손을 game_world에 올림. (배경, 지휘자, 시계)를 돌려줌."""
    game_world.clear()
    clock = RealClock()
    game_world.add_object(clock, game_world.BG)
    bg = Background(stage_info['background'], stage_info['bg_tile'], stage_info['speed'])
    game_world.add_object(bg, game_world.BG)
    if fox:
        game_world.add_object(fox, game_world.FOX)
    game_world.add_object(PitForeground(), game_world.PIT)
    conductor = Conductor(clock)
    game_world.add_object(conductor, game_world.CONDUCTOR)
    return bg, conductor, clock


def hint(s, x=W - 24, y=24, align='right'):
    assets.text(14, s, x, y, (240, 220, 190), align=align)


def in_rect(px, py, cx, cy, w, h):
    return abs(px - cx) <= w / 2 and abs(py - cy) <= h / 2
