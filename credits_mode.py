"""엔딩 크레딧. 금빛 무대 위로 글자가 천천히 올라가고, 끝나면 타이틀로."""
from pico2d import SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_QUIT, clear_canvas, get_events, update_canvas, load_music

import assets
import config
import fox as fox_module
import game_framework
import game_world
import savedata
import song
import story
import ui
from config import CREAM, GOLD, H, W

STYLE = {'title': (46, GOLD, 80), 'sub': (20, CREAM, 56), 'head': (17, GOLD, 34),
         'body': (21, CREAM, 40), 'gap': (0, CREAM, 30)}
SPEED = 46            # px/초

t = 0.0
total_h = 0
music = None


def init():
    global t, total_h, music
    t = 0.0
    fox = fox_module.Fox()
    fox.change(fox_module.Victory)
    ui.build_stage(song.STAGES[3], fox)
    total_h = sum(STYLE[k][2] for k, _ in story.CREDITS)
    savedata.data['seen_ending'] = True
    savedata.save()
    music = load_music(config.asset('music', 'stage3_coda.mp3'))   # 코다를 다시 들으며 마무리
    savedata.set_music(music)
    music.play(1)


def finish():
    if music:
        music.stop()
    savedata.set_music(None)
    game_world.clear()


def pause():
    pass


def resume():
    pass


def to_title():
    import title_mode
    game_framework.change_mode(title_mode)


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif (e.type == SDL_KEYDOWN or e.type == SDL_MOUSEBUTTONDOWN) and t > 1.0:
            to_title()


def update():
    global t
    t += game_framework.frame_time
    game_world.update()
    if (t * SPEED) > total_h + H * 0.75 + 60:
        to_title()


def draw():
    clear_canvas()
    game_world.render()
    ui.dim(0.35)
    ui.dim(0.6, W * 0.62, H / 2, 620, H)       # 글자가 지나가는 세로 띠
    y = t * SPEED - 40          # 첫 줄이 화면 아래에서 올라옴
    for kind, s in story.CREDITS:
        size, color, step = STYLE[kind]
        if kind != 'gap' and -60 < y < H + 60:
            assets.text(size, s, W * 0.62, y, color, align='center', outline_px=3 if kind == 'title' else 2)
        y -= step
    ui.hint('아무 키나 누르면 타이틀로')
    update_canvas()
