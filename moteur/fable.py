#!/usr/bin/env python3.13
# Moteur "Les fables de l'argent" : JSON -> vidéo 1080x1920 (tableau blanc + voix + karaoké + miniature)
import sys,os,json,math,hashlib,asyncio,subprocess,wave,re
import numpy as np
from PIL import Image,ImageDraw,ImageFilter
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import certifi; certifi.where=lambda:'/root/.ccr/ca-bundle.crt' if os.path.exists('/root/.ccr/ca-bundle.crt') else os.environ.get('SSL_CERT_FILE','')
import doodles as dd
from doodles import font,FB
W,H,FPS,T0=1080,1920,30,0.1
HEAD=330
SR=44100
TRAV=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','travail')
os.makedirs(TRAV,exist_ok=True)

# ---------- voix ----------
async def _tts(text,path):
    import edge_tts
    c=edge_tts.Communicate(text,'fr-FR-HenriNeural',rate='+6%',pitch='-4Hz',boundary='WordBoundary')
    words=[];f=open(path,'wb')
    async for x in c.stream():
        if x['type']=='audio':f.write(x['data'])
        elif x['type']=='WordBoundary':words.append((x['text'],x['offset']/1e7,x['duration']/1e7))
    f.close();return words
def voix(text):
    h=hashlib.md5(text.encode()).hexdigest()[:12];mp3=f'{TRAV}/{h}.mp3';js=f'{TRAV}/{h}.json';wv=f'{TRAV}/{h}.wav'
    if not os.path.exists(js):
        words=asyncio.run(_tts(text,mp3));json.dump(words,open(js,'w'))
        subprocess.run(['ffmpeg','-y','-loglevel','error','-i',mp3,'-ar',str(SR),'-ac','1',wv],check=True)
    w=wave.open(wv);a=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(np.float32)/32768
    return a,json.load(open(js))

# ---------- sons synthétisés ----------
rng=np.random.default_rng(7)
def _t(d):return np.arange(int(SR*d))/SR
def s_feutre(d):
    n=rng.standard_normal(len(_t(d)));k=np.ones(6)/6;n=np.convolve(n,k,'same')
    return n*0.10*(0.6+0.4*np.sin(2*np.pi*14*_t(d)))*np.minimum(1,np.minimum(_t(d)*40,(d-_t(d))*40))
def s_page():
    t=_t(0.5);n=rng.standard_normal(len(t));n=np.convolve(n,np.ones(30)/30,'same')*6
    return n*np.sin(np.pi*t/0.5)**2*0.35
def s_caisse():
    t=_t(1.0);x=sum(np.sin(2*np.pi*f*t)*a for f,a in((2093,1),(3136,.7),(4186,.4)))*np.exp(-t*5)
    c=np.zeros_like(t);c[:600]=rng.standard_normal(600)*np.linspace(1,0,600);return (x*0.25+c*0.3)
def s_tambour():
    t=_t(0.6);f=90*np.exp(-t*8)+45;return np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*7)*0.9
def s_bulle():
    t=_t(0.25);f=400+1400*t/0.25;return np.sin(2*np.pi*np.cumsum(f)/SR)*np.sin(np.pi*t/0.25)*0.4
SONS={'caisse':s_caisse,'tambour':s_tambour,'bulle':s_bulle}

