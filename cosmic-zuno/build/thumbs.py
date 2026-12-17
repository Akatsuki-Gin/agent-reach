import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageChops
W,H=1280,720
FB="/usr/share/fonts/opentype/inter/InterDisplay-Bold.otf"
def font(s): return ImageFont.truetype(FB,s)
def outlined(d,xy,txt,f,fill,stroke=10):
    d.text(xy,txt,font=f,fill=fill,stroke_width=stroke,stroke_fill=(0,0,0))
def earth(size,seed=3):
    random.seed(seed)
    im=Image.new("RGBA",(size,size),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse((0,0,size-1,size-1),fill=(20,70,160,255))
    land=Image.new("L",(size,size),0); ld=ImageDraw.Draw(land)
    for _ in range(60):
        x,y=random.randint(0,size),random.randint(0,size); r=random.randint(size//25,size//8)
        ld.ellipse((x-r,y-r,x+r,y+r),fill=255)
    land=land.filter(ImageFilter.GaussianBlur(size//60)).point(lambda v:255 if v>140 else 0)
    green=Image.new("RGBA",(size,size),(40,120,60,255)); im.paste(green,(0,0),land)
    # clouds
    cl=Image.new("L",(size,size),0); cd=ImageDraw.Draw(cl)
    for _ in range(40):
        x,y=random.randint(0,size),random.randint(0,size); cd.ellipse((x-size//10,y-size//40,x+size//10,y+size//40),fill=random.randint(60,140))
    cl=cl.filter(ImageFilter.GaussianBlur(size//80)); im.paste(Image.new("RGBA",(size,size),(255,255,255,255)),(0,0),cl)
    # shading (terminator)
    sh=Image.new("L",(size,size),0); sd=ImageDraw.Draw(sh)
    for i in range(size):
        v=int(max(0,min(220,(i-size*0.45)/(size*0.55)*220))); sd.line((i,0,i,size),fill=v)
    im=Image.composite(Image.new("RGBA",(size,size),(0,0,10,255)),im,sh)
    mask=Image.new("L",(size,size),0); ImageDraw.Draw(mask).ellipse((0,0,size-1,size-1),fill=255)
    out=Image.new("RGBA",(size,size),(0,0,0,0)); out.paste(im,(0,0),mask); return out
def stars(img,n=250,seed=1,avoid=None):
    random.seed(seed); d=ImageDraw.Draw(img)
    for _ in range(n):
        x,y=random.randint(0,W),random.randint(0,H)
        if avoid and avoid[0]<x<avoid[2] and avoid[1]<y<avoid[3]: continue
        b=random.randint(90,255); d.point((x,y),fill=(b,b,b))
def crack(size,seed=7):
    random.seed(seed); layer=Image.new("RGBA",(size,size),(0,0,0,0)); d=ImageDraw.Draw(layer)
    pts=[]; x=int(size*0.15); y=int(size*0.08)
    while y<size*0.95:
        pts.append((x,y)); x+=random.randint(-size//14,size//12); y+=random.randint(size//25,size//12)
    glow=Image.new("RGBA",(size,size),(0,0,0,0)); gd=ImageDraw.Draw(glow)
    gd.line(pts,fill=(255,120,0,255),width=size//30); glow=glow.filter(ImageFilter.GaussianBlur(size//45))
    d.line(pts,fill=(255,200,80,255),width=size//90)
    for i in range(2,len(pts)-1,2):  # branches
        bx,by=pts[i]; ex=bx+random.choice([-1,1])*random.randint(size//14,size//7); ey=by+random.randint(-size//20,size//14)
        d.line((bx,by,ex,ey),fill=(255,170,60,255),width=size//200)
    return Image.alpha_composite(glow,layer)
def video1():
    img=Image.new("RGB",(W,H),(2,2,8)); stars(img,avoid=(0,0,700,330))
    sz=1000; e=earth(sz); e=Image.alpha_composite(e,crack(sz))
    mask=Image.new("L",(sz,sz),0); ImageDraw.Draw(mask).ellipse((0,0,sz-1,sz-1),fill=255)
    ex,ey=480,170; img.paste(e,(ex,ey),Image.composite(e,Image.new("RGBA",(sz,sz)),mask).split()[3])
    # tiny flattened human on the top edge of the planet, with red glow
    hx,hy=ex+sz//2-140,ey+18
    g=Image.new("RGBA",(W,H),(0,0,0,0)); ImageDraw.Draw(g).ellipse((hx-40,hy-22,hx+70,hy+22),fill=(255,30,30,170))
    g=g.filter(ImageFilter.GaussianBlur(14)); img.paste(g,(0,0),g)
    d=ImageDraw.Draw(img)
    d.ellipse((hx-6,hy-7,hx+8,hy+5),fill=(250,250,250))          # head
    d.line((hx+8,hy-1,hx+44,hy+1),fill=(250,250,250),width=7)     # body flat
    d.line((hx+44,hy+1,hx+62,hy-3),fill=(250,250,250),width=5); d.line((hx+44,hy+1,hx+62,hy+6),fill=(250,250,250),width=5)
    d.line((hx+16,hy,hx+4,hy+9),fill=(250,250,250),width=4)
    outlined(d,(50,40),"DAY 3",font(190),(255,214,0),12)
    outlined(d,(50,235),"= DEAD",font(150),(255,255,255),12)
    img.save("../thumbnail-video-01-DAY3-DEAD.png")
def video2():
    img=Image.new("RGB",(W,H)); d=ImageDraw.Draw(img)
    for y in range(H):
        t=y/H; d.line((0,y,W,y),fill=(int(255-60*t),int(190-120*t),int(60-40*t)))
    random.seed(4)
    ground=[(0,H)]; x=0
    while x<=W: ground.append((x,int(560+random.randint(-18,18)))); x+=40
    ground.append((W,H)); d.polygon(ground,fill=(110,45,15))
    for _ in range(25):
        x1=random.randint(0,W); y1=random.randint(590,H); d.line((x1,y1,x1+random.randint(30,120),y1+random.randint(-10,10)),fill=(60,20,5),width=3)
    # tiny astronaut
    ax,ay=980,500
    d.ellipse((ax-14,ay-60,ax+14,ay-32),fill=(235,235,235)); d.ellipse((ax-8,ay-54,ax+8,ay-40),fill=(40,40,60))
    d.rounded_rectangle((ax-18,ay-32,ax+18,ay+12),6,fill=(225,225,225)); d.rectangle((ax-16,ay+12,ax-4,ay+58),fill=(220,220,220)); d.rectangle((ax+4,ay+12,ax+16,ay+58),fill=(220,220,220))
    d.rectangle((ax-26,ay-28,ax-18,ay+6),fill=(200,200,200))
    glow=Image.new("RGBA",(W,H)); ImageDraw.Draw(glow).ellipse((ax-90,ay-110,ax+90,ay+90),fill=(255,80,0,90)); glow=glow.filter(ImageFilter.GaussianBlur(30))
    img.paste(glow,(0,0),glow); d=ImageDraw.Draw(img)
    d.ellipse((ax-14,ay-60,ax+14,ay-32),fill=(235,235,235)); d.ellipse((ax-8,ay-54,ax+8,ay-40),fill=(40,40,60))
    d.rounded_rectangle((ax-18,ay-32,ax+18,ay+12),6,fill=(225,225,225)); d.rectangle((ax-16,ay+12,ax-4,ay+58),fill=(220,220,220)); d.rectangle((ax+4,ay+12,ax+16,ay+58),fill=(220,220,220))
    outlined(d,(50,50),"30 DAYS.",font(170),(255,255,255),12)
    outlined(d,(50,240),"465°C.",font(230),(230,20,10),14)
    img.save("../thumbnail-video-02-30DAYS-465C.png")
video1(); video2()
