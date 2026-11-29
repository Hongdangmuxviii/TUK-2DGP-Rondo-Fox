# TUK-2DGP-Rondo-Fox

생상스 「서주와 론도 카프리치오소」로 플레이하는 횡스크롤 리듬 게임 (Python · pico2d, 2D 게임 프로그래밍 텀 프로젝트)

![플레이 화면 예시](docs/images/play_screen_example.png)

*플레이 화면 예시 (시안). F로 위 줄, J로 아래 줄 적을 벰. 판정 위치는 오선 위의 금색 겹세로줄.*

- 세계관·설정: [docs/rondo_fox_world_setting.md](docs/rondo_fox_world_setting.md)
- 에셋 규격: [rondo_fox_assets/ASSETS.md](rondo_fox_assets/ASSETS.md)

## 실행

```
pip install pico2d
python main.py
```

타이틀 화면에서 시작한다. 이야기 모드로 프롤로그 → 1스테이지(서주) → 2스테이지(론도) → 3스테이지(코다) → 엔딩·크레딧까지 이어서 플레이할 수 있고, 클리어한 스테이지는 스테이지 선택에서 바로 고를 수 있다. 설정과 진행 기록은 `save_data.json`에 저장된다.

| 키 | 동작 |
|---|---|
| F | 위 줄 적 베기 |
| J | 아래 줄 적 베기 (롱노트는 끝까지 누르고 있기) |
| ESC / 오른쪽 위 버튼 | 일시정지 (R 다시 시작, S 설정, Q 타이틀로) |
| SPACE / ENTER / 클릭 | 대사 넘기기 (컷신에서 ESC는 장면 건너뛰기) |
| [ / ] | 음악과 노트가 어긋날 때 싱크 보정 (0.01초씩, 설정에 저장) |
| 방향키 / 마우스 | 타이틀·설정 메뉴 이동, 좌우로 설정값 변경 |

## 코드 구성

| 파일 | 내용 |
|---|---|
| main.py | 실행 시작점 (타이틀 화면부터) |
| title_mode.py | 타이틀: 이야기 시작·이어하기·스테이지 선택·설정·끝내기 |
| settings_mode.py | 설정: 음악 음량, 노트 속도, 싱크 보정, 대사 자동 넘기기, 진행 기록 초기화 |
| story_mode.py / credits_mode.py | 이야기 컷신 (프롤로그·스테이지 사이·엔딩), 엔딩 크레딧 |
| story.py | 모든 대사: 컷신, 스테이지 시작 자막, 실패 대사, 랭크별 지휘자 평가 |
| savedata.py | 설정·클리어 기록 저장 (save_data.json) |
| ui.py | 화면들이 같이 쓰는 상자·줄바꿈·무대 꾸미기 |
| game_framework.py / game_world.py | 모드 전환, 레이어별 오브젝트 관리 |
| play_mode.py | 플레이 화면: 채보 읽기, 입력 판정, 클리어·실패 처리 |
| pause_mode.py / result_mode.py | 일시정지, 결과 화면 |
| song.py | 스테이지 정보, 채보 로딩, 음악 시계 |
| fox.py | 여우 상태 기계 (대기·달리기·베기·롱노트·피격·쓰러짐·승리) |
| notes.py | 적(노트)과 롱노트(붙임줄) |
| stage_scene.py | 배경, 오선·판정선, 피트, 지휘자 손 |
| hud.py | HP, 진행도, 점수·정확도, 콤보 |
| effects.py | 타격 이펙트, 판정 글자 |
| assets.py | 이미지·시트·글자 로딩 |
| config.py | 화면 배치, 판정 범위 등 수치 |

## 채보 만들기

2·3스테이지 채보는 원본 MIDI(`rondo_fox_assets/music/midi`)에서 자동으로 만든다. 바이올린이 길게 끄는 음·빠른 음계·피아노 베이스 지속음은 롱노트, 강박·베이스와 겹치는 음·선율 꼭짓점은 단타, 높은 선율은 위 줄(F) / 낮은 선율은 아래 줄(J)로 놓는다. 규칙과 간격 값은 `tools/make_chart.py` 맨 위 `CONFIG`에서 바꾼다.

```
python tools/make_chart.py          # 채보 다시 만들기
python tools/make_chart.py --dry    # 통계만 보기
python tools/chart_view.py stage3_coda   # 마디별 격자로 확인
```

