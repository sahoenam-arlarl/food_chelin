"""영상 배경음을 직접 합성한다(저작권 음원 없음). 사용법: python3 reel_music.py out.wav '[사진이 바뀌는 시각, ...]' <길이(짝수 초)>"""
import json, sys, wave
import numpy as np

SR, LEN, BEAT = 48000, int(sys.argv[3]), 0.5
BARS = LEN // 2
N = SR * LEN
mix, wet = np.zeros(N), np.zeros(N)
rng = np.random.default_rng(7)
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

def put(buf, t, x, g):
    i = int(t * SR)
    if 0 <= i < N: buf[i:i + len(x)] += g * x[:N - i]

def T(s): return np.arange(int(s * SR)) / SR

def pluck(m, s=0.7):  # 마림바처럼 짧고 둥근 소리
    t = T(s); f = hz(m)
    return (np.sin(2*np.pi*f*t) * np.exp(-t*7) + .28*np.sin(2*np.pi*3.93*f*t) * np.exp(-t*24)) * np.minimum(1, t/.002)

def bass(m, s):
    t = T(s); f = hz(m)
    return np.tanh(1.6*np.sin(2*np.pi*f*t) + .4*np.sin(4*np.pi*f*t)) * np.minimum(1, t/.006) * np.minimum(1, (s-t)/.04)

def kick():
    t = T(.28); return np.sin(2*np.pi*(48*t + 7*(1-np.exp(-t*30)))) * np.exp(-t*13)

def noise(s, lo, hi, decay):
    n = int(s*SR); F = np.fft.rfft(rng.standard_normal(n)); f = np.fft.rfftfreq(n, 1/SR)
    F[(f < lo) | (f > hi)] = 0
    x = np.fft.irfft(F, n); return x/np.abs(x).max() * np.exp(-T(s)*decay)

K, C = kick(), noise(.16, 900, 6000, 28)
H = [noise(.05, 7000, 14000, 70) for _ in range(4)]
CH = [(53, [65, 69, 72, 76]), (52, [64, 67, 71, 74]), (50, [62, 65, 69, 72]), (48, [60, 64, 67, 71])]  # Fmaj7 Em7 Dm7 Cmaj7
RIFF = [(0, 0), (.75, 2), (1.5, 3), (2, 1), (2.75, 2), (3.5, 3)]
for bar in range(BARS):
    t0 = bar * 4 * BEAT; root, ch = CH[bar % 4] if bar < BARS - 1 else CH[3]
    last = bar == BARS - 1
    for b, k in RIFF[:1] if last else RIFF:
        put(wet, t0 + b*BEAT, pluck(ch[k] + 12), .30)
        if b in (0, 2): [put(wet, t0 + b*BEAT, pluck(n, 1.1), .13) for n in ch]
    if last: put(mix, t0, bass(root - 12, 1.6) * np.exp(-T(1.6)*2), .26); put(mix, t0, K, .7); continue
    for b, s in ((0, .7), (1.5, .3), (2.5, .45), (3.5, .2)): put(mix, t0 + b*BEAT, bass(root - 12, s), .22)
    for b in (0, 2, 2.5) if bar % 2 else (0, 2): put(mix, t0 + b*BEAT, K, .75)
    for b in (1, 3): put(mix, t0 + b*BEAT, C, .30)
    for j in range(8): put(mix, t0 + j*BEAT/2, H[j % 4], .12 if j % 2 else .06)
for s in json.loads(sys.argv[2])[1:]:  # 사진이 넘어갈 때의 바람 소리
    n = noise(.36, 500, 5000, 0) * np.sin(np.pi*T(.36)/.36)**2
    put(mix, max(0, s - .16), n, .10)
for d, g in ((.19, .22), (.375, .16), (.56, .07)):
    k = int(d*SR); mix[k:] += g*wet[:-k]
mix += wet
mix[-int(.25*SR):] *= np.linspace(1, 0, int(.25*SR))
mix = np.tanh(mix * 1.15); mix *= .84/np.abs(mix).max()
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix*32767).astype("<i2").tobytes())
