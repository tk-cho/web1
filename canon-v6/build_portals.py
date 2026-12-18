#!/usr/bin/env python3
"""canon-v6 포털 제출용 분리 빌드 생성기 (V10.3)

기본 canon-v6/index.html 은 어떤 포털 SDK 문자열도 담지 않는 순수 독립(Standalone) 빌드다
(GitHub Pages 라이브 · CrazyGames Basic Launch 무SDK 제출용).
이 스크립트가 포털별 SDK <script> 와 window.__PORTAL_ADAPTER__ 만 덧붙여
dist/crazygames/index.html, dist/poki/index.html 을 만든다.

    python3 build_portals.py            # 두 빌드 생성 + 검증 요약
    python3 build_portals.py poki       # 한 포털만
    python3 build_portals.py --check    # 기본 빌드에 포털 SDK 문자열이 없는지 검사만

빌드 결과는 canon-v6/dist/ 아래에 vendor/·radio/ 를 함께 복사해 자체 완결 폴더가 된다
(포털 업로드용 zip 의 뿌리로 그대로 쓰면 된다).
"""
import json
import os
import re
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, 'index.html')
DIST = os.path.join(HERE, 'dist')

MARK = '<!-- __PORTAL_SDK__ -->'

CRAZYGAMES = """<!-- CrazyGames 분리 빌드: SDK + 어댑터 (기본 빌드에는 이 블록이 없다) -->
<script src="https://sdk.crazygames.com/crazygames-sdk-v3.js"></script>
<script>
window.__PORTAL_ADAPTER__ = {
  kind: 'crazygames',
  init: function () {
    try {
      if (!window.CrazyGames || !window.CrazyGames.SDK) return;
      var p = window.CrazyGames.SDK.init && window.CrazyGames.SDK.init();
      if (p && p.catch) p.catch(function () {});
    } catch (e) {}
  },
  showRewarded: function (reason, finish) {
    try {
      if (!window.CrazyGames || !window.CrazyGames.SDK) return finish(false);
      window.CrazyGames.SDK.ad.requestAd('rewarded', {
        adStarted: function () {},
        adFinished: function () { finish(true); },
        adError: function () { finish(false); }
      });
    } catch (e) { finish(false); }
  },
  portal: function (ev) {
    try {
      var g = window.CrazyGames && window.CrazyGames.SDK && window.CrazyGames.SDK.game;
      if (!g) return;
      if (ev === 'start' && g.gameplayStart) g.gameplayStart();
      else if (ev === 'stop' && g.gameplayStop) g.gameplayStop();
      else if (ev === 'happy' && g.happytime) g.happytime();
    } catch (e) {}
  }
  // interstitial 없음 — CrazyGames Basic Launch 는 스테이지 사이 강제 광고를 넣지 않는다
};
</script>
"""

POKI = """<!-- Poki 분리 빌드: SDK + 어댑터 (기본 빌드에는 이 블록이 없다) -->
<script src="https://game-cdn.poki.com/scripts/v2/poki-sdk.js"></script>
<script>
window.__PORTAL_ADAPTER__ = {
  kind: 'poki',
  init: function () {
    try {
      if (!window.PokiSDK) return;
      var p = window.PokiSDK.init();
      if (p && p.then) p.then(function () { try { window.PokiSDK.gameLoadingFinished(); } catch (e) {} })
                       .catch(function () {});
      else if (window.PokiSDK.gameLoadingFinished) window.PokiSDK.gameLoadingFinished();
    } catch (e) {}
  },
  showRewarded: function (reason, finish) {
    try {
      if (!window.PokiSDK) return finish(false);
      Promise.resolve(window.PokiSDK.rewardedBreak()).then(function (ok) { finish(!!ok); })
        .catch(function () { finish(false); });
    } catch (e) { finish(false); }
  },
  portal: function (ev) {
    try {
      if (!window.PokiSDK) return;
      if (ev === 'start' && window.PokiSDK.gameplayStart) window.PokiSDK.gameplayStart();
      else if (ev === 'stop' && window.PokiSDK.gameplayStop) window.PokiSDK.gameplayStop();
    } catch (e) {}
  },
  // Poki 심사 요건: 스테이지 사이 commercialBreak
  interstitial: function (reason, done) {
    try {
      if (!window.PokiSDK || !window.PokiSDK.commercialBreak) return done();
      window.PokiSDK.gameplayStop();
      Promise.resolve(window.PokiSDK.commercialBreak())
        .then(function () { try { window.PokiSDK.gameplayStart(); } catch (e) {} done(); })
        .catch(function () { done(); });
    } catch (e) { done(); }
  }
};
</script>
"""

PORTALS = {'crazygames': CRAZYGAMES, 'poki': POKI}


def check_base(html):
    """기본 빌드에 포털 SDK 직접 참조가 없어야 한다."""
    return {
        'CrazyGames': html.count('CrazyGames'),
        'PokiSDK': html.count('PokiSDK'),
        'Poki': html.count('Poki'),
        'commercialBreak': html.count('commercialBreak'),
        '__PORTAL_ADAPTER__': html.count('__PORTAL_ADAPTER__'),
    }


