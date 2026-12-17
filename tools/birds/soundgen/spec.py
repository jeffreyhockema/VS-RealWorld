# usage: python -P spec.py in.ogg out.png [maxHz]   -- spectrogram + waveform strip, decoded via ffmpeg (listen-proxy)
import sys, subprocess, numpy as np
from PIL import Image
src, dst = sys.argv[1], sys.argv[2]
maxhz = float(sys.argv[3]) if len(sys.argv) > 3 else 12000
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-f', 'f32le', '-ac', '1', '-ar', '44100', '-'], capture_output=True, check=True).stdout
x = np.frombuffer(raw, dtype='<f4').astype(np.float64)
N, H = 1024, 256
if len(x) < N * 2: x = np.pad(x, (0, N * 2 - len(x)))
w = np.hanning(N)
fr = np.stack([x[i:i + N] * w for i in range(0, len(x) - N, H)])
S = 20 * np.log10(np.abs(np.fft.rfft(fr, axis=1)) + 1e-9).T
S = S[:int(maxhz / 44100 * N) + 1][::-1]
S = np.clip((S - (S.max() - 80)) / 80, 0, 1)
img = (S * 255).astype(np.uint8)
im = Image.fromarray(img).convert('L')
W = min(1400, max(300, im.width)); im = im.resize((W, 360), Image.BILINEAR)
# waveform strip
wf = np.zeros((70, W), np.uint8)
seg = np.array_split(np.abs(x), W)
for i, s in enumerate(seg):
    h = int(min(1, s.max() if len(s) else 0) * 34)
    wf[35 - h:35 + h + 1, i] = 200
out = Image.new('L', (W, 430)); out.paste(im, (0, 0)); out.paste(Image.fromarray(wf), (0, 360))
out.save(dst)
