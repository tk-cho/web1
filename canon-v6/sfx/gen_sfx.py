#!/usr/bin/env python3
"""PROJECT CANON V10.1 — 실사 주포/폭발/관통/도탄 사운드 생성기 (CC0, 자체 합성)

외부 음원을 받아 쓰지 않고 numpy/scipy 로 직접 합성한다. 결과물은 public domain (CC0 1.0)
으로 취급한다 — 이 스크립트가 원본이고, 다시 돌리면 같은 설계의 음원이 재생성된다.

    python3 gen_sfx.py            # sfx/*.mp3 전체 생성 (44.1kHz mono, 160kbps)
    python3 gen_sfx.py cannon     # 이름에 'cannon' 이 들어간 것만

설계 원칙 (폰 스피커 대응)
  · 80~250Hz 펀치를 별도 레이어로 확실히 넣는다 (폰 스피커가 재생하는 대역)
  · 2.5~6kHz 금속 파쇄/도탄 고역을 살려 저음만 뭉개지는 소리를 피한다
  · 각 음원은 3ms 페이드 인/아웃, 피크 -0.6dBFS, 라우드니스는 종류별로 다르게(주포>폭발>관통>도탄)
"""
import numpy as np
import os
import subprocess
import sys
from scipy.signal import butter, sosfilt

SR = 44100
OUT = os.path.dirname(os.path.abspath(__file__))
TMP = os.path.join(OUT, '.tmp_wav')


# ----------------------------------------------------------------------------- 기본 도구
def n_of(sec):
    return int(SR * sec)


def rng(seed):
    return np.random.default_rng(seed)


def bp(x, lo, hi, order=2):
    sos = butter(order, [max(20, lo) / (SR / 2), min(hi, SR / 2 - 200) / (SR / 2)], btype='band', output='sos')
    return sosfilt(sos, x)


def lp(x, fc, order=2):
    sos = butter(order, min(fc, SR / 2 - 200) / (SR / 2), btype='low', output='sos')
    return sosfilt(sos, x)


def hp(x, fc, order=2):
    sos = butter(order, max(20, fc) / (SR / 2), btype='high', output='sos')
    return sosfilt(sos, x)


def noise(sec, seed):
    return rng(seed).standard_normal(n_of(sec))


def sweep(f0, f1, sec, curve=2.2):
    """지수적으로 떨어지는(또는 오르는) 주파수 궤적의 위상 누적."""
    n = n_of(sec)
    k = np.linspace(0.0, 1.0, n)
    f = f0 * (f1 / f0) ** (k ** (1.0 / curve))
    return np.cumsum(f) / SR * 2 * np.pi


def tone(freq_phase, sec=None):
    return np.sin(freq_phase)


def env_ad(n, attack, decay, curve=2.0, hold=0.0):
    """attack 초 동안 1.0 까지, hold 유지, 그 뒤 decay 초에 걸쳐 지수 감쇠."""
    e = np.zeros(n)
    na, nh, nd = n_of(attack), n_of(hold), max(1, n - n_of(attack) - n_of(hold))
    na = min(na, n)
    if na:
        e[:na] = np.linspace(0, 1, na) ** 0.7
    if nh:
        e[na:na + nh] = 1.0
    start = na + nh
    if start < n:
        t = np.linspace(0, 1, nd)
        e[start:start + nd] = (1.0 - t) ** curve
    return e


def add(dst, src, at=0.0, gain=1.0):
    i = n_of(at)
    n = min(len(src), len(dst) - i)
    if n > 0:
        dst[i:i + n] += src[:n] * gain
    return dst


def soft(x, drive=1.6):
    return np.tanh(x * drive) / np.tanh(drive)


def finish(x, peak=0.86, rms=None, fade=0.003, lowcut=45):
    x = np.nan_to_num(x)
    x = hp(lp(x, 15000), lowcut)
    nf = n_of(fade)
    if len(x) > 2 * nf:
        x[:nf] *= np.linspace(0, 1, nf)
        x[-nf:] *= np.linspace(1, 0, nf)
    if rms:
        cur = np.sqrt(np.mean(x ** 2)) or 1e-9
        x = x * (rms / cur)
    m = np.max(np.abs(x)) or 1e-9
    return x * (peak / m)


