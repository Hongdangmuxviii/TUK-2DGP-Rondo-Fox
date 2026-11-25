"""설정 화면. 타이틀이나 일시정지 위에 덮어 그린다 (push_mode).

음악 음량 / 노트 속도 / 싱크 보정 / 대사 자동 넘기기 / 진행 기록 초기화
값은 save_data.json에 바로 저장된다.
"""
from pico2d import (SDL_KEYDOWN, SDL_MOUSEBUTTONDOWN, SDL_MOUSEMOTION, SDL_QUIT, SDLK_DOWN, SDLK_ESCAPE,
                    SDLK_LEFT, SDLK_RETURN, SDLK_RIGHT, SDLK_SPACE, SDLK_UP, SDLK_a, SDLK_d, SDLK_s, SDLK_w,
                    clear_canvas, get_events, update_canvas)

import assets
import game_framework
import game_world
import savedata
import ui
from config import CREAM, GOLD, H, W

PANEL_W, ROW_H, TOP = 720, 58, 470
VALUE_X = W / 2 + 190          # 값 가운데 x
ARROW_DX = 110                 # 값 가운데에서 < > 까지 거리

ROWS = [
    # (키, 이름, 설명)
    ('music_volume', '음악 음량', '배경 음악 크기'),
    ('note_speed', '노트 속도', '적이 다가오는 빠르기. 다음 스테이지 시작부터 적용'),
    ('offset_ms', '싱크 보정', '노트가 소리보다 늦으면 +, 빠르면 -  (플레이 중 [ ] 키로도 조절)'),
    ('auto_dialogue', '대사 자동 넘기기', '끄면 SPACE를 눌러야 다음 대사로 넘어감'),
    ('reset', '진행 기록 초기화', '클리어 기록과 최고 점수를 지움'),
    ('back', '돌아가기', ''),
]

cursor = 0
confirm_reset = False
message, message_t = '', 0.0


def init():
    global cursor, confirm_reset, message_t
    cursor, confirm_reset, message_t = 0, False, 0.0


def finish():
    savedata.save()


def pause():
    pass


def resume():
    pass


def value_text(key):
    d = savedata.data
    if key == 'music_volume':
        return f'{d["music_volume"]}'
    if key == 'note_speed':
        return f'{d["note_speed"]:.1f}x'
    if key == 'offset_ms':
        return f'{d["offset_ms"]:+d} ms'
    if key == 'auto_dialogue':
        return '켜기' if d['auto_dialogue'] else '끄기'
    return ''


def change(key, step):
    d = savedata.data
    if key == 'music_volume':
        d['music_volume'] = max(0, min(10, d['music_volume'] + step))
        savedata.apply_volume()
    elif key == 'note_speed':
        d['note_speed'] = round(max(0.6, min(2.0, d['note_speed'] + 0.1 * step)), 1)
    elif key == 'offset_ms':
        d['offset_ms'] = max(-300, min(300, d['offset_ms'] + 10 * step))
    elif key == 'auto_dialogue':
        d['auto_dialogue'] = not d['auto_dialogue']
    else:
        return
    savedata.save()


def activate(i):
    global confirm_reset, message, message_t
    key = ROWS[i][0]
    if key == 'back':
        game_framework.pop_mode()
    elif key == 'reset':
        if confirm_reset:
            savedata.reset_progress()
            confirm_reset = False
            message, message_t = '진행 기록을 지웠습니다.', 2.0
        else:
            confirm_reset = True
    else:
        change(key, 1)


def row_y(i):
    return TOP - i * ROW_H


def hit(x, y):
    """(줄 번호, -1/0/+1) : 화살표를 눌렀으면 방향, 줄을 눌렀으면 0"""
    for i in range(len(ROWS)):
        if ui.in_rect(x, y, W / 2, row_y(i), PANEL_W - 40, ROW_H - 6):
            if ROWS[i][0] in ('music_volume', 'note_speed', 'offset_ms'):
                if ui.in_rect(x, y, VALUE_X - ARROW_DX, row_y(i), 50, ROW_H):
                    return i, -1
                if ui.in_rect(x, y, VALUE_X + ARROW_DX, row_y(i), 50, ROW_H):
                    return i, 1
            return i, 0
    return None, 0


