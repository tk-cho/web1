#!/usr/bin/env python3
"""실사 CC0 원음(archive.org) 내려받기 + 필요한 구간만 잘라 `_src/` 만들기.

    python3 fetch_src.py          # 없으면 내려받고 _src/*.wav 생성 (약 120MB 다운로드)

원본: USC Cinema / Sunset Editorial Collection 사운드 테이프 (CC0 1.0)
      https://archive.org/details/GOLD_TAPE_33_Explosions_and_War
      https://archive.org/details/GOLD_TAPE_43_Seismic_Effects
      https://archive.org/details/GOLD_TAPE_15_Tanks_Bulldozers
      https://archive.org/details/GOLD_TAPE_08_09_10_11_Aircraft-Jets
컷 지점(in-point)은 `SOURCES.md` 에 근거와 함께 적어 두었다.
"""
import os
import subprocess
import urllib.parse
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
RAW = os.path.join(HERE, '_raw')
SRC = os.path.join(HERE, '_src')
SR = 48000
UA = 'ProjectCanon-SFX/1.0 (tk.cho6902@gmail.com)'

TRACKS = {
    'GOLD_TAPE_33_Explosions_and_War': [
        'G33-05-Large Gun Firing.flac',
        'G33-02_37mm Anti-Tank Gun.flac',
        'G33-19-Booming Gun and Debris.flac',
        'G33-18-Explosion with Debris.flac',
        'G33-21-Medium Explosion with Debris.flac',
        'G33-16-Explosion with Metallic Debris.flac',
        'G33-09-Explosion with Shell Whine.flac',
    ],
    'GOLD_TAPE_43_Seismic_Effects': [
        'G43-14-25 Distant Explosions.flac',
    ],
    'GOLD_TAPE_15_Tanks_Bulldozers': [
        'G15-21-Light Tank.flac',
        'G15-26-Tanks Close Up.flac',
    ],
    'GOLD_TAPE_08_09_10_11_Aircraft-Jets': [
        'G09-13-Distant Jet Fly By.flac',
    ],
}

# (출력 이름, 원본 파일, 어택 지점(초), 길이(초))
CUTS = [
    ('can_large_a', 'G33-05-Large Gun Firing.flac', 2.33, 1.55),
    ('can_37mm', 'G33-02_37mm Anti-Tank Gun.flac', 8.12, 1.70),
    ('can_37mm_8', 'G33-02_37mm Anti-Tank Gun.flac', 8.12, 1.00),
    ('can_19_2', 'G33-19-Booming Gun and Debris.flac', 2.80, 1.60),
    ('can_19_19', 'G33-19-Booming Gun and Debris.flac', 19.32, 1.50),
    ('can_19_2', 'G33-19-Booming Gun and Debris.flac', 2.80, 1.60),
    ('exp_21_1', 'G33-21-Medium Explosion with Debris.flac', 1.45, 2.30),
    ('exp_18_23', 'G33-18-Explosion with Debris.flac', 23.64, 2.30),
    ('exp_18_1', 'G33-18-Explosion with Debris.flac', 1.84, 1.90),
    ('exp_16_3', 'G33-16-Explosion with Metallic Debris.flac', 3.15, 2.10),
    ('exp_16_9', 'G33-16-Explosion with Metallic Debris.flac', 9.37, 0.60),
    # V3 도탄 — 테이프에 실녹음된 포탄 휘파람(1~4kHz 금속 배음 덩어리). 9.37s 는 금속 파편 타격.
    ('whine_09', 'G33-09-Explosion with Shell Whine.flac', 0.66, 0.50),
    ('distant_43', 'G43-14-25 Distant Explosions.flac', 6.00, 8.00),
    ('eng_light', 'G15-21-Light Tank.flac', 8.00, 8.00),
    ('eng_close', 'G15-26-Tanks Close Up.flac', 60.00, 8.00),
    ('jet_far', 'G09-13-Distant Jet Fly By.flac', 34.00, 6.00),
    ('exp_wiki', 'explosion10.ogg', 0.06, 2.60),
    ('can_koot', 'kootwijk.wav', 17.64, 1.60),
    ('can_koot2', 'kootwijk.wav', 12.16, 1.70),
]


EXTRA = {
    # Wikimedia Commons — 퍼블릭 도메인 폭발음 (단발, 2.7s)
    'explosion10.ogg': 'https://upload.wikimedia.org/wikipedia/commons/3/37/Explosion_10.ogg',
    # radio aporee (archive.org) — 실제 사격장 포성 (퍼블릭 도메인)
    'kootwijk.wav': 'https://archive.org/download/aporee_66300_76660/GunfireatKootwijkBarneveld040620021430521560775766968.wav',
}


def download(item, name):
    dest = os.path.join(RAW, name)
    if os.path.exists(dest) and os.path.getsize(dest) > 20000:
        return dest
    os.makedirs(RAW, exist_ok=True)
    url = f'https://archive.org/download/{item}/' + urllib.parse.quote(name)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    print('downloaded', name, os.path.getsize(dest))
    return dest


def download_extra(name, url):
    dest = os.path.join(RAW, name)
    if os.path.exists(dest) and os.path.getsize(dest) > 20000:
        return dest
    os.makedirs(RAW, exist_ok=True)
    req = urllib.request.Request(url, headers={'User-Agent': UA})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, 'wb') as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    print('downloaded', name, os.path.getsize(dest))
    return dest


def cut(src, name, t, dur):
    dest = os.path.join(SRC, name + '.wav')
    if os.path.exists(dest):
        return dest
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(max(0, t - 0.04)), '-t', str(dur + 0.05),
                          '-i', src, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    import numpy as np
    x = np.frombuffer(raw, dtype=np.float32).astype(np.float64)
    x -= x.mean()
    m = np.abs(x).max() or 1e-9
    x = x / m * 0.95
    pcm = (x * 32767).astype('<i2')
    os.makedirs(SRC, exist_ok=True)
    with wave.open(dest, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    print('cut', name, f'{len(x)/SR:.2f}s')
    return dest


def main():
    by_name = {}
    for item, files in TRACKS.items():
        for n in files:
            by_name[n] = download(item, n)
    for name, url in EXTRA.items():
        by_name[name] = download_extra(name, url)
    for name, fname, t, dur in CUTS:
        cut(by_name[fname], name, t, dur)


if __name__ == '__main__':
    main()
