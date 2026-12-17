# Dev helper for choosing cuts:  python -P analyze.py <key> [hp_hz]
# Prints active segments (start-end s, peak dB, dominant Hz) and writes tools/soundgen/out/src-<key>.png
# (spectrogram with a time grid every 1 s, labelled by tick marks) so cut points can be picked by eye.
import sys, os, glob, subprocess, numpy as np
from PIL import Image, ImageDraw
here = os.path.dirname(os.path.abspath(__file__))
key = sys.argv[1]; hp = float(sys.argv[2]) if len(sys.argv) > 2 else 500
gap = int(float(sys.argv[3])*100) if len(sys.argv) > 3 else 25
lo_len = float(sys.argv[4]) if len(sys.argv) > 4 else 0.15
max_len = 8.0
f = glob.glob(os.path.join(here, 'downloads', key + '.*'))[0]
raw = subprocess.run(['ffmpeg','-v','error','-i',f,'-f','f32le','-ac','1','-ar','44100','-'],capture_output=True,check=True).stdout
x = np.frombuffer(raw,dtype='<f4').astype(np.float64)
SR=44100; N=1024; H=441
w=np.hanning(N); nfr=(len(x)-N)//H
fr=np.stack([x[i*H:i*H+N]*w for i in range(nfr)])
M=np.abs(np.fft.rfft(fr,axis=1)); fq=np.fft.rfftfreq(N,1/SR)
band=(fq>hp)&(fq<9000)
e=20*np.log10(np.sqrt((M[:,band]**2).mean(1))+1e-9)
thr=np.percentile(e,20)+12
act=e>thr
segs=[];i=0
while i<nfr:
    if act[i]:
        j=i
        while j<nfr and (act[j] or (j+gap<nfr and act[j:j+gap].any())): j+=1
        if (j-i)*0.01>lo_len:
            sl=slice(i,j); dom=fq[band][M[sl][:,band].mean(0).argmax()]
            spec=(M[sl][:,band]**2).mean(0)+1e-12; flat=np.exp(np.log(spec).mean())/spec.mean()
            snr=np.percentile(e[sl],70)-np.percentile(e,20)
            segs.append((i*0.01,j*0.01,e[sl].max()-e.max(),dom,snr,flat))
        i=j
    else: i+=1
print(f'{key}: dur {len(x)/SR:.1f}s noise-floor {np.percentile(e,20):.0f}dB peak {e.max():.0f}dB')
segs=[g for g in segs if g[1]-g[0]<=max_len]
for s in sorted(segs,key=lambda g:-g[4])[:12]: print(f'  {s[0]:6.2f}-{s[1]:6.2f}  len {s[1]-s[0]:5.2f}  snr {s[4]:5.1f}dB flat {s[5]:.3f} dom {s[3]:5.0f}Hz')
S=20*np.log10(M.T+1e-9)[:int(9000/SR*N)][::-1]
S=np.clip((S-(S.max()-70))/70,0,1)
im=Image.fromarray((S*255).astype(np.uint8)).convert('RGB')
sc=min(1,2400/im.width); W=int(im.width)  # 100 px per second
im=im.resize((W,300)); d=ImageDraw.Draw(im)
for s in range(0,int(len(x)/SR)+1):
    d.line([(s*100,0),(s*100,300)],fill=(255,0,0) if s%5==0 else (90,0,0)); d.text((s*100+2,2),str(s),fill=(255,255,0))
os.makedirs(os.path.join(here,'..','soundgen','out'),exist_ok=True)
im.save(os.path.join(here,'..','soundgen','out','src-'+key+'.png'))