def set_cursor(i):
    global cursor, confirm_reset
    if i != cursor:
        confirm_reset = False
    cursor = i


def handle_events():
    for e in get_events():
        if e.type == SDL_QUIT:
            game_framework.quit()
        elif e.type == SDL_KEYDOWN:
            if e.key == SDLK_ESCAPE:
                game_framework.pop_mode()
            elif e.key in (SDLK_UP, SDLK_w):
                set_cursor((cursor - 1) % len(ROWS))
            elif e.key in (SDLK_DOWN, SDLK_s):
                set_cursor((cursor + 1) % len(ROWS))
            elif e.key in (SDLK_LEFT, SDLK_a):
                change(ROWS[cursor][0], -1)
            elif e.key in (SDLK_RIGHT, SDLK_d):
                change(ROWS[cursor][0], 1)
            elif e.key in (SDLK_RETURN, SDLK_SPACE):
                activate(cursor)
        elif e.type == SDL_MOUSEMOTION:
            i, _ = hit(e.x, H - 1 - e.y)
            if i is not None:
                set_cursor(i)
        elif e.type == SDL_MOUSEBUTTONDOWN:
            i, d = hit(e.x, H - 1 - e.y)
            if i is None:
                continue
            set_cursor(i)
            if d:
                change(ROWS[i][0], d)
            else:
                activate(i)


def update():
    global message_t
    message_t = max(0.0, message_t - game_framework.frame_time)


def draw():
    clear_canvas()
    game_world.render()             # 아래 깔린 화면(타이틀 또는 플레이)을 그대로 보여 줌
    ui.dim(0.6)
    top = row_y(0) + ROW_H / 2
    bottom = row_y(len(ROWS) - 1) - ROW_H / 2
    ui.panel(W / 2, (top + 100 + bottom - 70) / 2, PANEL_W, top - bottom + 170, 0.7)
    assets.text(40, '설정', W / 2, top + 40, GOLD, outline_px=3, align='center')

    left = W / 2 - PANEL_W / 2 + 40
    for i, (key, name, _) in enumerate(ROWS):
        y = row_y(i)
        sel = i == cursor
        if sel:
            ui.dim(0.45, W / 2, y, PANEL_W - 40, ROW_H - 8)
            assets.text(20, '♪', left - 6, y - 8, GOLD)
        label = '정말 지울까요? ENTER 한 번 더' if key == 'reset' and confirm_reset else name
        color = (230, 120, 120) if key == 'reset' and confirm_reset else (GOLD if sel else CREAM)
        assets.text(21, label, left + 22, y - 8, color)
        v = value_text(key)
        if v:
            assets.text(21, v, VALUE_X, y - 8, CREAM, align='center')
            if key != 'auto_dialogue':
                assets.text(21, '<', VALUE_X - ARROW_DX, y - 8, GOLD if sel else CREAM, align='center')
                assets.text(21, '>', VALUE_X + ARROW_DX, y - 8, GOLD if sel else CREAM, align='center')
            if key == 'music_volume':            # 음량 막대
                r = savedata.data['music_volume'] / 10
                ui.dim(0.5, VALUE_X, y - 20, 80, 3)
                ui.gold_line(VALUE_X - 40 + 40 * r, y - 20, 80 * r, 3, 0.9)

    desc = ROWS[cursor][2]
    if message_t > 0:
        desc = message
    assets.text(15, desc, W / 2, bottom - 42, (240, 215, 170), align='center')
    ui.hint('방향키 이동 · 좌우로 값 변경    ENTER 결정    ESC 돌아가기')
    update_canvas()
