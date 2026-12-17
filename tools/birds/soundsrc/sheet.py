# usage: python -P sheet.py out.png in1.png in2.png ...   -- stack spectrogram PNGs (dev helper)
import sys
from PIL import Image
ims=[Image.open(p).convert('L') for p in sys.argv[2:]]
W=1000; ims=[i.resize((W,int(i.height*W/i.width*0.55))) for i in ims]
s=Image.new('L',(W,sum(i.height for i in ims)))
y=0
for i in ims: s.paste(i,(0,y)); y+=i.height
s.save(sys.argv[1])
