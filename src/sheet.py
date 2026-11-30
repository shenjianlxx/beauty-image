import sys
from PIL import Image
ims=[Image.open(f).convert('RGB') for f in sys.argv[2:]]
h=750; ims=[i.resize((int(i.width*h/i.height),h)) for i in ims]
W=sum(i.width for i in ims)+10*(len(ims)-1); o=Image.new('RGB',(W,h),'white'); x=0
for i in ims: o.paste(i,(x,0)); x+=i.width+10
o.save(sys.argv[1])
