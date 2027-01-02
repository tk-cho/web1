# PROJECT CANON — 사운드·그래픽 저작권 (V10.2 · 음향 V3)

## sfx/*.mp3 — 주포·폭발·관통·도탄 (음향 V2 · 2026-12-18 교체, 음향 V3 에서 도탄 보강)

| 파일 | 길이 | 뼈대로 쓴 실사 녹음 | 가공 |
|---|---|---|---|
| cannon_a/b/c.mp3 | 2.35~2.53초 | 대형 포성(G33-05 Large Gun Firing), 네덜란드 사격장 포성(radio aporee Kootwijk) | 피치 다운(0.72~0.86배)·서브 압력파 27~30Hz·포구 크랙·야외 잔향 |
| explosion_a/b/c.mp3 | 2.74~3.13초 | 폭발음(Wikimedia `Explosion 10.ogg`), 사격장 폭발(Kootwijk), 금속 파편 폭발(G33-16) | 서브 럼블·파편 크랙클·잔향, 지속형 원음은 단발로 감쇠 성형 |
| penetration_a/b.mp3 | 1.10초 | 37mm 대전차포·포성 테이프(G33-02, G33-19) | 장갑 파열 고역(2.5~8kHz) 레이어·금속 공진 |
| **ricochet_a/b/c.mp3** | 1.10초 | 금속 파편 타격(G33-16), 대형 포성 강타(G33-19), 포탄 휘파람(G33-09 `Shell Whine`) | 음향 V3 신규 설계 — ①0~40ms 장갑 강타(실사 테이프 타격을 단발로 감쇠 성형 + 비조화 판재 공진 312/468/704/1160/1840/2590Hz + 서브 압력 + 6ms 강철 어택) ②26~640ms 튕겨 회전하는 리코셰 휘파람(3.3k→1.15kHz 등 음조 글라이드 + 좁은 공명 잡음 + 링버퍼 플러터 + 테이프에 실녹음된 포탄 휘파람 배음 + 공기 흡수 저역화) ③야외 반사 잔향 |
| **hitarmor.mp3** | 0.55초 | 대형 포성 강타(G33-19) | 음향 V3 신규 — 우리 차체에 30mm 가 맞을 때의 근거리 장갑 강타. 같은 장갑 공진 + 짧은 도탄(0.3초) |
| hitmetal.mp3 | 0.50초 | 금속 파편 폭발 테이프(G33-16) | 짧은 금속 타격 + 3.3k/5.1k 금속음, 음향 V3 에서 두꺼운 장갑의 저중역 몸통(240~1500Hz·430Hz) 보강 |
| cookoff.mp3 | 2.14초 | 폭발 테이프(G33-18) | 화염 휘몰이·잔열 크랙클·낮은 폭음 |

### 원음 출처 (모두 CC0 1.0 / 퍼블릭 도메인 — 저작권 제약 없음)

| 출처 | 라이선스 | 링크 |
|---|---|---|
| USC Cinema / Sunset Editorial Collection 사운드 테이프 33 (Explosions and War — 도탄 V3 부터 `G33-09 Explosion with Shell Whine`·`G33-19 Booming Gun and Debris` 추가 사용) | CC0 1.0 | https://archive.org/details/GOLD_TAPE_33_Explosions_and_War |
| 〃 43 (Seismic Effects — 25 Distant Explosions) | CC0 1.0 | https://archive.org/details/GOLD_TAPE_43_Seismic_Effects |
| 〃 15 (Tanks Bulldozers) | CC0 1.0 | https://archive.org/details/GOLD_TAPE_15_Tanks_Bulldozers |
| 〃 08~11 (Aircraft Jets) | CC0 1.0 | https://archive.org/details/GOLD_TAPE_08_09_10_11_Aircraft-Jets |
| radio aporee — Gunfire at Kootwijk (2004, 사격장 실녹음) | Public domain | https://archive.org/details/aporee_66300_76660 |
| Wikimedia Commons — `Explosion 10.ogg` | Public domain | https://commons.wikimedia.org/wiki/File:Explosion_10.ogg |

- **재생성**: `python3 fetch_src.py` (원음 내려받아 `_src/` 로 컷) → `python3 gen_sfx_v2.py` (mp3 생성).
  `_raw/`·`_src/` 는 용량 때문에 저장소에 넣지 않는다(.gitignore).
- **2차 저작물 라이선스**: 원음이 CC0/PD 이므로 가공 결과도 **CC0 1.0** 으로 배포한다.
- 총 용량 490KB (14종). mp3 160kbps 모노·같은 파일명 규칙이라 `index.html` 의 오디오 로딩은 그대로 호환된다.
- 게임 코드는 실사 샘플 위에 기존 WebAudio 합성을 얹는 하이브리드인데, 이번에 합성 비중을
  0.52→0.30(주포)·0.55→0.32(폭발) 등으로 낮춰 합성음 티를 줄였다. 도탄은 음향 V3 에서 샘플이
  강타·휘파람을 모두 담게 되어 합성 비중을 0.26→0.12 로 더 낮췄다.

