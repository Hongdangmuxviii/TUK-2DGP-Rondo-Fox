"""설정과 진행 기록. 게임 폴더의 save_data.json에 저장한다."""
import json
import os

import config

PATH = os.path.join(config.ROOT, 'save_data.json')

DEFAULT = {
    'music_volume': 8,        # 0 ~ 10
    'note_speed': 1.0,        # 노트 속도 배율 0.6 ~ 2.0
    'offset_ms': 0,           # 싱크 보정 (ms). 노트가 소리보다 늦게 오면 +
    'auto_dialogue': True,    # 대사 자동 넘기기
    'cleared': [],            # 클리어한 스테이지 번호
    'best': {},               # {'1': {'score':..., 'accuracy':..., 'rank':...}}
    'seen_ending': False,
}

data = dict(DEFAULT)
music = None                  # 지금 재생 중인 음악 (설정에서 음량을 바로 바꾸려고 기억)


def load():
    global data
    data = json.loads(json.dumps(DEFAULT))     # 깊은 복사
    try:
        with open(PATH, encoding='utf-8') as f:
            saved = json.load(f)
        for k in DEFAULT:
            if k in saved:
                data[k] = saved[k]
    except (OSError, ValueError):
        pass


def save():
    try:
        with open(PATH, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def reset_progress():
    data['cleared'] = []
    data['best'] = {}
    data['seen_ending'] = False
    save()


# ---------- 음악 ----------
def volume_raw():
    """SDL_mixer 음량 (0 ~ 128)"""
    return int(round(data['music_volume'] / 10 * 128))


def set_music(m):
    global music
    music = m
    if m:
        m.set_volume(volume_raw())


def apply_volume():
    if music:
        music.set_volume(volume_raw())


# ---------- 진행 ----------
def unlocked(stage):
    return stage == 1 or (stage - 1) in data['cleared']


def best(stage):
    return data['best'].get(str(stage))


def record(stage, cleared, score):
    """결과 저장. 최고 기록을 새로 세웠으면 True."""
    if not cleared:
        return False
    if stage not in data['cleared']:
        data['cleared'].append(stage)
        data['cleared'].sort()
    old = best(stage)
    new_best = old is None or score.score > old['score']
    if new_best:
        data['best'][str(stage)] = {'score': score.score, 'accuracy': round(score.accuracy, 1),
                                    'rank': score.rank()}
    save()
    return new_best


load()
