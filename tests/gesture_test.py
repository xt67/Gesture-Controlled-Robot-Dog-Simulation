#dev/creator=tubakhxn
import sys, os, json, math
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,ROOT)
from gesture_recognition import GestureRecognizer, classify_static
cfg=json.load(open(os.path.join(ROOT,'config','config.json')))
MCP_ANG={'thumb':-60,'index':-18,'middle':0,'ring':16,'pinky':32}
def hand(ext, cx=0.5, cy=0.5, rot=0.0, scale=0.25):
    pts=[None]*21; wx,wy=cx,cy+scale*0.55; pts[0]=(wx,wy)
    def P(ang,r): a=math.radians(ang+rot); return (wx+math.sin(a)*r*scale, wy-math.cos(a)*r*scale)
    base={'thumb':1,'index':5,'middle':9,'ring':13,'pinky':17}
    for name,i0 in base.items():
        ang=MCP_ANG[name]; mcp=P(ang*0.6,0.55)
        L=[0.30,0.22,0.18]
        if name=='thumb':
            pts[1]=P(-30,0.25);pts[2]=P(-45,0.5);pts[3]=P(-55,0.7 if name in ext else 0.45);pts[4]=P(-60,0.9 if name in ext else 0.4); continue
        pts[i0]=mcp
        if name in ext:
            for k in range(1,4): pts[i0+k]=(mcp[0]+math.sin(math.radians(ang*0.4+rot))*sum(L[:k])*scale*1.3, mcp[1]-math.cos(math.radians(ang*0.4+rot))*sum(L[:k])*scale*1.3)
        else:
            dx,dy=math.sin(math.radians(rot)),-math.cos(math.radians(rot))
            pts[i0+1]=(mcp[0]+dx*0.12*scale, mcp[1]+dy*0.12*scale)
            pts[i0+2]=(mcp[0]+dx*0.10*scale, mcp[1]+dy*0.02*scale+(-dx)*0*scale)
            pts[i0+3]=(wx+(mcp[0]-wx)*0.6, wy+(mcp[1]-wy)*0.55)
    return pts
ALL={'index','middle','ring','pinky'}
fails=0
def check(name,cond):
    global fails; print(('PASS' if cond else 'FAIL'),name); fails+= (not cond)
ONE={'index'}; TWO={'index','middle'}; THREE={'index','middle','ring'}
for rot in (0,25,-25,90):
    check(f'static fist rot{rot}', classify_static(hand(set(),rot=rot))[0]=='FIST')
    check(f'static one rot{rot}', classify_static(hand(ONE,rot=rot))[0]=='ONE')
    check(f'static two rot{rot}', classify_static(hand(TWO,rot=rot))[0]=='TWO')
    check(f'static three rot{rot}', classify_static(hand(THREE,rot=rot))[0]=='THREE')
    check(f'static five rot{rot}', classify_static(hand(ALL,rot=rot))[0]=='FIVE')
def feed(rec,lm,n,t0=[0.0]):
    out=None
    for _ in range(n):
        t0[0]+=0.033; out=rec.update(lm,0.95,t0[0])
    return out
rec=GestureRecognizer(cfg)
for cx,cy in ((0.5,0.5),(0.15,0.5),(0.85,0.5),(0.5,0.2),(0.2,0.8)):
    r=feed(rec,hand(ALL,cx=cx,cy=cy),12)
    check(f'5 fingers at ({cx},{cy}) -> straight forward only', r.vx>0 and r.vy==0 and r.wz==0 and not r.sit)
r=feed(rec,hand(ONE),12); check('1 finger -> BACKWARD vx<0, straight', r.vx<0 and r.vy==0 and r.wz==0 and r.name.startswith('BACKWARD'))
r=feed(rec,hand(TWO),12); check('2 fingers -> SIT, no motion', r.sit and r.vx==0 and r.vy==0 and r.name.startswith('SIT'))
r=feed(rec,hand(TWO),30); check('sit stays on while held', r.sit)
r=feed(rec,hand(ALL),12); check('5 fingers after sit -> stand + forward', (not r.sit) and r.vx>0)
r=feed(rec,hand(TWO),12); r=feed(rec,hand(set()),12); check('fist after sit -> stand up, STOP', (not r.sit) and r.vx==0 and r.name.startswith('STOP'))
r=feed(rec,hand(ALL),12); r=feed(rec,hand(set()),12); check('fist -> STOP, zero cmd', r.vx==0 and r.vy==0)
rec=GestureRecognizer(cfg); feed(rec,hand(ALL),8)
fl=[rec.update(hand(THREE),0.9,10+i*0.033).jump for i in range(4)]
check('3-finger flicker (4 frames) does not jump', not any(fl))
feed(rec,hand(ALL),8)
jumps=sum(rec.update(hand(THREE),0.9,20+i*0.033).jump for i in range(40))
check('3 fingers held 40 frames -> exactly 1 jump', jumps==1)
feed(rec,hand(ALL),8)
jumps=sum(rec.update(hand(THREE),0.9,40+i*0.033).jump for i in range(20))
check('re-armed after leaving gesture -> jumps again once', jumps==1)
rec=GestureRecognizer(cfg); feed(rec,hand(ALL),10)
seq=[ALL,{'index','middle','ring','pinky'}-{'pinky'},TWO,ONE]
acc=[]
for st in seq[1:3]:
    for _ in range(3): acc.append(feed(rec,hand(st),1))
check('fast fold 5->3->2 (3 frames each): no jump, no sit', not any(r.jump or r.sit for r in acc))
rec=GestureRecognizer(cfg); feed(rec,hand(ALL),10)
r=rec.update(None,0,100.0); r=rec.update(None,0,101.0)
check('lost tracking -> not tracking, zero command', (not r.tracking) and r.vx==0 and r.vy==0 and r.wz==0)
if __name__=='__main__':
    print('FAILS:',fails); sys.exit(1 if fails else 0)
