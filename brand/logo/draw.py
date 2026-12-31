# Draws the Ghostaff logo and the options kept beside it, from Rubik at weight 650. From the repo root:
#   uvx --from 'fonttools[woff]' --with skia-pathops python brand/logo/draw.py
import math
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.svgPathPen import SVGPathPen
import pathops
HERE=Path(__file__).resolve().parent
FONT=HERE.parents[1]/'node_modules/@fontsource-variable/rubik/files/rubik-latin-wght-normal.woff2'
f=instantiateVariableFont(TTFont(FONT),{'wght':650});gs=f.getGlyphSet();c=f.getBestCmap()
P=pathops.Path
def glyph(n,x=0,y=0,sx=1):
    p=P();gs[n].draw(TransformPen(p.getPen(glyphSet=gs),(sx,0,0,1,x,y)));p.simplify();return p
def op(a,b,k): return pathops.op(a,b,k)
U,D,I=pathops.PathOp.UNION,pathops.PathOp.DIFFERENCE,pathops.PathOp.INTERSECTION
def ell(cx,cy,rx,ry,rot=0):
    p=P();q=p.getPen();k=.5523;t=math.radians(rot)
    def z(x,y):return(cx+x*math.cos(t)-y*math.sin(t),cy+x*math.sin(t)+y*math.cos(t))
    q.moveTo(z(rx,0));q.curveTo(z(rx,k*ry),z(k*rx,ry),z(0,ry));q.curveTo(z(-k*rx,ry),z(-rx,k*ry),z(-rx,0));q.curveTo(z(-rx,-k*ry),z(-k*rx,-ry),z(0,-ry));q.curveTo(z(k*rx,-ry),z(rx,-k*ry),z(rx,0));q.closePath();return p
def eyes(cx,cy,s=1,gap=86): return op(ell(cx-gap,cy,46*s,74*s,4),ell(cx+gap,cy,46*s,74*s,-4),U)
def word(repl={},track=-14,ff=False):
    out=P();x=0;pos={}
    seq=['G','h','o','s','t','a']+(['ff'] if ff else ['f','f'])
    for i,ch in enumerate(seq):
        n='f_f' if ch=='ff' else c[ord(ch)];pos[ch]=x
        out=op(out,repl[ch](x) if ch in repl else glyph(n,x),U);x+=gs[n].width+track
    return out,pos
def oeyes(x): return op(op(glyph(c[ord('o')],x),ell(x+303,260,200,170),U),eyes(x+303,300,.95,78),D)
# wave: the double f's shared bar ripples like cloth
def poly(pts):
    p=P();q=p.getPen();q.moveTo(pts[0]);[q.lineTo(z) for z in pts[1:]];q.closePath();return p
def rect(l,b,r,t): return poly([(l,b),(r,b),(r,t),(l,t)])
def wf(x):
    g=glyph('f_f',x);cut=op(g,rect(x-50,388,x+1200,527),D)
    stems=op(glyph('f_f',x),rect(x-50,300,x+1200,380),I);xs=[]
    for con in stems.contours: xs.append((con.bounds[0],con.bounds[2]))
    for l,r in xs: cut=op(cut,rect(l,370,r,560),U)
    l=x+34;r=g.bounds[2]+30;N=120;A=30;H=60
    l+=H*.45;r-=H*.45;w=3*math.pi/(r-l);N=160
    y=lambda x:457+A*math.sin((x-l)*w+math.pi)
    up,dn=[],[]
    for i in range(N+1):
        X=l+(r-l)*i/N;sl=A*w*math.cos((X-l)*w+math.pi);n=math.hypot(1,sl)
        up.append((X-sl/n*H,y(X)+H/n));dn.append((X+sl/n*H,y(X)-H/n))
    band=poly(up+dn[::-1])
    for X in (l,r): band=op(band,ell(X,y(X),H,H),U)
    return op(cut,band,U)
def tail(end=1460,deep=0):
    t=P();q=t.getPen();k=(end-600)/860;X=lambda v:600+(v-600)*k;d=deep
    q.moveTo((49,330));q.curveTo((49,-40),(230,-235+d),(600,-235+d));q.curveTo((X(880),-235+d),(X(1000),-120),(X(1200),-120));q.curveTo((X(1320),-120),(X(1400),-160),(end,-215))
    q.curveTo((X(1420),-120),(X(1330),-50),(X(1190),-50));q.curveTo((X(980),-50),(X(850),-130+d),(620,-130+d));q.curveTo((480,-130+d),(400,-80),(360,-5));q.lineTo((200,60));q.lineTo((120,330));q.closePath();return t
