"""Baseline tile sheet for the forbs family: vanilla flower tiles on top, ours below (graphics push r1). Run from repo root: python tools/assets/understory/forb_sheet.py OUT.png"""
import sys,glob,os,numpy as np,colorsys
from PIL import Image,ImageDraw
R="realworldassets/assets/realworldassets/textures/block/plant"
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parents[2]))  # tools/, for vsroot
from vsroot import vs_root  # noqa: E402
V=str(vs_root()/"assets/survival/textures/block/plant")
out=sys.argv[1]
def bg(im,scale):
    im=im.convert("RGBA").resize((im.width*scale,im.height*scale),Image.NEAREST)
    b=Image.new("RGBA",im.size,(120,150,110,255)); b.alpha_composite(im); return b
def stat(p):
    a=np.asarray(Image.open(p).convert("RGBA"),float); m=a[...,3]>0
    if m.sum()<4: return None
    L=a[...,:3].mean(-1)[m]; hsv=np.array([colorsys.rgb_to_hsv(*(c/255)) for c in a[...,:3][m][::3]])
    ncol=len({tuple(c) for c in a[...,:3][m].astype(int)})/m.sum()
    return dict(cov=m.mean(),std=L.std(),sat=hsv[:,1].mean(),val=hsv[:,2].mean(),ncol=ncol)
rows=[]
vl=sorted(glob.glob(V+"/flower/petal/lupine/*.png"))[:3]+[f"{V}/flower/petal/{n}.png" for n in("cornflower1","wilddaisy1","goldenpoppy1","forgetmenot1","orangemallow1")]
vl+= [f"{V}/flower/stem/{n}.png" for n in ("cornflower","wilddaisy")]
vl=[p for p in vl if os.path.exists(p)]
sp=sorted(os.listdir(R+"/herb"))
ours=[]
for s in sp:
    d=f"{R}/herb/{s}"
    if os.path.isdir(d): ours.append((s,sorted(glob.glob(d+"/*.png"))))
ours.append(("camas/wapato",sorted(glob.glob(R+"/flower/petal/*.png")+glob.glob(R+"/flower/stem/*.png"))))
ours.append(("misc herb",[R+"/herb/"+n for n in os.listdir(R+"/herb") if n.endswith(".png")]+sorted(glob.glob(R+"/flower/*.png"))))
sc=3; W=1700
rowsimg=[]
def rowimg(label,paths):
    tiles=[bg(Image.open(p),sc) for p in paths]
    h=max(t.height for t in tiles)+14; x=0; im=Image.new("RGBA",(W,0 or h*3),(40,40,40,255)); 
    y=0;x=0
    for t,p in zip(tiles,paths):
        if x+t.width>W: x=0;y+=h
        if y+h>im.height: im=im.crop((0,0,W,y+h)) if False else im
        im.paste(t,(x,y+12)); ImageDraw.Draw(im).text((x,y),os.path.basename(p)[:22],fill=(220,220,220,255)); x+=t.width+4
    return im.crop((0,0,W,y+h)),label
hdr=[("VANILLA",vl)]+ours
imgs=[]
for lab,ps in hdr:
    im,_=rowimg(lab,ps); imgs.append((lab,im))
H=sum(i.height+16 for _,i in imgs)
sheet=Image.new("RGBA",(W,H),(25,25,25,255)); y=0
for lab,i in imgs:
    ImageDraw.Draw(sheet).text((2,y+2),lab.upper(),fill=(255,255,120,255)); sheet.paste(i,(0,y+16)); y+=i.height+16
sheet.convert("RGB").save(out)
print(sheet.size)
# stats
print("name cov std sat val ncol")
for lab,ps in hdr:
    st=[stat(p) for p in ps if "stem" not in p]; st=[s for s in st if s]
    if st: print(f"{lab:14s}",*(f"{k}={np.mean([s[k] for s in st]):.2f}" for k in st[0]))
