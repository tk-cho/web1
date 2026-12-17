#!/usr/bin/env python3
"""PROJECT CANON V10.3 — 실사(CC0) 전장 음향 빌더

`_src/*.wav` 에 잘라 둔 CC0 실사 녹음(USC Cinema / Sunset Editorial Collection,
radio aporee — `fetch_src.py` 가 archive.org 에서 받아 자른다)을 뼈대로 삼고,
서브 베이스 압력파·멀티밴드 컴프레션·야외 잔향을 얹어 `*.mp3` 를 만든다.

    python3 gen_sfx_v2.py            # sfx/*.mp3 전체
    python3 gen_sfx_v2.py cannon     # 이름에 cannon 이 들어간 것만
    python3 gen_sfx_v2.py --video    # 영상용 베드(engine/distant/jet)

산출물 라이선스: 원음 CC0 + 자체 가공 → CC0 1.0. 출처는 ../SOURCES.md 참고.
"""
import os
import subprocess
import sys
import wave
from math import gcd

import numpy as np
from scipy.signal import butter, sosfilt, resample_poly, lfilter

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '_src')
TMP = os.path.join(HERE, '.tmp_wav')


# --------------------------------------------------------------------- 기본 도구
def n_of(sec):
    return int(SR * sec)


def rng(seed):
    return np.random.default_rng(seed)


def bp(x, lo, hi, order=2):
    lo = max(20, lo) / (SR / 2)
    hi = min(hi, SR / 2 - 200) / (SR / 2)
    return sosfilt(butter(order, [lo, hi], btype='band', output='sos'), x)


def lp(x, fc, order=2):
    return sosfilt(butter(order, min(fc, SR / 2 - 200) / (SR / 2), btype='low', output='sos'), x)


def hp(x, fc, order=2):
    return sosfilt(butter(order, max(20, fc) / (SR / 2), btype='high', output='sos'), x)


def read_wav(path):
    with wave.open(path, 'rb') as w:
        assert w.getnchannels() == 1 and w.getsampwidth() == 2
        data = np.frombuffer(w.readframes(w.getnframes()), dtype='<i2').astype(np.float64) / 32768.0
    return data


def load_src(name):
    return read_wav(os.path.join(SRC, name + '.wav'))


def noise(sec, seed):
    return rng(seed).standard_normal(n_of(sec))