# ----------------------------------------------------------------------------- 개별 음원 설계
def cannon(seed=1, tail=2.35):
    """120mm 활강포 발사 — 저역 펀치(80~250Hz) + 포구 크랙 + 본체 포성 + 금속 링 + 원거리 잔향."""
    n = n_of(tail)
    out = np.zeros(n)
    r = rng(seed)

    # (1) 가슴을 때리는 서브 — 190Hz → 44Hz 로 떨어지는 사인
    sub = tone(sweep(196, 44, 0.75, 1.6)) * env_ad(n_of(0.75), 0.004, 0.75, 2.6)
    add(out, sub, 0.0, 0.95)
    # (2) 80~250Hz 펀치 — 폰 스피커가 실제로 내는 "쿵"
    p1 = tone(sweep(242, 96, 0.30, 1.3)) * env_ad(n_of(0.30), 0.003, 0.30, 3.0)
    add(out, p1, 0.0, 0.72)
    p2 = tone(sweep(160, 82, 0.55, 1.8)) * env_ad(n_of(0.55), 0.006, 0.55, 2.2)
    add(out, p2, 0.01, 0.48)
    # (3) 포구 크랙 — 3kHz 대역 노이즈 폭발 (짧고 단단)
    crk = hp(noise(0.09, seed + 11), 1600) * env_ad(n_of(0.09), 0.0015, 0.09, 3.4)
    add(out, crk, 0.0, 0.85)
    crk2 = bp(noise(0.16, seed + 12), 2400, 6200) * env_ad(n_of(0.16), 0.001, 0.16, 3.0)
    add(out, crk2, 0.002, 0.55)
    # (4) 본체 포성 — 3.5k → 120Hz 로 쓸려 내려가는 노이즈
    body = noise(1.15, seed + 13)
    body = hp(body, 70)
    seg = np.linspace(0, 1, len(body))
    body = body * (1 - seg * 0.55)
    body = lp(body, 3200) * 0.55 + lp(body, 700) * 0.45
    add(out, body * env_ad(n_of(1.15), 0.012, 1.15, 2.4), 0.0, 0.85)
    # 압력이 빠져나가는 저역 노이즈 (펑 하고 퍼지는 공기)
    air = lp(noise(1.5, seed + 14), 240) * env_ad(n_of(1.5), 0.05, 1.5, 2.0)
    add(out, air, 0.02, 0.42)
    # (5) 금속 링 — 포신·포탑이 울리는 1.2k/2.6k 공진
    for f, g, d in ((1180, 0.13, 0.55), (2640, 0.08, 0.4), (780, 0.09, 0.7)):
        ring = tone(2 * np.pi * f * np.arange(n_of(d)) / SR) * env_ad(n_of(d), 0.002, d, 3.2)
        ring += 0.4 * tone(2 * np.pi * f * 1.004 * np.arange(n_of(d)) / SR) * env_ad(n_of(d), 0.002, d, 3.2)
        add(out, bp(ring, f * 0.8, f * 1.3) if False else ring, 0.006, g)
    # (6) 원거리 잔향 — 산악 지형에 되돌아오는 포성
    tl = bp(noise(1.9, seed + 15), 180, 900) * env_ad(n_of(1.9), 0.28, 1.6, 1.6)
    add(out, tl, 0.18, 0.30)
    # (7) 약실 금속 클랭크 (발사 직후 기계음)
    for at, f, g in ((0.075, 2400, 0.10), (0.135, 3400, 0.07)):
        cl = bp(noise(0.05, seed + int(f)), f * 0.7, f * 1.5) * env_ad(n_of(0.05), 0.001, 0.05, 3.0)
        add(out, cl, at, g)
    return finish(soft(out, 1.35), rms=0.20)