def build(portal):
    html = open(SRC, encoding='utf-8').read()
    inject = PORTALS[portal]
    if '</head>' not in html:
        raise SystemExit('index.html 에 </head> 가 없다')
    out_html = html.replace('</head>', inject + '</head>', 1)
    out_dir = os.path.join(DIST, portal)
    if os.path.isdir(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    # three.js 번들·무전 클립·실사 효과음(sfx)·생성 텍스처(tex)·인트로 컷씬(video)을 함께 복사
    #   — 포털 업로드 zip 이 자체 완결이 되게. `_raw/`·`_src/`(원음 테이프 85MB)·`.tmp_wav/` 는 제외한다
    for sub in ('vendor', 'radio', 'sfx', 'tex', 'video'):
        src = os.path.join(HERE, sub)
        if os.path.isdir(src):
            shutil.copytree(src, os.path.join(out_dir, sub), ignore=shutil.ignore_patterns('_*', '.*'))
    open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8').write(out_html)
    size = sum(os.path.getsize(os.path.join(dp, f))
               for dp, _, fns in os.walk(out_dir) for f in fns)
    return out_dir, size


def make_itch_zip():
    """itch.io 업로드용 독립 빌드 ZIP — index.html(기본 standalone) + vendor/ + radio/ + sfx/ + tex/ (+ video/) 를 루트에 담는다."""
    zip_path = os.path.join(DIST, 'canon_v106_itch.zip')
    os.makedirs(DIST, exist_ok=True)
    n = 0
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(SRC, 'index.html'); n += 1
        for sub in ('vendor', 'radio', 'sfx', 'tex', 'video'):
            d = os.path.join(HERE, sub)
            if not os.path.isdir(d):
                continue
            for dp, dns, fns in os.walk(d):
                dns[:] = [x for x in dns if not x.startswith('_') and not x.startswith('.')]
                for f in sorted(fns):
                    if f.startswith('.') or not f.lower().endswith(('.mp3', '.js', '.webp', '.png', '.mp4', '.webm')):
                        continue                      # 원음(_raw/_src)·생성 스크립트·임시 wav 는 ZIP 에 넣지 않는다 (V10.6: .mp4/.webm 인터록 예고편 허용)
                    full = os.path.join(dp, f)
                    z.write(full, os.path.relpath(full, HERE)); n += 1
    return zip_path, n, os.path.getsize(zip_path)


def main():
    base = open(SRC, encoding='utf-8').read()
    base_check = check_base(base)
    print('[기본 빌드] index.html 포털 SDK 문자열:', json.dumps(base_check, ensure_ascii=False))
    bad = base_check['CrazyGames'] + base_check['PokiSDK'] + base_check['Poki'] + base_check['commercialBreak']
    if bad:
        print('  ✗ 기본 빌드에 포털 SDK 참조가 남아 있다 — 분리 실패')
        if '--check' in sys.argv:
            return 1
    else:
        print('  ✓ 기본 빌드 포털 SDK 참조 0건')

    if '--check' in sys.argv:
        return 0

    targets = [a for a in sys.argv[1:] if a in PORTALS] or list(PORTALS)
    rc = 0
    for portal in targets:
        out_dir, size = build(portal)
        html = open(os.path.join(out_dir, 'index.html'), encoding='utf-8').read()
        chk = {
            'CrazyGames': html.count('CrazyGames'),
            'PokiSDK': html.count('PokiSDK'),
            'commercialBreak': html.count('commercialBreak'),
            '__PORTAL_ADAPTER__': html.count('__PORTAL_ADAPTER__'),
        }
        print(f'\n[{portal}] {out_dir}')
        print('  문자열:', json.dumps(chk, ensure_ascii=False))
        print(f'  크기: {size/1024/1024:.2f} MB (vendor·radio 포함)')
        # 한 빌드에 두 포털 SDK 가 섞이면 실패
        if portal == 'crazygames' and (chk['PokiSDK'] or chk['commercialBreak']):
            print('  ✗ CrazyGames 빌드에 Poki 참조가 섞였다'); rc = 1
        if portal == 'poki' and (chk['CrazyGames'] or not chk['commercialBreak']):
            print('  ✗ Poki 빌드에 CrazyGames 참조가 있거나 commercialBreak 가 없다'); rc = 1
        if chk['__PORTAL_ADAPTER__'] < 2:
            print('  ✗ 어댑터 주입 확인 실패'); rc = 1
        if size > 50 * 1024 * 1024:
            print('  ✗ 50MB 초과 (Basic Launch 제한)'); rc = 1
    if rc == 0 and targets:
        zp, zn, zsz = make_itch_zip()
        print(f'\n[itch.io ZIP] {zp}')
        print(f'  파일 {zn}개 · {zsz/1024/1024:.2f} MB (index.html + vendor/ + radio/ + sfx/ + tex/ + video/)')
    print('\n완료' if rc == 0 else '\n실패 항목 있음')
    return rc


if __name__ == '__main__':
    sys.exit(main())