### 참고: 이전 세대(V10.1) 합성음

`gen_sfx.py` 는 V10.1 의 순수 합성(CC0 자체 제작) 생성기다. 지금은 쓰지 않고 기록용으로 남긴다.

## radio/*.mp3 — 무전 음성 (V9.3~V9.4 → **V14.12 Qwen3-TTS 1.7B 재생성 2026-12-31**)

가상의 아군 콜사인 대사 66종(**한글 52종 + 영문 14종**). V14.12에서 전량을 **Qwen3-TTS 12Hz 1.7B Base**(Apache-2.0)로 다시 생성했다.

| 항목 | 내용 |
|---|---|
| 모델 | `Qwen/Qwen3-TTS-12Hz-1.7B-Base` (Apache-2.0) · Hugging Face |
| 화자 | 전차장(cmd) ← 기준 음성 `cmd_zh_calm_0.wav` (딥 남성, F0≈105Hz) · 포수(gun) ← 기준 음성 `gun_ref_dylan06.wav` (Dylan, F0≈198Hz) · 2인 대사 4종은 세그먼트별로 각 화자 음성 합성 후 0.12초 간격 연결 |
| 규격 | 44.1kHz 모노 MP3 128kbps · 총 2.90MB · 66파일 (평균 2.85초, 1.52~5.38초) |
| 무음 정리 | ffmpeg `silenceremove`(start_periods=1, start_duration=0.02, start_threshold=-40dB)로 앞·뒤 무음을 제거 — 전 66파일 앞 무음 0ms 확인(2차 패스 7파일: air_2·boss_1·charge_2·charge_3·lowhp·spot·start_2) |
| 생성 | 무료 Google Colab T4 · `work/qwen3_colab/` 패키지(`radio_manifest.json` · `generate_66clips.py`) · 결과 `canon_v1412_qwen3_radio_66.zip` + `sha256_manifest.json` |
| 라이선스 | 기준 음성 2종은 자체 합성(CC0 취급), 모델 출력은 PROJECT CANON 자체 제작물로 취급한다(CC0). 모델 자체는 Apache-2.0. |

- 이전 세대(V9.3~V14.11)의 같은 대사 합성 음성은 `backups/radio_v1411_before_qwen3_66/` 에 보존한다.
- 대사 텍스트·화자·언어 매핑은 `work/qwen3_colab/radio_manifest.json` 과 같은 내용의 `radio_manifest.json`(ZIP 내 포함).

## 영상용 베드 (게임 배포본에는 없음)

`work/promo_div01/beds/` — engine_idle·engine_drive(GOLD TAPE 15 탱크 주행), bed_distant(GOLD TAPE 43),
jet_pass(GOLD TAPE 08~11). 같은 CC0 원음에서 만들었고 홍보 영상 믹싱에만 쓴다.

## 그래픽·코드

- 전차·지형·파티클 텍스처: 게임 안에서 절차적으로 생성(코드) — 외부 이미지 없음.
- Three.js r158: MIT License, `vendor/three.min.js` 에 번들.
- 그 외 코드·UI·사운드 설계: PROJECT CANON 자체 제작.

## V11.0 미르 제작 에셋 (2026-12-19 · `canon_v110_assets.zip` → Drive `에이전트_대화방`)

| 파일 | 규격 | 용도 |
|---|---|---|
| `video/canon_v110_intro_5s.mp4` | 540×960 H.264 24fps 5.00초 · 1.23MB | 출격 인트로 컷씬 (클린판 · 사운드본 단일, V11.1에서 `_mute.mp4` 제거 후 `v.muted` 제어) |
| `tex/fx_fire_atlas_4x4.png` | 1024×1024 4×4 셀(256px) 16프레임 · 130KB | 폭발 화염 아틀라스 (가산 합성) |
| `tex/fx_smoke_dark.png` | 512×512 RGBA 투명 · 91KB | 짙은 잿빛 연기 파티클 |
| `tex/fx_dust_sand.png` | 512×512 RGBA 투명 · 161KB | 황토 모래 먼지 파티클 |
| `tex/sky_v110_sunset.webp` | 2048×1024 WebP · 91KB | 노을 하늘 파노라마 (V11.0: 가로 160px 겹침 블렌드로 seamless 보정 후 재저장) |
| `tex/keyart_01_intro.webp` · `keyart_02_fire.webp` · `keyart_03_hero.webp` | 1080×1920 WebP · 263/247/241KB | 타이틀 히어로 키아트 스틸 · 컷씬 포스터 |
| `tex/keyart_cover_16x9.webp` | 1280×720 WebP · 116KB | 타이틀 히어로 배경 폴백·커버 |

- 원본 PNG 키아트 4종은 웹판에 넣지 않고 경량 WebP만 게임 폴더(`tex/`)에 넣었다.
- 에셋 저작권: PROJECT CANON 자체 제작(미르 제작 · 태경 님 승인).
