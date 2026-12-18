# Dessins "tableau blanc" faits par code. Chaque fonction renvoie une liste d'opérations.
import math
from PIL import ImageFont
FB="/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
BLACK=(0,0,0);WHITE=(255,255,255);RED=(229,57,53);GREEN=(0,200,83);BLUE=(25,118,210)
GRAY=(200,200,200);DARK=(58,58,58)
_fc={}
def font(sz):
    sz=int(sz)
    if sz not in _fc:_fc[sz]=ImageFont.truetype(FB,sz)
    return _fc[sz]
def ell(cx,cy,rx,ry,a0=0,a1=360,n=48):
    return [(cx+rx*math.cos(math.radians(a0+(a1-a0)*i/n)),cy+ry*math.sin(math.radians(a0+(a1-a0)*i/n))) for i in range(n+1)]
def rrect(x0,y0,x1,y1,r=20):
    p=[];
    for (cx,cy,a) in ((x1-r,y0+r,-90),(x1-r,y1-r,0),(x0+r,y1-r,90),(x0+r,y0+r,180)):
        p+=ell(cx,cy,r,r,a,a+90,8)
    return p+[p[0]]
class D:
    def __init__(s):s.ops=[]
    def stroke(s,pts,c=BLACK,w=7):s.ops.append(dict(k='s',pts=pts,c=c,w=w));return s
    def shape(s,pts,fill=None,c=BLACK,w=7):s.ops.append(dict(k='f',pts=pts,fill=fill,c=c,w=w));return s
    def text(s,t,x,y,sz,c=BLACK):
        f=font(sz);b=f.getbbox(t);w=b[2]-b[0];h=b[3]-b[1]
        x0=x-w/2;y0=y-h/2
        s.ops.append(dict(k='t',t=t,x=x0-b[0],y=y0-b[1],sz=sz,c=c,pts=[(x0,y0+h*0.7),(x0+w,y0+h*0.7)]));return s
def person(cx,cy,sc=1,skin='light',shirt=RED,mood='happy',arms='down',name=None):
    d=D();s=sc;dark=skin=='dark'
    face=DARK if dark else WHITE;ink=WHITE if dark else BLACK
    # corps
    d.shape(rrect(cx-85*s,cy+105*s,cx+85*s,cy+330*s,40*s),shirt)
    d.stroke([(cx-45*s,cy+330*s),(cx-50*s,cy+430*s)],BLACK,14*s);d.stroke([(cx+45*s,cy+330*s),(cx+50*s,cy+430*s)],BLACK,14*s)
    d.stroke([(cx-50*s,cy+430*s),(cx-95*s,cy+436*s)],BLACK,16*s);d.stroke([(cx+50*s,cy+430*s),(cx+95*s,cy+436*s)],BLACK,16*s)
    if arms=='up':
        d.stroke([(cx-85*s,cy+150*s),(cx-150*s,cy+60*s)],BLACK,14*s);d.stroke([(cx+85*s,cy+150*s),(cx+150*s,cy+60*s)],BLACK,14*s)
    elif arms=='point':
        d.stroke([(cx-85*s,cy+150*s),(cx-130*s,cy+280*s)],BLACK,14*s);d.stroke([(cx+85*s,cy+150*s),(cx+190*s,cy+170*s)],BLACK,14*s)
    else:
        d.stroke([(cx-85*s,cy+150*s),(cx-125*s,cy+290*s)],BLACK,14*s);d.stroke([(cx+85*s,cy+150*s),(cx+125*s,cy+290*s)],BLACK,14*s)
    # cheveux
    if dark:d.shape(ell(cx,cy-20*s,125*s,115*s),BLACK)
    else:d.shape(ell(cx,cy-30*s,108*s,95*s,180,360,24)+[(cx+100*s,cy-20*s),(cx-100*s,cy-20*s)],BLACK)
    d.shape(ell(cx,cy,100*s,100*s),face,ink if dark else BLACK,6*s)
    for dx in(-38,38):d.shape(ell(cx+dx*s,cy-10*s,10*s,13*s,n=14),ink,ink,2)
    if mood=='happy':d.stroke(ell(cx,cy+25*s,40*s,30*s,20,160,14),ink,6*s)
    else:
        d.stroke(ell(cx,cy+68*s,38*s,26*s,200,340,14),ink,6*s)
        d.stroke([(cx-60*s,cy-45*s),(cx-20*s,cy-35*s)],ink,6*s);d.stroke([(cx+60*s,cy-45*s),(cx+20*s,cy-35*s)],ink,6*s)
        d.stroke(ell(cx+88*s,cy-30*s,8*s,14*s,n=10),BLUE,5*s)
    return d