# ---------- page / rendu ----------
GRAYL=(150,150,150)
def plen(p):return sum(math.dist(p[i],p[i+1]) for i in range(len(p)-1))
def render_final(d,S=2):
    xs=[];ys=[]
    for o in d.ops:
        for x,y in o['pts']:xs.append(x);ys.append(y)
    x0=int(max(0,min(xs)-120));y0=int(max(0,min(ys)-120));x1=int(min(W,max(xs)+120));y1=int(min(H,max(ys)+120))
    im=Image.new('RGBA',((x1-x0)*S,(y1-y0)*S),(0,0,0,0));g=ImageDraw.Draw(im)
    def P(p):return [((x-x0)*S,(y-y0)*S) for x,y in p]
    def line(pts,c,w):
        pp=P(pts);g.line(pp,fill=c+(255,),width=max(1,int(w*S)),joint='curve')
        r=w*S/2
        for x,y in (pp[0],pp[-1]):g.ellipse([x-r,y-r,x+r,y+r],fill=c+(255,))
    for o in d.ops:
        if o['k']=='f':
            if o['fill']:g.polygon(P(o['pts']),fill=o['fill']+(255,))
            line(o['pts'],o['c'],o['w'])
        elif o['k']=='s':line(o['pts'],o['c'],o['w'])
        else:g.text(((o['x']-x0)*S,(o['y']-y0)*S),o['t'],font=font(o['sz']*S),fill=o['c']+(255,))
    return im.resize((x1-x0,y1-y0),Image.LANCZOS),(x0,y0)
def tip_and_gray(d,prog,imd):
    g=ImageDraw.Draw(imd)
    """dessine le trait gris jusqu'à la fraction prog ; renvoie la pointe"""
    ls=[(plen(o['pts']) if o['k']!='t' else (o['pts'][1][0]-o['pts'][0][0])*0.8) for o in d.ops]
    tot=sum(ls) or 1;dist=prog*tot;tip=None
    for o,l in zip(d.ops,ls):
        if dist<=0:break
        fr=min(1,dist/max(l,1e-6));dist-=l
        if o['k']=='t':
            x0=o['pts'][0][0];wid=o['pts'][1][0]-x0
            tmp=Image.new('L',(W,H),0);ImageDraw.Draw(tmp).text((o['x'],o['y']),o['t'],font=font(o['sz']),fill=255)
            m=Image.new('L',(W,H),0);ImageDraw.Draw(m).rectangle([0,0,x0+wid*fr,H],fill=255)
            from PIL import ImageChops
            imd.paste(GRAYL,mask=ImageChops.multiply(tmp,m))
            tip=(x0+wid*fr,o['pts'][0][1])
        else:
            p=o['pts'];acc=0;seg=[p[0]];target=fr*plen(p)
            for i in range(len(p)-1):
                dl=math.dist(p[i],p[i+1])
                if acc+dl>=target:
                    t=(target-acc)/dl if dl else 0;seg.append((p[i][0]+(p[i+1][0]-p[i][0])*t,p[i][1]+(p[i+1][1]-p[i][1])*t));break
                seg.append(p[i+1]);acc+=dl
            if len(seg)>1:g.line(seg,fill=GRAYL,width=4,joint='curve')
            tip=seg[-1]
    return tip
def hand_sprite():
    S=2;im=Image.new('RGBA',(520*S,520*S),(0,0,0,0));g=ImageDraw.Draw(im)
    def L(a,b,c,w):g.line([(a[0]*S,a[1]*S),(b[0]*S,b[1]*S)],fill=c,width=w*S)
    ox,oy=20,500
    L((ox+20,oy-20),(ox+190,oy-190),(0,0,0,255),44);L((ox+20,oy-20),(ox+190,oy-190),(25,118,210,255),32)
    L((ox,oy),(ox+30,oy-30),(0,0,0,255),22)
    g.ellipse([(ox+150)*S,(oy-300)*S,(ox+330)*S,(oy-120)*S],fill=(245,245,245,255),outline=(0,0,0,255),width=6*S)
    for i in range(3):
        cx=ox+170+i*28;cy=oy-175-i*22
        g.ellipse([(cx-26)*S,(cy-26)*S,(cx+26)*S,(cy+26)*S],fill=(245,245,245,255),outline=(0,0,0,255),width=5*S)
    L((ox+300,oy-250),(ox+500,oy-500),(0,0,0,255),64);L((ox+300,oy-250),(ox+500,oy-500),(245,245,245,255),52)
    im=im.resize((520,520),Image.LANCZOS);return im,(ox,oy)