def explosion(seed=3, tail=2.9):
    """적 전차 격파 유폭 — 저역 럼블 + 서브 + 180~420Hz 펀치 + 금속 파쇄 + 파편 잔열."""
    n = n_of(tail)
    out = np.zeros(n)
    r = rng(seed)

    # (1) 저역 럼블
    rum = noise(1.7, seed + 21)
    add(out, hp(lp(rum, 170), 60) * env_ad(n_of(1.7), 0.008, 1.7, 2.2), 0.0, 0.26)
    # (2) 서브 — 104 → 19Hz (헤드폰·서브우퍼용, 폰 스피커 대역이 아니라 낮게)
    add(out, tone(sweep(108, 19, 1.7, 1.7)) * env_ad(n_of(1.7), 0.006, 1.7, 2.4), 0.0, 0.14)
    # (3) 180~420Hz 펀치 2겹 (폰 스피커가 실제로 내는 "쿵")
    add(out, tone(sweep(430, 178, 0.20, 1.2)) * env_ad(n_of(0.20), 0.003, 0.20, 3.0), 0.0, 1.00)
    add(out, tone(sweep(310, 186, 0.34, 1.5)) * env_ad(n_of(0.34), 0.006, 0.34, 2.4), 0.004, 1.05)
    add(out, tone(sweep(238, 96, 0.26, 1.3)) * env_ad(n_of(0.26), 0.003, 0.26, 2.8), 0.002, 0.62)
    # (4) 금속 파쇄 크랙 — 고역 어택 (2.6k~7k)
    add(out, bp(noise(0.20, seed + 22), 2600, 7200) * env_ad(n_of(0.20), 0.001, 0.20, 3.2), 0.0, 1.00)
    add(out, hp(noise(0.10, seed + 23), 1500) * env_ad(n_of(0.10), 0.001, 0.10, 3.6), 0.003, 0.72)
    # (5) 강판이 찢어지는 공진 링 (1.8k → 1.1k)
    ring = tone(sweep(1880, 1120, 0.42, 1.2)) * env_ad(n_of(0.42), 0.003, 0.42, 2.6)
    add(out, ring, 0.01, 0.38)
    # (6) 몸통 노이즈 — 420 → 180Hz 밴드가 쓸려 내려간다
    bn = bp(noise(0.55, seed + 24), 150, 900) * env_ad(n_of(0.55), 0.004, 0.55, 2.2)
    add(out, bn, 0.0, 0.62)
    # (6-b) 중역 몸통 — 폰 스피커에서 "펑"의 두께를 만든다
    add(out, bp(noise(0.7, seed + 26), 300, 1100) * env_ad(n_of(0.7), 0.004, 0.7, 2.0), 0.0, 0.55)
    # (7) 파편 잔열 — 불규칙 크래클
    cr = np.zeros(n)
    t = 0.12
    while t < 2.2:
        d = 0.05 + r.random() * 0.05
        burst = hp(noise(d, int(seed * 100 + t * 1000)), 1200 + r.random() * 3000)
        cr = add(cr, burst * env_ad(n_of(d), 0.001, d, 3.0), t, 0.10 + r.random() * 0.13)
        t += 0.045 + r.random() * 0.17
    add(out, cr, 0.0, 1.0)
    # (8) 먼 잔향
    add(out, bp(noise(1.6, seed + 25), 260, 1400) * env_ad(n_of(1.6), 0.3, 1.3, 1.5), 0.35, 0.18)
    return finish(soft(out, 1.45), rms=0.21)