def phone(cx,cy,sc=1,txt=None,col=BLUE):
    d=D();s=sc
    d.shape(rrect(cx-90*s,cy-170*s,cx+90*s,cy+170*s,28*s),col,BLACK,7*s)
    d.shape(rrect(cx-72*s,cy-135*s,cx+72*s,cy+125*s,10*s),WHITE,BLACK,4*s)
    d.shape(ell(cx,cy+148*s,10*s,10*s,n=12),WHITE,BLACK,3*s)
    if txt:d.text(txt,cx,cy-5*s,34*s,RED)
    return d
def bank(cx,cy,sc=1,col=BLUE,face=False):
    d=D();s=sc
    d.shape([(cx-280*s,cy-60*s),(cx,cy-190*s),(cx+280*s,cy-60*s),(cx-280*s,cy-60*s)],WHITE,BLACK,8*s)
    for i in range(5):
        x=cx-210*s+i*105*s
        d.shape(rrect(x-22*s,cy-40*s,x+22*s,cy+150*s,6*s),col,BLACK,6*s)
    d.shape(rrect(cx-300*s,cy+150*s,cx+300*s,cy+195*s,8*s),col,BLACK,7*s)
    d.text("€",cx,cy-95*s,70*s,GREEN)
    if face:
        d.stroke(ell(cx,cy+110*s,70*s,40*s,15,165,14),RED,9*s)
    return d
def smile(cx,cy,sc=1):
    d=D();s=sc
    d.shape(ell(cx,cy,80*s,80*s),WHITE,RED,8*s)
    for dx in(-28,28):d.shape(ell(cx+dx*s,cy-20*s,8*s,12*s,n=12),RED,RED,2)
    d.stroke(ell(cx,cy+5*s,45*s,35*s,10,170,14),RED,9*s)
    return d
def bigtext(t,cx,cy,sz,c=BLACK):
    return D().text(t,cx,cy,sz,c)
def cross(cx,cy,sc=1,c=RED):
    s=sc;return D().stroke([(cx-70*s,cy-70*s),(cx+70*s,cy+70*s)],c,22*s).stroke([(cx+70*s,cy-70*s),(cx-70*s,cy+70*s)],c,22*s)
def check(cx,cy,sc=1,c=GREEN):
    s=sc;return D().stroke([(cx-80*s,cy),(cx-25*s,cy+60*s),(cx+85*s,cy-70*s)],c,26*s)
def arrow(x0,y0,x1,y1,c=RED,w=14):
    a=math.atan2(y1-y0,x1-x0);h=45
    d=D().stroke([(x0,y0),(x1,y1)],c,w)
    d.stroke([(x1-h*math.cos(a-0.5),y1-h*math.sin(a-0.5)),(x1,y1),(x1-h*math.cos(a+0.5),y1-h*math.sin(a+0.5))],c,w);return d
def calendar(cx,cy,sc=1,txt="93 €"):
    d=D();s=sc;w=420*s;h=330*s
    d.shape(rrect(cx-w/2,cy-h/2,cx+w/2,cy+h/2,18*s),WHITE,BLACK,7*s)
    d.shape([(cx-w/2,cy-h/2),(cx+w/2,cy-h/2),(cx+w/2,cy-h/2+60*s),(cx-w/2,cy-h/2+60*s),(cx-w/2,cy-h/2)],RED,BLACK,7*s)
    d.text("12 MOIS",cx,cy-h/2+30*s,36*s,WHITE)
    for r in range(3):
        for c in range(4):
            x=cx-w/2+55*s+c*103*s;y=cy-h/2+120*s+r*75*s
            d.shape(rrect(x-40*s,y-27*s,x+40*s,y+27*s,8*s),WHITE,BLUE,4*s)
            d.text(txt,x,y,26*s,BLUE)
    return d