HAND,HOFF=hand_sprite()

def header(titre,par):
    im=Image.new('RGB',(W,HEAD),(0,0,0));g=ImageDraw.Draw(im)
    sz=150
    while font(sz).getlength(titre)>960:sz-=4
    g.text((W/2,105),titre,font=font(sz),fill=(255,255,255),anchor='mm')
    sz2=84
    while font(sz2).getlength(par)>960:sz2-=4
    g.text((W/2,235),par,font=font(sz2),fill=(0,200,83),anchor='mm')
    return im

def ease(x):x=min(1,max(0,x));return x*x*(3-2*x)

# ---------- miniature ----------
def miniature(m,path,titre,par):
    S=1;im=Image.new('RGB',(W,H),(8,10,28));px=np.zeros((H,W,3),np.float32)
    yy,xx=np.mgrid[0:H,0:W];halo=m.get('halo',(229,57,53))
    r=np.sqrt((xx-540)**2+((yy-900)*0.8)**2);k=np.clip(1-r/800,0,1)**1.6
    base=np.array([8,10,28],np.float32);px[:]=base+k[...,None]*(np.array(halo,np.float32)*0.75-base*0.2)
    im=Image.fromarray(px.clip(0,255).astype(np.uint8));SS=2
    big=im.resize((W*SS,H*SS),Image.LANCZOS).convert('RGBA');g=ImageDraw.Draw(big)
    def P(p):return [(x*SS,y*SS) for x,y in p]
    def shp(pts,fill,out=(0,0,0),w=10):
        g.polygon(P(pts),fill=fill);g.line(P(pts),fill=out,width=w*SS,joint='curve')
    def txt(s,x,y,sz,fill,stroke=0,anchor='mm'):
        g.text((x*SS,y*SS),s,font=font(sz*SS),fill=fill,anchor=anchor,stroke_width=stroke*SS,stroke_fill=(0,0,0))
    # titre
    sz=190
    while font(sz).getlength(titre)>980:sz-=4
    txt(titre,540,190,sz,(255,255,255),14);sz2=100
    while font(sz2).getlength(par)>980:sz2-=4
    txt(par,540,345,sz2,(0,230,100),10)
    if m.get("scene")=="banque":
        # 0 € -> 10 000 € : banque géante, clavier, main géante, billets fantômes
        cx,cy=540,760
        shp([(cx-330,cy-70),(cx,cy-230),(cx+330,cy-70),(cx-330,cy-70)],(235,235,245))
        for i in range(5):
            x=cx-250+i*125;shp(dd.rrect(x-30,cy-45,x+30,cy+190,8),(245,245,250),w=8)
        shp(dd.rrect(cx-360,cy+190,cx+360,cy+250,10),(60,110,220))
        txt("€",cx,cy-110,110,(0,170,80),6)
        # billets fantômes qui sortent de nulle part
        for (bx,by,a_) in ((150,1110,-12),(930,1100,12),(190,1270,8),(890,1280,-8)):
            sh=Image.new('RGBA',(W*SS,H*SS),(0,0,0,0));sg=ImageDraw.Draw(sh)
            sg.rounded_rectangle([(bx-110)*SS,(by-55)*SS,(bx+110)*SS,(by+55)*SS],radius=10*SS,fill=(0,200,100,70),outline=(255,255,255,200),width=6*SS)
            sg.text((bx*SS,by*SS),"€",font=font(70*SS),fill=(255,255,255,230),anchor='mm')
            sh=sh.rotate(a_,center=(bx*SS,by*SS));big.alpha_composite(sh);g=ImageDraw.Draw(big)
        # portable + écran vert
        shp(dd.rrect(300,1330,780,1590,24),(35,40,60),(255,255,255),9);shp(dd.rrect(330,1360,750,1560,14),(10,50,35),(0,230,100),6)
        txt("+10 000 €",540,1400,78,(0,230,100),3)
        shp([(250,1590),(830,1590),(880,1650),(200,1650),(250,1590)],(60,110,220),(255,255,255),8)
        # main géante qui tape
        shp([(380,1800),(440,1600),(450,1520),(500,1510),(505,1630),(540,1490),(595,1490),(590,1630),(630,1500),(685,1512),(670,1650),(720,1550),(765,1570),(740,1700),(800,1800),(380,1800)],(245,245,245),(0,0,0),10)
    elif m.get("scene")=="carte":
        # carte bancaire géante qui aspire des billets, main géante qui glisse la carte
        cx=540
        shp(dd.rrect(cx-340,780,cx+340,1180,50),(60,110,220),(255,255,255),10)
        shp(dd.rrect(cx-270,860,cx-150,950,14),(235,235,245),(0,0,0),6)
        g.line(P([(cx-300,1060),(cx+300,1060)]),fill=(255,255,255),width=20*SS)
        txt("0 € ?",cx+110,905,110,(255,255,255),6)
        for (bx,by,a_) in ((170,520,-14),(900,540,12),(230,1380,10),(870,1400,-10)):
            sh=Image.new('RGBA',(W*SS,H*SS),(0,0,0,0));sg=ImageDraw.Draw(sh)
            sg.rounded_rectangle([(bx-110)*SS,(by-55)*SS,(bx+110)*SS,(by+55)*SS],radius=10*SS,fill=(215,30,35,150),outline=(255,255,255,220),width=6*SS)
            sg.text((bx*SS,by*SS),"€",font=font(70*SS),fill=(255,255,255,240),anchor='mm')
            sh=sh.rotate(a_,center=(bx*SS,by*SS));big.alpha_composite(sh);g=ImageDraw.Draw(big)
        shp(dd.rrect(300,1250,780,1560,24),(35,40,60),(255,255,255),9);shp(dd.rrect(330,1280,750,1530,14),(40,10,15),(215,30,35),6)
        txt("-2 500 €/an",540,1405,56,(255,90,90),3)
        shp([(380,1800),(440,1600),(450,1580),(500,1570),(505,1690),(540,1560),(595,1560),(590,1690),(630,1570),(685,1582),(670,1700),(720,1610),(765,1630),(740,1760),(800,1800),(380,1800)],(245,245,245),(0,0,0),10)
    elif m.get("scene")=="soldes":
        # étiquette géante "200 € barré -> 100 €" qui pend d'un piège ; pièce verte en appât ; main géante
        cx=540
        g.line(P([(cx,380),(cx,560)]),fill=(255,255,255),width=8*SS)
        shp([(cx-330,560),(cx+330,560),(cx+330,1010),(cx-330,1010),(cx-330,560)],(235,235,245),(0,0,0),10)
        g.ellipse([(cx-18)*SS,(580-18)*SS,(cx+18)*SS,(580+18)*SS],fill=(8,10,28))
        txt("SOLDES",cx-60,690,110,(215,30,35),6)
        txt("200 €",cx-120,810,100,(90,90,100),0);g.line(P([(cx-270,810),(cx+30,810)]),fill=(215,30,35),width=14*SS)
        txt("100 €",cx+130,930,130,(20,20,30),0)
        shp(dd.ell(cx+300,545,95,95),(215,30,35),(255,255,255),8);txt("-50%",cx+300,547,52,(255,255,255),3)
        # piège
        shp(dd.rrect(cx-330,1130,cx+330,1250,16),(60,110,220),(255,255,255),9)
        for i in range(8):
            x=cx-290+i*83;shp([(x,1130),(x+41,1050),(x+82,1130),(x,1130)],(245,245,250),(255,255,255),6)
        shp(dd.ell(cx,1190,70,70),(0,170,80),(255,255,255),8);txt("€",cx,1192,80,(255,255,255),4)
        shp([(380,1800),(440,1600),(450,1520),(500,1510),(505,1630),(540,1490),(595,1490),(590,1630),(630,1500),(685,1512),(670,1650),(720,1550),(765,1570),(740,1700),(800,1800),(380,1800)],(245,245,245),(0,0,0),10)
    elif m.get("scene")=="prix":
        # étiquette 9,99 € accrochée à un hameçon, pièce d'1 centime, main géante
        cx=540
        g.line(P([(cx,380),(cx,640)]),fill=(255,255,255),width=8*SS)
        g.arc([ (cx-60)*SS,600*SS,(cx+60)*SS,720*SS],start=300,end=180,fill=(255,255,255),width=8*SS)
        shp([(cx-330,820),(cx+250,820),(cx+360,950),(cx+250,1080),(cx-330,1080),(cx-330,820)],(235,235,245),(0,0,0),10)
        g.ellipse([(cx+270-14)*SS,(950-14)*SS,(cx+270+14)*SS,(950+14)*SS],fill=(8,10,28))
        txt("9",cx-230,950,230,(215,30,35),8,'mm');txt(",99 €",cx+20,955,200,(20,20,30),0,'mm')
        g.line(P([(cx,720),(cx,820)]),fill=(255,255,255),width=8*SS)
        shp(dd.ell(cx-250,1260,120,120),(0,170,80),(255,255,255),8);txt("0,01 €",cx-250,1262,52,(255,255,255),4)
        shp(dd.ell(cx+250,1260,120,120),(60,110,220),(255,255,255),8);txt("10 €",cx+250,1262,70,(255,255,255),4)
        txt("VS",cx,1262,80,(255,255,255),6)
        shp([(380,1800),(440,1600),(450,1520),(500,1510),(505,1630),(540,1490),(595,1490),(590,1630),(630,1500),(685,1512),(670,1650),(720,1550),(765,1570),(740,1700),(800,1800),(380,1800)],(245,245,245),(0,0,0),10)
    else:
        # banque géante
        cx,cy=540,820
        shp([(cx-330,cy-70),(cx,cy-230),(cx+330,cy-70),(cx-330,cy-70)],(235,235,245))
        for i in range(5):
            x=cx-250+i*125;shp(dd.rrect(x-30,cy-45,x+30,cy+190,8),(245,245,250),w=8)
        shp(dd.rrect(cx-360,cy+190,cx+360,cy+250,10),(60,110,220))
        txt("€",cx,cy-110,110,(0,170,80),6)
        # poids DETTES (suspendu) à gauche
        for i in range(7):g.ellipse([(180-14)*SS,(520+i*38-14)*SS,(180+14)*SS,(520+i*38+14)*SS],outline=(190,190,200),width=7*SS)
        shp([(110,790),(250,790),(300,1010),(60,1010),(110,790)],(25,25,30),(255,255,255),8)
        txt("DETTES",180,900,40,(255,255,255))
        # sac +112 € à droite
        shp(dd.ell(860,1030,170,150),(0,170,80),(255,255,255),8)
        shp([(820,890),(900,890),(930,830),(790,830),(820,890)],(0,170,80),(255,255,255),8)
        txt("+112 €",860,1035,66,(255,255,255),5)
        # téléphone prisonnier + main géante
        shp(dd.rrect(380,1160,700,1620,50),(35,40,60),(255,255,255),9);shp(dd.rrect(410,1200,670,1560,25),(200,225,255),(255,255,255),5)
        txt("1000 €",540,1380,70,(200,30,30),4)
        for i,x in enumerate((340,540,740)):g.line(P([(x-40,1150+i*0),(x+60,1620)]),fill=(255,255,255),width=0)
        shp([(300,1700),(380,1500),(420,1230),(470,1220),(480,1400),(520,1200),(570,1195),(575,1400),(620,1205),(665,1215),(660,1420),(700,1260),(745,1275),(720,1560),(790,1700),(300,1700)],(245,245,245),(0,0,0),10)
    # bandeau rouge
    g.rectangle([0,1665*SS,W*SS,1850*SS],fill=(215,30,35));txt(m.get('accroche','1000 € → 1112 €'),540,1757,100,(255,255,255),0)
    big.convert('RGB').resize((W,H),Image.LANCZOS).save(path,quality=92);return Image.open(path).convert('RGB')

