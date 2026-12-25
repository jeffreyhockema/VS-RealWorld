"""Draws the coverage map of the Real World mod page (docs/moddb/img/map.jpg) from the baked elevation and the Census state outlines.

    tools/.venv/Scripts/python tools/moddb/make_map.py [--redo]

The first run averages every state's .rwc cells (D:/RealWorld/<state>) to 120 samples a degree, which takes a minute or two, and
keeps the result in review/moddb/map-grid.npy; --redo makes it again after a bake. A new state: add it to STATES, its bounds to
the box below and its places to PL. The fonts are Windows'.
"""
import collections, glob, os, sys, warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "baker"))
STATES = ("Washington", "Oregon", "California", "Nevada", "Idaho")
DATA = "D:/RealWorld"
GRID, OUT = ROOT / "review" / "moddb" / "map-grid.npy", ROOT / "docs" / "moddb" / "img" / "map.jpg"
P, B = 120, 90            # grid samples a degree, and cell samples averaged into one
N, W, S0, E0 = 50, -126, 32, -110


def cell(path):
    import rwc
    warnings.simplefilter("ignore")
    with rwc.Cell(path) as c:
        meta = c.layers["elev"][0]
        a = c.read_all_raw("elev").astype(np.float32)
        a[a == meta["nodata"]] = np.nan
        a = a * meta["scale"] + meta["offset"]
        return c.lat0, c.lon0, np.nanmean(a.reshape(P, B, P, B)[:, ::3, :, ::3], axis=(1, 3))


def make_grid():
    files = [f for s in STATES for f in glob.glob(f"{DATA}/{s.lower()}/*.rwc")]
    g = np.full(((N - S0) * P, (E0 - W) * P), np.nan, np.float32)
    with ProcessPoolExecutor(8) as ex:
        for la, lo, o in ex.map(cell, files):
            r, k = (N - la - 1) * P, (lo - W) * P
            if 0 <= r < g.shape[0] and 0 <= k < g.shape[1]:
                v = g[r:r + P, k:k + P]
                v[:] = np.fmax(v, o)      # border cells are in two states' folders, each cut at its own edge
    os.makedirs(GRID.parent, exist_ok=True)
    np.save(GRID, g)


def draw():
    from PIL import Image, ImageDraw, ImageFont
    import source_census
    g = np.load(GRID)
    lat1,lat0,lon0,lon1=49.35,32.2,-125.4,-110.6
    K=np.cos(np.radians(41))
    st={n:source_census.state_geometry(n,Path(DATA+'/baker-cache'),log=lambda *a:None) for n in STATES}
    S=2; H=1500*S; sc=H/(lat1-lat0); wpx=int((lon1-lon0)*K*sc)
    def xy(la,lo): return (lo-lon0)*K*sc,(lat1-la)*sc
    land=np.where(np.isnan(g),-9999,g)
    img=Image.fromarray(land.astype(np.float32)).transform((wpx,H),Image.AFFINE,(P/(K*sc),0,(lon0-W)*P,0,P/sc,(N-lat1)*P),Image.BILINEAR)
    e=np.array(img)
    gy,gx=np.gradient(np.clip(e,-200,5000)); cell=111320/sc
    z=3.0
    nx,ny=-gx*z/cell,-gy*z/cell; nz=1/np.sqrt(nx*nx+ny*ny+1)
    sh=np.clip((nx*-.5+ny*-.5+.707)*nz/.75,.35,1.35)
    stops=[(-100,(88,120,84)),(0,(96,132,88)),(300,(104,140,86)),(900,(150,158,100)),(1600,(176,156,112)),(2400,(170,150,130)),(3200,(220,216,210)),(4400,(250,250,250))]
    xs=[a for a,_ in stops]; col=np.stack([np.interp(e,xs,[c[i] for _,c in stops]) for i in range(3)],-1)*sh[...,None]
    m=Image.new('L',(wpx,H)); md=ImageDraw.Draw(m)
    lines=[]
    for geom in st.values():
        for p in (geom.geoms if hasattr(geom,'geoms') else [geom]):
            if p.geom_type!='Polygon' or p.area<.0004: continue
            pts=[xy(b,a) for a,b in p.exterior.coords]; md.polygon(pts,fill=255); lines.append(pts)
    m=np.array(m)[...,None]/255
    bg=np.array([24,40,46],float)
    out=col*m+bg*(1-m); im=Image.fromarray(np.clip(out,0,255).astype(np.uint8)); d=ImageDraw.Draw(im)
    for pts in lines: d.line(pts,fill=(232,240,236),width=3,joint='curve')
    F=lambda s,b=True: ImageFont.truetype('C:/Windows/Fonts/segoeui%s.ttf'%('b' if b else ''),s*S)
    PL=[('Mount Rainier',46.8529,-121.7604,'r'),('Seattle',47.6062,-122.3321,'r'),('Hoh Rain Forest',47.8606,-123.9348,'l'),('Liberty Bell',48.5154,-120.6590,'r'),('Multnomah Falls',45.5762,-122.1158,'r'),('Cape Perpetua',44.2873,-124.1086,'l'),('Crater Lake',42.9446,-122.1090,'r'),('Steens Mountain',42.6365,-118.5768,'r'),('Redwoods',41.2132,-124.0046,'l'),('San Francisco',37.7749,-122.4194,'l'),('Lake Tahoe',39.0968,-120.0324,'r'),('Yosemite Valley',37.7456,-119.5936,'r'),('Bixby Bridge',36.3715,-121.9017,'l'),('Death Valley',36.2300,-116.7700,'l'),('Joshua Tree',33.8734,-115.9010,'r'),('Los Angeles',34.0522,-118.2437,'r'),('Palouse Falls',46.6636,-118.2236,'r'),('Smith Rock',44.3682,-121.1406,'r'),('Las Vegas',36.1699,-115.1398,'r'),('Great Basin',38.9857,-114.3003,'r'),('Black Rock Desert',40.8500,-119.1000,'r'),('Ruby Mountains',40.6000,-115.4700,'r'),('Boise',43.6150,-116.2023,'l'),('Sawtooth Range',44.1500,-115.0000,'l'),('Shoshone Falls',42.5935,-114.4006,'r'),('Craters of the Moon',43.4166,-113.5166,'r'),('Coeur d\'Alene',47.6777,-116.7805,'r'),('Hells Canyon',45.2500,-116.7000,'r')]
    pad=250*S; big=Image.new('RGB',(wpx+2*pad-120*S,H),tuple(int(v) for v in bg)); big.paste(im,(pad,0)); d=ImageDraw.Draw(big)
    for n,la,lo,a in PL:
        x,y=xy(la,lo); x+=pad; r=7*S
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,190,70),outline=(20,30,34),width=2*S)
        d.text((x+(12*S if a=='r' else -12*S),y),n,font=F(22),fill=(255,255,255),anchor='lm' if a=='r' else 'rm',stroke_width=3*S,stroke_fill=(20,30,34))
    for n,la,lo in (('WASHINGTON',47.95,-119.3),('OREGON',43.65,-120.0),('CALIFORNIA',35.55,-119.3),('NEVADA',39.4,-117.0),('IDAHO',44.72,-114.25)):
        x,y=xy(la,lo); d.text((x+pad,y),n,font=F(30),fill=(240,246,243),anchor='mm',stroke_width=3*S,stroke_fill=(40,56,58))
    big=big.resize((big.width//S,H//S),Image.LANCZOS); big.save(OUT,quality=88); print(OUT,big.size)


if __name__ == "__main__":
    if "--redo" in sys.argv or not GRID.exists():
        make_grid()
    draw()