def coin(cx,cy,sc=1,txt="€"):
    s=sc;d=D().shape(ell(cx,cy,65*s,65*s),WHITE,GREEN,9*s);d.shape(ell(cx,cy,48*s,48*s),None,GREEN,4*s);d.text(txt,cx,cy,52*s,GREEN);return d
def piggy(cx,cy,sc=1):
    d=D();s=sc
    d.shape(ell(cx,cy,170*s,125*s),WHITE,BLACK,8*s)
    d.shape([(cx-90*s,cy-110*s),(cx-70*s,cy-185*s),(cx-30*s,cy-120*s)],WHITE,BLACK,7*s)
    d.shape(rrect(cx+140*s,cy-35*s,cx+205*s,cy+35*s,16*s),WHITE,BLACK,7*s)
    d.shape(ell(cx+75*s,cy-45*s,10*s,10*s,n=10),BLACK,BLACK,2)
    for dx in(-90,70):d.shape(rrect(cx+dx*s-22*s,cy+100*s,cx+dx*s+22*s,cy+175*s,10*s),WHITE,BLACK,7*s)
    d.stroke([(cx-35*s,cy-122*s),(cx+25*s,cy-122*s)],BLACK,10*s)
    d.shape(ell(cx-5*s,cy-195*s,38*s,38*s),WHITE,GREEN,7*s);d.text("€",cx-5*s,cy-195*s,40*s,GREEN)
    return d
def card(cx,cy,sc=1,txt=None,col=BLUE):
    d=D();s=sc
    d.shape(rrect(cx-170*s,cy-105*s,cx+170*s,cy+105*s,22*s),col,BLACK,7*s)
    d.shape(rrect(cx-120*s,cy-60*s,cx-60*s,cy-10*s,8*s),WHITE,BLACK,4*s)
    d.stroke([(cx-130*s,cy+50*s),(cx+130*s,cy+50*s)],WHITE,10*s)
    if txt:d.text(txt,cx+60*s,cy-30*s,40*s,WHITE)
    return d
def laptop(cx,cy,sc=1):
    d=D();s=sc
    d.shape(rrect(cx-170*s,cy-130*s,cx+170*s,cy+70*s,14*s),WHITE,BLACK,8*s)
    d.shape([(cx-210*s,cy+70*s),(cx+210*s,cy+70*s),(cx+240*s,cy+115*s),(cx-240*s,cy+115*s),(cx-210*s,cy+70*s)],BLUE,BLACK,7*s)
    d.stroke([(cx-110*s,cy+30*s),(cx-40*s,cy-20*s),(cx+10*s,cy+5*s),(cx+110*s,cy-85*s)],GREEN,14*s)
    d.stroke([(cx+55*s,cy-90*s),(cx+112*s,cy-88*s),(cx+105*s,cy-30*s)],GREEN,14*s)
    return d
def bubble(cx,cy,w,h,lines,sz=46,c=BLACK,tail='down'):
    d=D();p=rrect(cx-w/2,cy-h/2,cx+w/2,cy+h/2,40)
    d.shape(p,WHITE,BLACK,7)
    tx=cx-w*0.2
    d.shape([(tx,cy+h/2-3),(tx-30,cy+h/2+50),(tx+45,cy+h/2-3)],WHITE,BLACK,7)
    n=len(lines)
    for i,l in enumerate(lines):
        d.text(l,cx,cy+(i-(n-1)/2)*sz*1.3,sz,c if isinstance(c,tuple) else c[i])
    return d
def underline(x0,x1,y,c=RED):return D().stroke([(x0,y),((x0+x1)/2,y+8),(x1,y-2)],c,10)
REG={'person':person,'phone':phone,'bank':bank,'smile':smile,'bigtext':bigtext,'cross':cross,'check':check,'arrow':arrow,
 'calendar':calendar,'coin':coin,'piggy':piggy,'laptop':laptop,'card':card,'bubble':bubble,'underline':underline}
COL={'noir':BLACK,'rouge':RED,'vert':GREEN,'bleu':BLUE,'blanc':WHITE}
def build(spec):
    a=dict(spec);name=a.pop('d')
    for k,v in list(a.items()):
        if k in('c','shirt','col'):
            a[k]=COL[v] if isinstance(v,str) else [COL[x] for x in v]
    for k in('son','mot'):a.pop(k,None)
    return REG[name](**a)