def penetration(seed=5, tail=1.05):
    """관통 — 장갑이 찢어지고 스폴이 튀는 소리 (금속 파열 고역 + 둔탁한 저역)."""
    n = n_of(tail)
    out = np.zeros(n)

    # (1) 타격 어택
    add(out, hp(noise(0.03, seed + 31), 2200) * env_ad(n_of(0.03), 0.0008, 0.03, 3.6), 0.0, 0.9)
    # (2) 장갑 파열 — 3.2k → 700Hz 밴드 노이즈
    sh = noise(0.34, seed + 32)
    sh = bp(sh, 700, 4200) * env_ad(n_of(0.34), 0.002, 0.34, 2.4)
    add(out, sh, 0.0, 0.7)
    # (3) 둔탁한 저역 — 200 → 62Hz
    add(out, tone(sweep(208, 62, 0.30, 1.4)) * env_ad(n_of(0.30), 0.003, 0.30, 2.6), 0.0, 0.6)
    # (4) 장갑판 금속 공진 — 1.3k / 2.7k / 4.1k
    for f, g, d in ((1320, 0.16, 0.55), (2680, 0.11, 0.42), (4120, 0.06, 0.3)):
        add(out, tone(2 * np.pi * f * np.arange(n_of(d)) / SR) * env_ad(n_of(d), 0.002, d, 3.0), 0.004, g)
    # (5) 파편(스폴) 튀는 작은 금속음
    r = rng(seed + 33)
    for _ in range(7):
        at = 0.03 + r.random() * 0.25
        f = 1800 + r.random() * 3600
        d = 0.05 + r.random() * 0.06
        add(out, bp(noise(d, int(f)), f * 0.85, f * 1.2) * env_ad(n_of(d), 0.001, d, 3.0), at, 0.10)
    return finish(soft(out, 1.3), rms=0.13)


def ricochet(seed=7, tail=1.15):
    """도탄 — 쨍 하고 튕겨 나가며 음이 꺾여 사라지는 금속음."""
    n = n_of(tail)
    out = np.zeros(n)

    # (1) 초기 타격 클랭크
    add(out, bp(noise(0.05, seed + 41), 2600, 8000) * env_ad(n_of(0.05), 0.0008, 0.05, 3.4), 0.0, 0.75)
    # (2) 휘파람 — 2900 → 780Hz, 살짝 흔들리는 비브라토
    d = 0.72
    t = np.arange(n_of(d)) / SR
    ph = np.cumsum(2900 * (0.27 ** (np.linspace(0, 1, n_of(d)) ** 0.9))) / SR * 2 * np.pi
    wh = np.sin(ph + 0.6 * np.sin(2 * np.pi * 17 * t)) * env_ad(n_of(d), 0.002, d, 2.2)
    add(out, wh, 0.006, 0.40)
    # (3) 배음 두 겹 (금속이 같이 튀는 느낌)
    for f0, f1, g in ((3900, 1450, 0.16), (5200, 2100, 0.10)):
        ph2 = np.cumsum(f0 * ((f1 / f0) ** np.linspace(0, 1, n_of(d)))) / SR * 2 * np.pi
        add(out, np.sin(ph2) * env_ad(n_of(d), 0.002, d, 2.6), 0.008, g)
    # (3-b) 짧은 저역 울림 — 폰 스피커에서도 도탄이 '퉁' 하고 들리게
    add(out, tone(sweep(300, 168, 0.12, 1.2)) * env_ad(n_of(0.12), 0.002, 0.12, 2.6), 0.004, 0.24)
    # (4) 짧은 잔향
    add(out, bp(noise(0.6, seed + 42), 900, 5000) * env_ad(n_of(0.6), 0.02, 0.55, 2.2), 0.02, 0.10)
    return finish(soft(out, 1.2), rms=0.10)


def hitmetal(seed=9, tail=0.52):
    """일반 피탄 — 짧고 날카로운 금속 타격 (격파·관통과 구분되는 가벼운 소리)."""
    n = n_of(tail)
    out = np.zeros(n)
    add(out, hp(noise(0.02, seed + 51), 2500) * env_ad(n_of(0.02), 0.0006, 0.02, 3.6), 0.0, 0.85)
    add(out, bp(noise(0.12, seed + 52), 2200, 7000) * env_ad(n_of(0.12), 0.001, 0.12, 3.0), 0.0, 0.5)
    add(out, tone(sweep(2150, 1280, 0.10, 1.2)) * env_ad(n_of(0.10), 0.001, 0.10, 2.8), 0.0, 0.22)
    add(out, tone(sweep(230, 150, 0.07, 1.2)) * env_ad(n_of(0.07), 0.002, 0.07, 2.6), 0.0, 0.25)
    for f, g, d in ((3100, 0.10, 0.26), (4700, 0.06, 0.18)):
        add(out, tone(2 * np.pi * f * np.arange(n_of(d)) / SR) * env_ad(n_of(d), 0.001, d, 3.0), 0.002, g)
    return finish(soft(out, 1.25), rms=0.09)


