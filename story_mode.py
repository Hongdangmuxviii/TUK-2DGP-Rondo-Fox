"""이야기 컷신. 무대 위에서 여우와 지휘자가 대사를 주고받는다.

- 내레이션: 화면 위쪽 상자
- 여우: 여우 머리 위 말풍선 상자
- 지휘자: 피트 쪽 자막 (얼굴 없이 목소리만)
"""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_QUIT, SDLK_ESCAPE, SDLK_RETURN, SDLK_SPACE,
                    clear_canvas, get_events, update_canvas)

import assets
import fox as fox_module
import game_framework
import game_world
import savedata
import song
import story
import ui
from config import CREAM, GOLD, H, SKY, W

POSES = {'idle': fox_module.Idle, 'run': fox_module.Run, 'victory': fox_module.Victory, 'hit': fox_module.Hit}
FADE = 0.25

scene_id = 'prologue'
scene = None
index = 0
t = 0.0
fox = background = conductor = clock = None
leaving = 0.0          # 마지막 대사 뒤 어두워지는 시간 (0이면 아직)


def setup(sid):
    global scene_id
    scene_id = sid


def init():
    global scene, index, t, fox, background, conductor, clock, leaving
    scene = story.SCENES[scene_id]
    info = song.STAGES[scene['stage']]
    fox = fox_module.Fox()
    background, conductor, clock = ui.build_stage(info, fox)
    index, t, leaving = 0, 0.0, 0.0
    savedata.set_music(None)
    apply_direction()


def finish():
    game_world.clear()


def pause():
    pass


def resume():
    pass


def current():
    speaker, text = scene['lines'][index][:2]
    extra = scene['lines'][index][2] if len(scene['lines'][index]) > 2 else {}
    return speaker, text, extra


def apply_direction():
    _, _, extra = current()
    pose = extra.get('pose')
    if pose:
        fox.change(POSES[pose])
        background.moving = pose == 'run'
    if extra.get('sweep'):
        conductor.schedule(clock.time + 0.15, 'down')


def advance():
    global index, t, leaving
    if leaving:
        return
    if t < FADE:                  # 나타나는 중이면 먼저 다 보여 줌
        t = FADE
        return
    if index + 1 >= len(scene['lines']):
        leaving = 0.001
        return
    index += 1
    t = 0.0
    apply_direction()


def go_next():
    nxt = scene['next']
    if nxt[0] == 'play':
        import play_mode
        play_mode.stage = nxt[1]
        game_framework.change_mode(play_mode)
    else:
        import credits_mode
        game_framework.change_mode(credits_mode)


def handle_events():
    global leaving
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN:
            if e.key in (SDLK_SPACE, SDLK_RETURN):
                advance()
            elif e.key == SDLK_ESCAPE and not leaving:
                leaving = 0.001           # 장면 건너뛰기
        elif e.type == SDL_MOUSEBUTTONDOWN:
            advance()


def line_time(text):
    return 1.8 + 0.075 * len(text)


def update():
    global t, leaving
    dt = game_framework.frame_time
    t += dt
    game_world.update()
    if leaving:
        leaving += dt
        if leaving > 0.6:
            go_next()
        return
    if savedata.data['auto_dialogue'] and t > line_time(current()[1]):
        advance()


# ---------------- 그리기 ----------------
def draw_narration(text, a):
    lines = ui.wrap(22, text, 940)
    h = 34 + 34 * len(lines)
    cy = H - 120 - h / 2 + 34
    ui.panel(W / 2, cy, 1020, h, 0.6 * a)
    ui.text_lines(22, lines, W / 2, cy + h / 2 - 40, (236, 226, 206), gap=34, alpha=a)


def draw_fox_line(text, a):
    lines = ui.wrap(22, text, 700)
    h = 64 + 34 * len(lines)
    left, w = 250, 780
    cy = 370 + h / 2
    ui.panel(left + w / 2, cy, w, h, 0.62 * a)
    assets.text(17, story.FOX, left + 26, cy + h / 2 - 28, SKY, alpha=a)
    ui.text_lines(22, lines, left + 26, cy + h / 2 - 62, CREAM, gap=34, align='left', alpha=a)
    # 여우 쪽으로 향한 작은 꼬리
    for k in range(4):
        ui.dim(0.62 * a, left + 70 - k * 9, cy - h / 2 - 6 - k * 9, 18 - k * 4, 9)


def draw_conductor_line(text, a):
    lines = ui.wrap(22, text, 820)
    h = 50 + 32 * len(lines)
    cy = 22 + h / 2
    ui.panel(W / 2, cy, 900, h, 0.66 * a)
    assets.text(16, story.COND, W / 2, cy + h / 2 - 22, GOLD, align='center', alpha=a)
    ui.text_lines(22, [f'“{lines[0]}' if len(lines) > 1 else f'“{lines[0]}”'] +
                  [ln + ('”' if i == len(lines) - 2 else '') for i, ln in enumerate(lines[1:])],
                  W / 2, cy + h / 2 - 52, CREAM, gap=32, alpha=a)


def draw():
    clear_canvas()
    game_world.render()
    speaker, text, _ = current()
    a = min(1.0, t / FADE)
    if speaker is None:
        draw_narration(text, a)
    elif speaker == story.FOX:
        draw_fox_line(text, a)
    else:
        draw_conductor_line(text, a)
    # 진행 표시와 조작 안내 (내레이션 상자와 안 겹치게 오른쪽 위)
    assets.text(13, f'{index + 1} / {len(scene["lines"])}', W - 24, H - 30, (240, 220, 190), align='right')
    ui.hint('SPACE 다음    ESC 건너뛰기', W - 24, H - 52)
    if leaving:
        ui.dim(min(1.0, leaving / 0.6))
    elif t < FADE and index == 0:
        ui.dim(1 - t / FADE)
    update_canvas()