def mix(o,t): return op(word({'o':o,'ff':wf},ff=True)[0],t,U)
def scaled(k,m):
    # the long tail itself, shrunk as one piece from where it leaves the G, so its curve stays the same
    t=P();tail(1460,0).draw(TransformPen(t.getPen(),(k,0,0,m,49*(1-k),330*(1-m))));X=49+k*311;Y=330-335*m
    return op(t,poly([(X,Y),(X-6,Y+60),(X-10,130),(92,200),(92,120),(102,60),(X-30,Y+12)]),U)
opts={'M':mix(oeyes,scaled(.54,.94)),'N':mix(oeyes,scaled(.45,.96)),'O':mix(oeyes,scaled(.37,.97))}

def lig():
    x=sum(gs[c[ord(h)]].width-14 for h in 'Ghosta')
    st=op(glyph('f_f',x),rect(x-50,300,x+1200,380),I)
    return x,max((k.bounds[0],k.bounds[2]) for k in st.contours)
FX,(SL,SR)=lig()
def foot(way,k=.505,m=.94):
    # the G's tail again, hung from the last f's stem; way 1 sweeps right, -1 back under the word
    t=P();tail(1460,0).draw(TransformPen(t.getPen(),(way*k,0,0,m,(SL if way>0 else SR)-way*49*k,330*(1-m))))
    lo,hi=(SL+35,SR) if way>0 else (SL,SR-35)
    t=op(t,rect(lo,330-335*m,hi,335),U)
    return op(op(opts['M'],rect(SL-1,-20,SR+1,330),D),t,U)
def bartail(x,ext=300,taper=470):
    # the shared bar runs on past the last f and thins out into a tail
    g=glyph('f_f',x);cut=op(g,rect(x-50,388,x+1200,527),D)
    for con in op(glyph('f_f',x),rect(x-50,300,x+1200,380),I).contours: cut=op(cut,rect(con.bounds[0],370,con.bounds[2],560),U)
    A=30;H=60;l=x+34+H*.45;r0=g.bounds[2]+30-H*.45;w=3*math.pi/(r0-l);r=r0+ext;N=260
    def y(X):
        e=max(0,(X-SR)/(r-SR));return 457+(A+34*e)*math.sin((X-l)*w*(1-.12*e)+math.pi)
    up,dn=[],[]
    for i in range(N+1):
        X=l+(r-l)*i/N;sl=(y(X+1)-y(X-1))/2;n=math.hypot(1,sl)
        q=min(1,(r-X)/taper);h=H*math.sin(q*math.pi/2)
        up.append((X-sl/n*h,y(X)+h/n));dn.append((X+sl/n*h,y(X)-h/n))
    return op(cut,op(poly(up+dn[::-1]),ell(l,y(l),H,H),U),U)
Gt=scaled(.54,.94)
opts['P']=foot(-1)
opts['Q']=foot(1)
opts['R']=op(word({'o':oeyes,'ff':bartail},ff=True)[0],Gt,U)
opts['S']=word({'o':oeyes,'ff':bartail},ff=True)[0]
for k,p in opts.items():
    s=SVGPathPen(None,ntos=lambda v:f'{v:.1f}'.rstrip('0').rstrip('.'));p.draw(TransformPen(s,(1,0,0,-1,0,760)));b=p.bounds
    box=f'{round(b[0])} {round(760-b[3])} {round(b[2]-b[0])} {round(b[3]-b[1])}'
    file=HERE/('ghostaff.svg' if k=='S' else f'options/{k}.svg')
    file.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}"><path fill="currentColor" d="{s.getCommands()}"/></svg>\n')
# The same logo in the parts that move on the website (src/scripts/logo.ts draws the bar of the ff itself).
import json
def cutff(x):
    g=glyph('f_f',x);cut=op(g,rect(x-50,388,x+1200,527),D)
    for con in op(glyph('f_f',x),rect(x-50,300,x+1200,380),I).contours: cut=op(cut,rect(con.bounds[0],370,con.bounds[2],560),U)
    return cut
letters,pos=word({'o':lambda x:rect(-9,-9,-8,-8),'ff':cutff},ff=True);letters=op(letters,rect(-20,-20,0,0),D)
def data(p):
    s=SVGPathPen(None,ntos=lambda v:f'{v:.1f}'.rstrip('0').rstrip('.'));p.draw(TransformPen(s,(1,0,0,-1,0,760)));return s.getCommands()
ox,fx=pos['o'],pos['ff']
(HERE/'parts.json').write_text(json.dumps({'letters':data(letters),'o':data(op(glyph(c[ord('o')],ox),ell(ox+303,260,200,170),U)),
    'eyesX':ox+303,'barStart':fx+61,'barEnd':round(glyph('f_f',fx).bounds[2]+3,1),'stemEnd':round(SR,1)},indent=1)+'\n')