def cookoff(seed=11, tail=2.1):
    """유폭 화염 기둥 — 치솟는 화염의 휘몰이 + 낮게 깔리는 폭음 + 타닥거리는 잔열."""
    n = n_of(tail)
    out = np.zeros(n)
    r = rng(seed)

    # (1) 화염 휘몰이 — 400 → 3200Hz 밴드가 위로 솟는다
    w = noise(1.1, seed + 61)
    seg = np.linspace(0, 1, len(w))
    band_lo = 300 + 900 * seg
    w1 = bp(w, 250, 1500) * (1 - seg * 0.7)
    w2 = bp(w, 1200, 4200) * seg
    add(out, (w1 + w2) * env_ad(n_of(1.1), 0.06, 1.0, 1.8), 0.02, 0.95)
    add(out, bp(noise(0.9, seed + 63), 2200, 6500) * env_ad(n_of(0.9), 0.03, 0.9, 2.0), 0.03, 0.30)
    # (2) 낮은 폭음
    add(out, tone(sweep(150, 40, 1.3, 1.6)) * env_ad(n_of(1.3), 0.01, 1.3, 2.2), 0.0, 0.34)
    add(out, lp(noise(1.2, seed + 62), 300) * env_ad(n_of(1.2), 0.02, 1.2, 2.0), 0.0, 0.30)
    # (3) 타닥거리는 잔열
    cr = np.zeros(n)
    t = 0.1
    while t < 1.7:
        d = 0.03 + r.random() * 0.04
        burst = hp(noise(d, int(seed * 77 + t * 900)), 900 + r.random() * 2800)
        cr = add(cr, burst * env_ad(n_of(d), 0.001, d, 3.0), t, 0.08 + r.random() * 0.10)
        t += 0.04 + r.random() * 0.12
    add(out, cr, 0.0, 1.0)
    return finish(soft(out, 1.4), rms=0.16)


# ----------------------------------------------------------------------------- 쓰기
SPECS = [
    ('cannon_a', lambda: cannon(1)), ('cannon_b', lambda: cannon(2, tail=2.5)),
    ('cannon_c', lambda: cannon(12, tail=2.25)),
    ('explosion_a', lambda: explosion(3)), ('explosion_b', lambda: explosion(4, tail=3.1)),
    ('explosion_c', lambda: explosion(13, tail=2.7)),
    ('penetration_a', lambda: penetration(5)), ('penetration_b', lambda: penetration(6)),
    ('ricochet_a', lambda: ricochet(7)), ('ricochet_b', lambda: ricochet(8)),
    ('hitmetal', lambda: hitmetal(9)),
    ('cookoff', lambda: cookoff(11)),
]


def wav_write(path, x):
    import wave
    pcm = np.clip(x, -1, 1)
    pcm = (pcm * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else ''
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    total = 0
    for name, fn in SPECS:
        if only and only not in name:
            continue
        x = fn()
        wv = os.path.join(TMP, name + '.wav')
        mp3 = os.path.join(OUT, name + '.mp3')
        wav_write(wv, x)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wv,
                        '-codec:a', 'libmp3lame', '-b:a', '160k', '-ar', str(SR), '-ac', '1',
                        '-write_xing', '0', mp3], check=True)
        size = os.path.getsize(mp3)
        total += size
        print(f'{name:14s} {len(x)/SR:4.2f}s  {size/1024:6.1f} KB')
    try:
        for f in os.listdir(TMP):
            os.remove(os.path.join(TMP, f))
        os.rmdir(TMP)
    except OSError:
        pass
    print(f'총 {total/1024:.1f} KB')


if __name__ == '__main__':
    main()
