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