def fit(x, sec, tail_fade=0.18):
    """길이 맞추기 — 모자라면 0 을 채우고, 넘치면 끝을 부드럽게 감쇠해 자른다."""
    n = n_of(sec)
    if len(x) >= n:
        x = x[:n].copy()
    else:
        x = np.concatenate([x, np.zeros(n - len(x))])
    nf = min(int(n_of(tail_fade)), n // 2)
    if nf > 4:
        x[-nf:] *= np.cos(np.linspace(0, np.pi / 2, nf)) ** 1.6
    return x


def place(dst, src, at=0.0, gain=1.0):
    i = n_of(at)
    if i >= len(dst):
        return dst
    n = min(len(src), len(dst) - i)
    dst[i:i + n] += src[:n] * gain
    return dst


def env_exp(sec, attack=0.002, curve=2.0, seed=None):
    n = n_of(sec)
    t = np.linspace(0, 1, n)
    e = (1 - t) ** curve
    if seed is not None:
        r = rng(seed)
        e = e * (1.0 + 0.10 * np.sin(2 * np.pi * (1.5 + r.random() * 2) * t * 3 + r.random() * 6))
    na = max(1, n_of(attack))
    e[:na] *= np.linspace(0, 1, na) ** 1.4
    return e


def sweep(f0, f1, sec, curve=1.8):
    n = n_of(sec)
    k = np.linspace(0, 1, n)
    f = f0 * (f1 / f0) ** (k ** (1.0 / curve))
    return np.cumsum(f) / SR * 2 * np.pi


def blast_shape(x, hold=0.06, tau=0.55):
    """지속형 녹음을 '한 방'으로 다듬는다 — 어택 뒤를 지수로 감쇠."""
    t = np.arange(len(x)) / SR
    return x * np.where(t < hold, 1.0, np.exp(-(t - hold) / tau))


def pitch_shift(x, ratio):
    """ratio<1 → 낮고 길게 (단순 폴리위상 리샘플)."""
    up = int(round(1000 * ratio))
    down = 1000
    g = gcd(up, down)
    return resample_poly(x, up // g, down // g)


def reverb(x, rt=0.9, predelay=0.012, wet=1.0, cutoff=4200, seed=1):
    """짧은 야외 잔향 — 감쇠 노이즈 IR. 반환 길이는 x + rt."""
    irn = n_of(rt)
    r = rng(seed)
    t = np.linspace(0, 1, irn)
    ir = r.standard_normal(irn) * (1 - t) ** 2.6
    ir = lp(ir, cutoff) * 0.8 + lp(ir, 320) * 0.6
    ir[:n_of(0.003)] *= np.linspace(0, 1, n_of(0.003))
    ir /= np.sqrt((ir ** 2).sum()) + 1e-9
    y = np.concatenate([x, np.zeros(irn)])
    wet_sig = np.convolve(y, ir)[:len(y)] * 0.55
    pd = n_of(predelay)
    if pd:
        wet_sig = np.concatenate([np.zeros(pd), wet_sig[:-pd]])
    dry = np.concatenate([x, np.zeros(irn)])
    return dry * (1 - 0.35 * wet) + wet_sig * wet


def lr_lp(x, fc, order=2):
    return lp(lp(x, fc, order), fc, order)


def lr_hp(x, fc, order=2):
    return hp(hp(x, fc, order), fc, order)


def split3(x, f1=200.0, f2=2200.0):
    """Linkwitz-Riley 3분할 — 합이 원음과 같다(크로스오버 딥 없음)."""
    low = lr_lp(x, f1)
    high = lr_hp(x, f2)
    return low, x - low - high, high


def eq3(x, gl=1.0, gm=1.0, gh=1.0, f1=200.0, f2=2200.0):
    low, mid, high = split3(x, f1, f2)
    return low * gl + mid * gm + high * gh


def mb_compress(x, bands=None, thresh=0.20, ratio=2.8):
    """밴드별 소프트 컴프레션 — 저역이 중역을 덮지 않게, 어택은 살리게."""
    if bands is None:
        low, mid, high = split3(x)
        parts = [low, mid, high]
    else:
        parts = [bp(x, lo, hi) for lo, hi in bands]
    out = np.zeros_like(x)
    for b in parts:
        env = np.abs(b)
        k_a = np.exp(-1 / (0.004 * SR)); k_r = np.exp(-1 / (0.100 * SR))
        e = np.empty_like(env); prev = 0.0
        for i in range(len(env)):                    # 짧은 버퍼라 파이썬 루프로 충분
            k = k_a if env[i] > prev else k_r
            prev = k * prev + (1 - k) * env[i]
            e[i] = prev
        g = np.where(e > thresh, (thresh / (e + 1e-9)) ** (1 - 1 / ratio), 1.0)
        out += b * g
    return out


def tilt(x, low_gain=1.0, mid_gain=1.0, high_gain=1.0):
    """3밴드 기울기 EQ (저역 120Hz 이하 / 중역 / 1.8kHz 이상)."""
    return lp(x, 120) * low_gain + (x - lp(x, 120) - hp(x, 1800)) * mid_gain + hp(x, 1800) * high_gain


EQ_F = [45.0, 90.0, 175.0, 350.0, 700.0, 1400.0, 2800.0, 5600.0]


def band_db(x):
    """EQ_F 중심 8밴드 에너지(dB)."""
    n = 1 << int(np.ceil(np.log2(max(2, len(x)))))
    X = np.abs(np.fft.rfft(x * np.hanning(len(x)), n)) / len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    edges = [20.0] + [EQ_F[i] * 1.35 for i in range(len(EQ_F) - 1)] + [SR / 2]
    return np.array([20 * np.log10(np.sqrt((X[(f >= a) & (f < b)] ** 2).mean()) + 1e-12)
                     for a, b in zip(edges[:-1], edges[1:])])


def peaking(x, f0, gain_db, Q=1.05):
    if abs(gain_db) < 0.15:
        return x
    A = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / SR
    alpha = np.sin(w0) / (2 * Q)
    c = np.cos(w0)
    b = [1 + alpha * A, -2 * c, 1 - alpha * A]
    a = [1 + alpha / A, -2 * c, 1 - alpha / A]
    return lfilter(b, a, x)


def match_curve(x, target_rel, iters=3, limit=11.0):
    """목표 스펙트럼(250~500Hz 기준 상대 dB)에 맞춰 그래픽 EQ 보정."""
    tgt = np.asarray(target_rel, dtype=float)
    for _ in range(iters):
        cur = band_db(x)
        cur_rel = cur - cur[3]
        err = np.clip(tgt - cur_rel, -limit, limit)
        if np.abs(err).max() < 1.0:
            break
        for f0, gdb in zip(EQ_F, err):
            x = peaking(x, f0, gdb * 0.75)
    return x


def soft(x, drive=1.3):
    return np.tanh(x * drive) / np.tanh(drive)


def despike(x, ratio=2.6, win=96, guard=0.03):
    """테이프 클릭 제거 — 어택(앞 30ms)은 건드리지 않는다."""
    a = np.abs(x)
    k = win
    c = len(a) // k
    loc = np.sqrt((a[:c * k].reshape(c, k) ** 2).mean(1) + 1e-12)
    thr = np.repeat(np.maximum(loc * ratio, 0.02), k)
    thr = np.concatenate([thr, np.full(len(a) - len(thr), thr[-1] if len(thr) else 1.0)])
    g = int(guard * SR)
    m = a > thr
    m[:g] = False
    if m.any():
        x = x.copy()
        x[m] = np.sign(x[m]) * thr[m]
    return x


def declick(x, ratio=4.0, win=240):
    """테이프 클릭·디지털 튐 억제 — 국소 RMS 대비 튀는 샘플만 눌러 준다."""
    a = np.abs(x).copy()
    k = win
    c = len(a) // k
    loc = np.sqrt((a[:c * k].reshape(c, k) ** 2).mean(1) + 1e-12)
    thr = np.repeat(loc * ratio, k)
    pad = len(a) - len(thr)
    thr = np.concatenate([thr, np.full(pad, thr[-1] if len(thr) else 1.0)])
    m = a > thr
    if m.any():
        x = x.copy()
        x[m] *= thr[m] / a[m]
    return x


def limit(x, ceiling=0.94, knee=0.62):
    """피크만 부드럽게 눌러 라우드니스를 지킨다(클리핑 대신 소프트 리미팅)."""
    a = np.abs(x)
    g = np.ones_like(a)
    m = a > knee
    if m.any():
        g[m] = (knee + (ceiling - knee) * (1 - np.exp(-(a[m] - knee) / (ceiling - knee) * 1.5))) / a[m]
    return x * g


def finish(x, rms=None, peak=0.88, lowcut=26, fade_ms=5, curve=None):
    x = np.nan_to_num(x)
    x = hp(lp(x, 16500), lowcut)
    x = despike(x)
    x = declick(x)
    if curve is not None:
        x = match_curve(x, curve)
    n = max(1, n_of(fade_ms / 1000))
    if len(x) > 2 * n:
        x[:n] *= np.linspace(0, 1, n)
        x[-n:] *= np.linspace(1, 0, n)
    if rms:
        for _ in range(3):
            x = x * (rms / (np.sqrt(np.mean(x ** 2)) + 1e-12))
            x = limit(x, ceiling=min(0.86, peak), knee=0.58)
    m = np.abs(x).max() + 1e-12
    if m > peak:
        x = x * (peak / m)
    return np.clip(x, -1, 1)


# --------------------------------------------------------------------- 재료
def sub_punch(seed, f0=92, f1=27, dur=1.1, gain=1.0, curve=1.7):
    """가슴을 때리는 압력파 — 사인 스윕 + 2배음 + 저역 노이즈 텍스처."""
    ph = sweep(f0, f1, dur, curve)
    s = np.sin(ph) + 0.20 * np.sin(2 * ph)
    tex = lp(noise(dur, seed + 900), 110) * 0.6 * env_exp(dur, 0.004, 2.4)
    return (s * env_exp(dur, 0.0025, 2.1, seed) + tex) * gain


def body_thump(seed, lo=110, hi=300, dur=0.40, gain=1.0):
    """폰 스피커가 실제로 내는 '쿵' — 저중역 노이즈 타격."""
    return bp(noise(dur, seed + 700), lo, hi) * env_exp(dur, 0.0015, 3.0, seed) * gain


def debris_crackle(seed, dur, density=26, gain=1.0, lo=900, hi=6500, start=0.0):
    out = np.zeros(n_of(dur))
    r = rng(seed)
    t = start
    while t < dur - 0.05:
        d = 0.02 + r.random() * 0.05
        f = lo + r.random() * (hi - lo)
        burst = bp(noise(d, int(seed * 13 + t * 1000)), f * 0.8, f * 1.25) * env_exp(d, 0.001, 3.0)
        place(out, burst, t, gain * (0.3 + r.random()))
        t += (1.0 / density) * (0.5 + r.random())
    return out


def zing(seed, f=3200, dur=0.25, gain=1.0, spread=0.06):
    """짧고 밝은 금속 파열 — 테이프 원음이 못 담는 2.5~8kHz 대역을 채운다."""
    n = n_of(dur)
    t = np.arange(n) / SR
    s = np.zeros(n)
    r = rng(seed)
    for m, g in ((1.0, 1.0), (1.41, 0.7), (1.93, 0.5), (2.61, 0.3), (3.7, 0.16)):
        s += g * np.sin(2 * np.pi * f * m * (1 + spread * (r.random() - 0.5)) * t + r.random() * 6)
    s = s / 2.9 * env_exp(dur, 0.0012, 3.2, seed)
    s += hp(noise(dur, seed + 5), 3000) * env_exp(dur, 0.001, 3.6) * 0.5
    return s * gain


def metal_ring(seed, f=1250, dur=0.5, gain=1.0):
    n = n_of(dur)
    t = np.arange(n) / SR
    s = np.zeros(n)
    for m, g in ((1.0, 1.0), (1.006, 0.8), (2.13, 0.5), (3.41, 0.28), (5.07, 0.14)):
        s += g * np.sin(2 * np.pi * f * m * t + seed)
    return s * env_exp(dur, 0.001, 3.2, seed) * gain / 2.9


# --------------------------------------------------------------------- 목표 음색
# 8밴드(45/90/175/350/700/1.4k/2.8k/5.6k), 350Hz 기준 상대 dB.
# 폰 스피커가 내는 175~500Hz 를 중심에 두고, 저역은 묵직하게, 금속 고역은 살아 있게.
CANNON_CURVE = [8, 9, 3, 0, -2, -8, -14, -22]
EXPLOSION_CURVE = [8, 5, 0, 0, -2, -6, -8, -12]
PEN_CURVE = [-2, 6, 6, 0, 4, 8, 6, -4]
RICO_CURVE = [-12, -10, 2, 0, 8, 14, 10, 0]
HIT_CURVE = [-8, -6, 8, 0, 0, 10, 12, 4]
COOK_CURVE = [7, 7, 0, 0, -2, -5, -6, -10]


# --------------------------------------------------------------------- 음원별 설계
def cannon(seed, src, pitch, dur, sub=(96, 27), subg=1.0, tailg=0.42, body_len=1.45, tau=0.0):
    """120mm 활강포 — CC0 실사 포성 + 서브 압력파 + 포구 크랙 + 야외 잔향."""
    base = fit(pitch_shift(load_src(src), pitch), body_len, tail_fade=0.10)
    if tau:
        base = blast_shape(base, 0.05, tau)
    t = eq3(lp(base, 7000), 1.55, 1.45, 1.35)          # 저역 살리고 중·고역도 세운다
    out = np.zeros(n_of(dur))
    place(out, t, 0.0, 1.0)
    place(out, sub_punch(seed, sub[0], sub[1], min(1.2, dur), subg), 0.0, 1.0)
    place(out, body_thump(seed + 1, 115, 320, 0.40, 0.55), 0.0, 1.0)
    # 포구 크랙 — 아주 짧은 트랜지언트를 실사 위에 얹어 어택을 단단하게
    place(out, bp(noise(0.05, seed + 31), 2100, 9000) * env_exp(0.05, 0.0006, 3.2) * 0.42, 0.0, 1.0)
    # 약실 금속음
    place(out, metal_ring(seed + 3, 2400, 0.20, 0.05), 0.006, 1.0)
    # 야외 잔향 (산악 반사)
    place(out, reverb(t, rt=0.95, wet=tailg, seed=seed + 7), 0.0, 1.0)
    out = out[:n_of(dur)]
    out = mb_compress(out, thresh=0.22, ratio=2.6)
    out = eq3(out, 1.0, 1.25, 1.15)
    return finish(soft(out, 1.20), rms=0.112, curve=CANNON_CURVE)


def explosion(seed, src, pitch, dur, sub=(118, 25), subg=1.0, crackle=0.55, body_len=2.1, tau=0.0, debris_src=None):
    """적 전차 격파 유폭 — 실사 폭발 + 서브 럼블 + 금속 파편."""
    base = fit(pitch_shift(load_src(src), pitch), body_len, tail_fade=0.25)
    if tau:
        base = blast_shape(base, 0.05, tau)
    t = eq3(lp(base, 7000), 1.5, 1.35, 1.3)
    out = np.zeros(n_of(dur))
    place(out, t, 0.0, 1.0)
    place(out, sub_punch(seed, sub[0], sub[1], min(1.5, dur), subg, curve=1.5), 0.0, 1.0)
    place(out, body_thump(seed + 1, 140, 400, 0.45, 0.42), 0.0, 1.0)
    place(out, bp(noise(0.06, seed + 32), 1800, 8000) * env_exp(0.06, 0.0008, 3.2) * 0.34, 0.0, 1.0)
    place(out, debris_crackle(seed + 5, min(dur, 2.2), 16, crackle), 0.0, 1.0)
    if debris_src:
        d = fit(pitch_shift(load_src(debris_src), 0.9), 1.4, tail_fade=0.45)
        place(out, hp(d, 900) * 0.55, 0.02, 1.0)          # 금속 파편 잔열
    place(out, reverb(t, rt=1.1, wet=0.34, seed=seed + 9), 0.0, 1.0)
    out = out[:n_of(dur)]
    out = mb_compress(out, thresh=0.20, ratio=2.8)
    out = eq3(out, 1.0, 1.15, 1.2)
    return finish(soft(out, 1.30), rms=0.089, curve=EXPLOSION_CURVE)


def penetration(seed, src, pitch):
    """관통 — 실사 파열음 + 장갑 공진 + 스폴 파편."""
    base = fit(pitch_shift(load_src(src), pitch), 0.85, tail_fade=0.30)
    out = np.zeros(n_of(1.05))
    place(out, hp(base, 240) * 1.35 + lp(base, 240) * 0.85, 0.0, 1.0)
    place(out, body_thump(seed, 170, 460, 0.20, 0.75), 0.0, 1.0)
    place(out, sub_punch(seed + 1, 185, 52, 0.35, 0.5, curve=1.3), 0.0, 1.0)
    place(out, metal_ring(seed + 2, 1320, 0.55, 0.22), 0.0, 1.0)
    place(out, metal_ring(seed + 3, 2740, 0.42, 0.12), 0.0, 1.0)
    place(out, zing(seed + 7, 3100, 0.22, 0.55), 0.0, 1.0)     # 장갑 파열 고역
    place(out, zing(seed + 8, 4600, 0.16, 0.30), 0.004, 1.0)
    place(out, debris_crackle(seed + 4, 0.45, 30, 0.30, 2000, 8000, start=0.02), 0.0, 1.0)
    place(out, reverb(hp(base, 500), rt=0.45, wet=0.25, seed=seed + 6), 0.0, 1.0)
    out = mb_compress(out[:n_of(1.05)], thresh=0.17)
    out = eq3(out, 0.9, 1.1, 1.9)
    return finish(soft(out, 1.15), rms=0.089, curve=PEN_CURVE)


def ricochet(seed, src, pitch, f0=2600, f1=620):
    """도탄 — 실사 금속 타격 + 꺾여 사라지는 금속 휘파람."""
    base = fit(pitch_shift(load_src(src), pitch), 0.55, tail_fade=0.25)
    out = np.zeros(n_of(1.05))
    place(out, hp(base, 1500) * 1.15, 0.0, 1.0)
    place(out, metal_ring(seed, 3050, 0.28, 0.18), 0.0, 1.0)
    d = 0.62
    ph = sweep(f0, f1, d, 1.15)
    wh = np.sin(ph) * env_exp(d, 0.004, 2.0, seed + 3)
    place(out, bp(wh, f1 * 0.8, f0 * 1.2) * 0.55, 0.012, 1.0)
    place(out, body_thump(seed + 5, 240, 520, 0.10, 0.35), 0.0, 1.0)
    place(out, zing(seed + 7, 3400, 0.20, 0.45), 0.0, 1.0)
    place(out, hp(noise(0.05, seed + 8), 3200) * env_exp(0.05, 0.0008, 3.4) * 0.35, 0.0, 1.0)
    place(out, reverb(bp(base, 1200, 8000), rt=0.45, wet=0.22, seed=seed + 6), 0.0, 1.0)
    out = mb_compress(out[:n_of(1.05)], thresh=0.16)
    out = eq3(out, 0.7, 1.15, 2.1)
    return finish(soft(out, 1.08), rms=0.112, curve=RICO_CURVE)


def hitmetal(seed, src, pitch):
    """일반 피탄 — 짧고 단단한 금속 타격."""
    base = fit(pitch_shift(load_src(src), pitch), 0.30, tail_fade=0.20)
    out = np.zeros(n_of(0.50))
    place(out, hp(base, 1800) * 1.6, 0.0, 1.0)
    place(out, metal_ring(seed, 2820, 0.30, 0.22), 0.0, 1.0)
    place(out, metal_ring(seed + 1, 4300, 0.20, 0.12), 0.0, 1.0)
    place(out, zing(seed + 5, 3300, 0.18, 0.55), 0.0, 1.0)
    place(out, zing(seed + 6, 5100, 0.12, 0.28), 0.0, 1.0)
    place(out, body_thump(seed + 2, 210, 480, 0.09, 0.55), 0.0, 1.0)
    place(out, reverb(hp(base, 1500), rt=0.30, wet=0.18, seed=seed + 4), 0.0, 1.0)
    out = mb_compress(out[:n_of(0.50)], thresh=0.14)
    out = eq3(out, 0.8, 1.1, 1.9)
    return finish(soft(out, 1.10), rms=0.063, curve=HIT_CURVE)


def cookoff(seed, src, pitch, dur):
    """유폭 화염 — 실사 폭발 테일 + 치솟는 화염 + 잔열."""
    base = fit(pitch_shift(load_src(src), pitch), min(dur, 1.9), tail_fade=0.30)
    out = np.zeros(n_of(dur))
    place(out, lp(base, 600) * 1.15 + bp(base, 600, 3000) * 0.9, 0.0, 1.0)
    w = noise(0.95, seed + 21)
    k = np.linspace(0, 1, len(w))
    up = bp(w, 300, 1400) * (1 - k * 0.75) + bp(w, 1300, 4600) * k
    place(out, up * env_exp(0.95, 0.05, 1.7, seed + 2) * 0.55, 0.03, 1.0)
    place(out, sub_punch(seed + 3, 138, 36, 1.0, 0.5, curve=1.5), 0.0, 1.0)
    place(out, debris_crackle(seed + 4, min(dur, 1.8), 20, 0.32, 700, 5200, start=0.05), 0.0, 1.0)
    place(out, debris_crackle(seed + 6, min(dur, 1.8), 28, 0.30, 1800, 8000, start=0.03), 0.0, 1.0)
    place(out, reverb(lp(base, 1200), rt=0.9, wet=0.28, seed=seed + 8), 0.0, 1.0)
    out = mb_compress(out[:n_of(dur)])
    out = eq3(out, 1.05, 1.15, 1.6)
    return finish(soft(out, 1.25), rms=0.112, curve=COOK_CURVE)


# --------------------------------------------------------------------- 영상용 베드
def engine_bed(src, dur, rms):
    base = fit(load_src(src), dur, tail_fade=0.5)
    out = lp(base, 700) * 1.25 + bp(base, 50, 200) * 0.9
    out = mb_compress(out, thresh=0.10, ratio=2.0)
    return finish(soft(out, 1.05), rms=rms, fade_ms=800)


def distant_bed(dur):
    base = fit(load_src('distant_43'), dur, tail_fade=0.4)
    out = lp(base, 400) * 1.3 + bp(base, 300, 1400) * 0.5
    out = mb_compress(out, thresh=0.08, ratio=1.8)
    return finish(soft(out, 1.0), rms=0.06, fade_ms=900)


def jet_bed(dur):
    base = fit(load_src('jet_far'), dur, tail_fade=0.4)
    out = bp(base, 60, 4000) * 1.1 + lp(base, 200) * 0.8
    out = mb_compress(out, thresh=0.08, ratio=2.0)
    return finish(soft(out, 1.05), rms=0.08, fade_ms=500)


# --------------------------------------------------------------------- 목록
SPECS = [
    ('cannon_a', lambda: cannon(11, 'can_large_a', 0.86, 2.35, (98, 27), 1.00, 0.42)),
    ('cannon_b', lambda: cannon(12, 'can_koot', 0.80, 2.50, (86, 24), 1.05, 0.40, tau=0.80)),
    ('cannon_c', lambda: cannon(13, 'can_koot2', 0.72, 2.30, (104, 30), 0.95, 0.46, tau=0.72)),
    ('explosion_a', lambda: explosion(21, 'exp_wiki', 0.86, 2.95, (126, 24), 1.00, 0.60, tau=0.65)),
    ('explosion_b', lambda: explosion(22, 'exp_wiki', 0.74, 3.10, (112, 22), 1.10, 0.55, 2.20, tau=0.85, debris_src='exp_16_9')),
    ('explosion_c', lambda: explosion(23, 'can_koot', 0.66, 2.70, (134, 27), 1.00, 0.75, 1.50, tau=0.55, debris_src='exp_16_3')),
    ('penetration_a', lambda: penetration(31, 'can_37mm', 0.76)),
    ('penetration_b', lambda: penetration(32, 'can_19_19', 0.86)),
    ('ricochet_a', lambda: ricochet(41, 'exp_16_9', 1.00, 2700, 640)),
    ('ricochet_b', lambda: ricochet(42, 'exp_16_9', 0.92, 2350, 520)),
    ('hitmetal', lambda: hitmetal(51, 'exp_16_3', 1.00)),
    ('cookoff', lambda: cookoff(61, 'exp_18_1', 0.72, 2.10)),
]

VIDEO_SPECS = [
    ('engine_idle', lambda: engine_bed('eng_light', 4.2, 0.13)),
    ('engine_drive', lambda: engine_bed('eng_close', 5.0, 0.15)),
    ('bed_distant', lambda: distant_bed(6.0)),
    ('jet_pass', lambda: jet_bed(2.6)),
]


# --------------------------------------------------------------------- 쓰기
def wav_write(path, x):
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def render(name, x, outdir):
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(outdir, exist_ok=True)
    wv = os.path.join(TMP, name + '.wav')
    mp3 = os.path.join(outdir, name + '.mp3')
    wav_write(wv, x)
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', wv, '-codec:a', 'libmp3lame',
                    '-b:a', '160k', '-ar', '44100', '-ac', '1', '-write_xing', '0', mp3], check=True)
    return os.path.getsize(mp3), len(x) / SR


def main():
    argv = sys.argv[1:]
    video = '--video' in argv
    only = next((a for a in argv if not a.startswith('--')), '')
    specs = VIDEO_SPECS if video else SPECS
    if video:
        outdir = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'promo_div01', 'beds'))
    else:
        outdir = HERE
    total = 0
    for name, fn in specs:
        if only and only not in name:
            continue
        x = fn()
        size, dur = render(name, x, outdir)
        total += size
        print(f'{name:14s} {dur:4.2f}s  {size/1024:6.1f} KB')
    try:
        os.rmdir(TMP)
    except OSError:
        pass
    print(f'총 {total/1024:.1f} KB  →  {outdir}')


if __name__ == '__main__':
    main()
