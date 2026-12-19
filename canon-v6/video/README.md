# video/ — 출격 인트로 컷씬 (V11.0 적용 완료)

`index.html` 은 이 폴더의 파일을 **자산 플래그가 켜져 있을 때만** 요청한다.
V11.0 부터 `V110_ASSETS.introVideo = true` 이고 아래 두 파일이 들어 있다.
(플래그를 끄면 요청도 404도 없이 출격하면 기존 3.6초 실시간 시네마틱(`v103BeginIntro`)이 재생된다.)

| 파일 | 규격 |
|---|---|
| `canon_v110_intro_5s.mp4` | 540×960 · H.264 High · 24fps · 5.00초 · 1,225,782B · AAC 48kHz 스테레오 · faststart |
| `canon_v110_intro_5s_mute.mp4` | 540×960 · H.264 High · 24fps · 5.00초 · 1,162,946B · 무음(오디오 트랙 없음) · faststart(2026-12-19 `-c copy -movflags +faststart` 재포장) |

- 출처: 미르 제작 `canon_v110_assets.zip` (2026-12-19 Drive `에이전트_대화방`). 자막·엔딩 타이틀 없는 클린판.
- 효과음 설정이 켜져 있으면 사운드본, 꺼져 있으면 무음본을 `<video src>` 로 쓴다.
- 로딩 중·재생 폴백 포스터는 `tex/keyart_01_intro.webp` (CSS 배경).

## 재생 규칙 (코드에 이미 들어 있음)

- `출격하기` 탭 직후 재생(사용자 제스처 안), `playsinline` 기본 음소거(X), 설정의 효과음 볼륨이 0이 아니면 소리 재생 시도.
- 화면 탭·`건너뛰기`·`Esc`/`Space`/`Enter` 로 즉시 스킵.
- 탭 전환·화면 잠금 시 영상만 일시정지, 돌아오면 이어서 재생(전투 일시정지 모달은 띄우지 않는다).
- KO/EN 자막은 HTML 오버레이(영상에 글자가 박히면 EN 전환이 안 되므로 클린판 필수).
- `saveData`(데이터 절약 모드) 또는 `prefers-reduced-motion` 이면 재생하지 않고 기존 시네마틱으로 폴백.
- 재생·디코드 실패 시 조용히 닫고 기존 3.6초 시네마틱으로 폴백.

## Zip 생성

`python3 -c "import build_portals as b; print(b.make_itch_zip())"` → `dist/canon_v110_itch.zip` (index.html + vendor/ + radio/ + sfx/ + tex/ + video/).
⚠️ `python3 build_portals.py` 를 인자 없이 돌리면 `dist/crazygames`·`dist/poki` 를 다시 쓴다 — CrazyGames 심사 빌드(V9.6)가 바뀌므로 반드시 `--check` 또는 `make_itch_zip()` 만 쓴다.
