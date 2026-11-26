"""타이틀(메인) 화면: 이야기 시작 / 이어하기 / 스테이지 선택 / 설정 / 끝내기."""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE,
                    SDLK_RETURN, SDLK_SPACE, SDLK_UP, SDLK_s, SDLK_w, clear_canvas, get_events, load_music,
                    update_canvas)

import assets
import config
import fox as fox_module
import game_framework
import game_world
import savedata
import song
import ui
from config import CREAM, GOLD, H, W

MENU_X, MENU_TOP, ITEM_H, ITEM_W = 930, 416, 52, 360
LOCKED = (150, 140, 130)

sub = 'main'          # main / stages
items = []            # (글자, 실행 함수, 쓸 수 있는지, 오른쪽 작은 글자)
cursor = 0
t = 0.0
music = None


# ---------------- 메뉴 동작 ----------------
def start_story():
    import story_mode
    story_mode.setup('prologue')
    game_framework.change_mode(story_mode)


def next_stage():
    cleared = savedata.data['cleared']
    for s in (1, 2, 3):
        if s not in cleared:
            return s
    return None


def continue_story():
    s = next_stage()
    import story_mode
    story_mode.setup('prologue' if s == 1 else f'interlude{s - 1}')
    game_framework.change_mode(story_mode)


def play_stage(s):
    import play_mode
    play_mode.stage = s
    game_framework.change_mode(play_mode)


def open_settings():
    import settings_mode
    game_framework.push_mode(settings_mode)


def open_stages():
    global sub
    sub = 'stages'
    build_items()


def back_main():
    global sub
    sub = 'main'
    build_items()


def build_items():
    global items, cursor
    if sub == 'main':
        items = [('이야기 시작', start_story, True, '')]
        s = next_stage()
        if savedata.data['cleared'] and s:
            items.insert(0, ('이어하기', continue_story, True, f'{song.STAGES[s]["numeral"]}부터'))
        items += [('스테이지 선택', open_stages, True, ''),
                  ('설정', open_settings, True, ''),
                  ('끝내기', game_framework.quit, True, '')]
    else:
        items = []
        for s in (1, 2, 3):
            info = song.STAGES[s]
            ok = savedata.unlocked(s)
            b = savedata.best(s)
            right = (f'★ {b["rank"]}  {b["score"]:,}' if b else '') if ok else '잠김'
            items.append((f'{info["numeral"]}  {info["name"]}', (lambda s=s: play_stage(s)), ok, right))
        items.append(('돌아가기', back_main, True, ''))
    cursor = next((i for i, it in enumerate(items) if it[2]), 0)


def activate(i):
    if 0 <= i < len(items) and items[i][2]:
        items[i][1]()


def item_y(i):
    return MENU_TOP - i * ITEM_H


def item_at(x, y):
    for i in range(len(items)):
        if ui.in_rect(x, y, MENU_X, item_y(i), ITEM_W, ITEM_H - 6):
            return i
    return None


def move(d):
    global cursor
    for _ in range(len(items)):
        cursor = (cursor + d) % len(items)
        if items[cursor][2]:
            return


# ---------------- 모드 ----------------
def init():
    global t, music, sub
    t, sub = 0.0, 'main'
    stage = 3 if savedata.data['seen_ending'] else 1      # 엔딩을 본 뒤에는 금빛 무대
    fox = fox_module.Fox()
    bg, _, _ = ui.build_stage(song.STAGES[stage], fox)
    bg.moving, bg.speed = True, 14
    music = load_music(config.asset('music', 'stage1_intro.mp3'))
    savedata.set_music(music)
    music.repeat_play()
    build_items()


def finish():
    if music:
        music.stop()
    savedata.set_music(None)
    game_world.clear()


def pause():
    pass


def resume():
    build_items()            # 진행 기록 초기화 등 설정에서 바뀐 것 반영


def handle_events():
    global cursor
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN:
            if e.key in (SDLK_UP, SDLK_w):
                move(-1)
            elif e.key in (SDLK_DOWN, SDLK_s):
                move(1)
            elif e.key in (SDLK_RETURN, SDLK_SPACE):
                activate(cursor)
            elif e.key == SDLK_ESCAPE and sub == 'stages':
                back_main()
        elif e.type == SDL_MOUSEMOTION:
            i = item_at(e.x, H - 1 - e.y)
            if i is not None and items[i][2]:
                cursor = i
        elif e.type == SDL_MOUSEBUTTONDOWN:
            i = item_at(e.x, H - 1 - e.y)
            if i is not None:
                activate(i)


def update():
    global t
    t += game_framework.frame_time
    game_world.update()


def draw():
    clear_canvas()
    game_world.render()
    ui.dim(0.25)

    # 제목
    a = min(1.0, t / 0.8)
    assets.text(84, 'Rondo Fox', 640, 560, GOLD, outline_px=4, align='center', alpha=a)
    ui.gold_line(640, 538, 420 * a, 2, 0.8)
    assets.text(22, '서주와 론도 카프리치오소', 640, 500, CREAM, align='center', alpha=a)

    # 메뉴 상자
    n = len(items)
    top, bottom = item_y(0) + ITEM_H / 2, item_y(n - 1) - ITEM_H / 2
    ui.panel(MENU_X, (top + bottom) / 2, ITEM_W + 40, top - bottom + 24, 0.55)
    if sub == 'stages':
        assets.text(15, '스테이지 선택', MENU_X, top + 22, GOLD, align='center')
    for i, (label, _, ok, right) in enumerate(items):
        y = item_y(i)
        sel = i == cursor
        if sel:
            ui.dim(0.45, MENU_X, y, ITEM_W, ITEM_H - 8)
            assets.text(22, '♪', MENU_X - ITEM_W / 2 + 14, y - 8, GOLD)
        color = GOLD if sel else (CREAM if ok else LOCKED)
        assets.text(23 if sel else 21, label, MENU_X - ITEM_W / 2 + 44, y - 8, color)
        if right:
            assets.text(15, right, MENU_X + ITEM_W / 2 - 14, y - 7, GOLD if ok else LOCKED, align='right')

    ui.hint('방향키 / 마우스 선택    ENTER 결정' + ('    ESC 뒤로' if sub == 'stages' else ''))
    update_canvas()
