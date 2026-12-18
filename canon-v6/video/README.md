# video/ — 출격 인트로 컷씬 (V10.6에서 자리만 만들어 둔 폴더)

`index.html` 은 이 폴더의 파일을 **자산 플래그가 켜져 있을 때만** 요청한다.
지금은 `V110_ASSETS.introVideo = false` 라서 이 폴더가 비어 있어도 404도 콘솔 오류도 나지 않고,
출격하면 기존 3.6초 실시간 시네마틱(`v103BeginIntro`)이 그대로 재생된다.

## 들어올 파일 (미르 제작 → Drive `에이전트_대화방` → 여기에 커밋)

| 파일 | 규격 |
|---|---|
| `canon_v110_intro_5s.mp4` | H.264 · 1080×1920(또는 540×960) · 4~6초 · 1.5MB 이하 · **자막·엔딩 타이틀 없는 클린판** · 사운드 포함(없으면 무음본) |

## 적용 순서 (자산이 도착하면)

1. 위 파일을 이 폴더에 넣고 `git add -f video/canon_v110_intro_5s.mp4` 로 커밋한다(`.gitignore` 는 이 폴더를 막지 않는다).
2. `index.html` 의 `const V110_ASSETS = { introVideo: false, ... }` → `true`.
3. `python3 build_portals.py --check` 로 기본 빌드에 포털 SDK 문자열이 없는지 확인하고,
   `python3 -c "import build_portals as b; print(b.make_itch_zip())"` 로 `dist/canon_v106_itch.zip` 을 새로 만든다.
   ⚠️ `python3 build_portals.py` 를 인자 없이 돌리면 `dist/crazygames`·`dist/poki` 를 다시 쓰므로,
   **CrazyGames 심사 중인 제출 빌드가 바뀐다.** 심사가 끝나기 전에는 반드시 `--check` 또는 위 `make_itch_zip()` 만 쓴다.

## 재생 규칙 (코드에 이미 들어 있음)

- `출격하기` 탭 직후 재생(사용자 제스처 안), `playsinline` + 기본 음소거, 설정의 효과음 볼륨이 0이 아니면 소리 재생 시도.
- 화면 탭·`건너뛰기`·`Esc`/`Space`/`Enter` 로 즉시 스킵.
- 탭 전환·화면 잠금 시 영상만 일시정지, 돌아오면 이어서 재생(전투 일시정지 모달은 띄우지 않는다).
- KO/EN 자막은 HTML 오버레이(영상에 글자가 박히면 EN 전환이 안 되므로 클린판 필수).
- `saveData`(데이터 절약 모드) 또는 `prefers-reduced-motion` 이면 재생하지 않고 기존 시네마틱으로 폴백.
- 재생·디코드 실패 시 조용히 닫고 기존 3.6초 시네마틱으로 폴백.