# ---------- main ----------
def main(jf,outdir):
    spec=json.load(open(jf));titre=spec['titre'];par=spec['parenthese'];name=os.path.splitext(os.path.basename(jf))[0]
    os.makedirs(outdir,exist_ok=True)
    thumbp=f'{outdir}/{name}-miniature.jpg';thumb=miniature(spec['miniature'],thumbp,titre,par)
    # voix + chronologie
    t=0.0;voice=[];sents=[];draws=[];scenes=[0.0];sfx=[]  # scenes: temps du début de chaque page
    pages=[];cur=-1
    for ph in spec['phrases']:
        gap=0.6 if ph.get('nouvelle_page') else 0.2
        if ph.get('nouvelle_page') or cur<0:
            cur+=1
            if cur>0:scenes.append(t);sfx.append((t,'page'))
            t+=gap if cur>0 else 0
        else:t+=gap
        a,words=voix(ph['texte']);st=t;voice.append((st,a));
        sents.append(dict(t=st,words=[(w,st+o,dur) for w,o,dur in words],end=st+len(a)/SR,page=cur))
        for d in ph.get('dessins',[]):
            m=d.get('mot',0)
            if isinstance(m,str):
                idx=next((i for i,(w,o,du) in enumerate(words) if re.sub(r'\W','',w.lower()).startswith(re.sub(r'\W','',m.lower()))),0)
            else:idx=min(m,len(words)-1)
            ds=st+words[idx][1]
            draws.append(dict(t=ds,page=cur,spec=d,son=d.get('son')))
        t=st+len(a)/SR
    total=t+0.7
    draws.sort(key=lambda x:x['t'])
    for i,d in enumerate(draws):
        nxt=next((e['t'] for e in draws[i+1:] if e['page']==d['page']),d['t']+1.4)
        d['dur']=max(0.5,min(1.5,nxt-d['t']-0.05))
        d['obj']=dd.build(d['spec']);d['img'],d['off']=render_final(d['obj'])
        sfx.append((d['t'],'feutre',d['dur']*0.7))
        if d['son']:sfx.append((d['t']+d['dur']*0.8,d['son']))
    # contrôle : jamais > 3 s sans dessin
    ts=[d['t'] for d in draws]+[total]
    gaps=[(round(b-a,1)) for a,b in zip(ts,ts[1:])]
    print([(round(a,1),round(b-a,1)) for a,b in zip(ts,ts[1:]) if b-a>2.6]);print('plus long intervalle sans dessin: %.1fs'%max(gaps),'| durée audio %.1fs'%total)
    # audio
    n=int((total+T0)*SR);track=np.zeros(n,np.float32)
    for st,a in voice:i=int((st+T0)*SR);track[i:i+len(a)]+=a[:max(0,n-i)]*1.0
    fx=np.zeros(n,np.float32)
    for e in sfx:
        s=e[1];snd=s_page() if s=='page' else s_feutre(e[2]) if s=='feutre' else SONS[s]()
        i=int((e[0]+T0)*SR);m=min(len(snd),n-i);fx[i:i+m]+=snd[:m]*(0.6 if s!='feutre' else 1)
    mix=track+fx*0.9;mix=np.clip(mix,-1,1)
    wp=f'{TRAV}/{name}-mix.wav';w=wave.open(wp,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix*32767).astype(np.int16).tobytes());w.close()
    # sous-titres karaoké
    def ts_(x):x+=T0;return '%d:%02d:%05.2f'%(int(x//3600),int(x%3600//60),x%60)
    fixes={'1000':'1 000','1112':'1 112'}
    ass=['[Script Info]','ScriptType: v4.00+','PlayResX: 1080','PlayResY: 1920','WrapStyle: 2','',
     '[V4+ Styles]','Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding',
     'Style: K,Liberation Sans,84,&H0053C800,&H00000000,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,0,0,1,7,0,2,60,60,380,1','',
     '[Events]','Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text']
    for s in sents:
        ws=s['words']
        for i in range(0,len(ws),4):
            ch=ws[i:i+4];txt=''
            for j,(w,o,du) in enumerate(ch):
                nxt=ch[j+1][1] if j+1<len(ch) else o+du
                txt+='{\\kf%d}%s '%(max(1,round((nxt-o)*100)),fixes.get(w,w))
            ass.append('Dialogue: 0,%s,%s,K,,0,0,0,,%s'%(ts_(ch[0][1]-0.03),ts_(ch[-1][1]+ch[-1][2]+0.12),txt.strip()))
    ap=f'{TRAV}/{name}.ass';open(ap,'w').write('\n'.join(ass))
    # vidéo
    mp4=f'{outdir}/{name}.mp4';hd=header(titre,par)
    cmd=['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',wp,
      '-vf',f"ass={ap}",'-af','loudnorm=I=-14:TP=-1.5:LRA=11','-c:v','libx264','-preset','medium','-crf','24','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','44100','-shortest','-movflags','+faststart',mp4]
    pr=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    canv=[Image.new('RGB',(W,H),(255,255,255)) for _ in scenes];done=set()
    nfr=int((total+T0)*FPS);tb=thumb.tobytes();TR=0.55
    for f in range(nfr):
        t=f/FPS-T0
        if t<0:pr.stdin.write(tb);continue
        pg=max(i for i,s in enumerate(scenes) if s<=t)
        for i,d in enumerate(draws):   # incruste les dessins terminés
            if i not in done and t>=d['t']+d['dur']:
                canv[d['page']].paste(d['img'],d['off'],d['img']);done.add(i)
        tr=ease((t-scenes[pg])/TR) if pg>0 and t-scenes[pg]<TR else 1
        def page_with(p):
            im=canv[p].copy();tip=None
            for i,d in enumerate(draws):
                if d['page']==p and i not in done and d['t']<=t:
                    pr1=(t-d['t'])/d['dur']
                    if pr1<0.7:tip=tip_and_gray(d['obj'],pr1/0.7,im)
                    else:
                        tip_and_gray(d['obj'],1,im);q=(pr1-0.7)/0.3;iw,ih=d['img'].size
                        m=Image.new('L',(iw,ih),0);ImageDraw.Draw(m).rectangle([0,0,iw*q,ih],fill=255)
                        a=d['img'].copy();a.putalpha(Image.fromarray(np.minimum(np.array(a.split()[3]),np.array(m))))
                        im.paste(a,d['off'],a);tip=(d['off'][0]+iw*q,d['off'][1]+ih*0.5)
            return im,tip
        if tr<1:
            a,_=page_with(pg-1);b,_=page_with(pg);fr=Image.new('RGB',(W,H));sh=int(W*tr)
            fr.paste(a,(-sh,0));fr.paste(b,(W-sh,0));tip=None
        else:fr,tip=page_with(pg)
        if tip:
            h=(int(tip[0]-HOFF[0]),int(tip[1]-HOFF[1]));fr.paste(HAND,h,HAND)
        fr.paste(hd,(0,0));pr.stdin.write(fr.tobytes())
    pr.stdin.close();pr.wait()
    print('ok',mp4,os.path.getsize(mp4)//1024,'Ko')
if __name__=='__main__':main(sys.argv[1],sys.argv[2])
