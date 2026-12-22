#dev/creator=tubakhxn
import os, sys, time, json, math
os.environ.setdefault("MUJOCO_GL", "egl")
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,ROOT); sys.path.insert(0,os.path.join(ROOT,'tests'))
import numpy as np, cv2
import gesture_test as G
T0=time.time()
SCRIPT=[(0,3,'five',(0.5,0.5)),(3,6,'one',(0.3,0.5)),(6,8,'fist',(0.5,0.5)),(8,12,'two',(0.7,0.4)),(12,15,'five',(0.2,0.6)),
        (15,17,'fist',(0.5,0.5)),(17,21,'three',(0.5,0.5)),(21,24,'five',(0.8,0.3)),(24,27,'lost',None)]
def scripted():
    t=time.time()-T0
    for a,b,kind,c in SCRIPT:
        if a<=t<b:
            if kind=='lost': return None
            ext={'five':G.ALL,'fist':set(),'one':{'index'},'two':{'index','middle'},'three':{'index','middle','ring'}}[kind]
            return G.hand(ext,cx=c[0],cy=c[1])
    return None
class FakeCap:
    def __init__(s,*a,**k): pass
    def isOpened(s): return True
    def set(s,*a): pass
    def read(s): time.sleep(0.03); return True, np.full((480,640,3),40,np.uint8)
    def release(s): pass
cv2.VideoCapture=FakeCap
import hand_tracking
class FakeTracker:
    backend='scripted-test'
    def detect(s,rgb): lm=scripted(); return lm,(0.97 if lm else 0.0)
    def close(s): pass
import webcam; webcam.HandTracker=FakeTracker
shots={}
orig_imshow=cv2.imshow
def imshow(n,img):
    t=time.time()-T0
    for mark in (2.5,10.5,19.5,25):
        if t>=mark and mark not in shots: shots[mark]=1; cv2.imwrite(os.path.join(__import__('tempfile').gettempdir(),f'go1_shot_{mark}.png'),img)
cv2.imshow=imshow; cv2.namedWindow=lambda *a,**k:None; cv2.resizeWindow=lambda *a,**k:None
cv2.setMouseCallback=lambda *a,**k:None; cv2.waitKey=lambda *a:255; cv2.getWindowProperty=lambda *a:1; cv2.destroyAllWindows=lambda:None
import dashboard, main as M
log=[]
orig_draw=dashboard.Dashboard.draw
def draw(self,s):
    log.append((time.time()-T0,s['gesture'],s['state'],s['dir'],s['vx'],s['vy'],s['z'],s['tilt'],s['jump_txt'],s['tracking'],s['fps']))
    orig_draw(self,s)
dashboard.Dashboard.draw=draw
sys.argv=['main.py','--selftest','30']
M.main()
last=-9
print(f"{'t':>5} {'gesture':26} {'state':18} {'dir':8} {'vx':>6} {'vy':>6} {'zmax':>5} {'tilt':>5} jump / hand / fps")
rows=[r for r in log]
for i in range(0,len(rows)):
    if rows[i][0]-last>=1.0:
        seg=[r for r in rows if rows[i][0]<=r[0]<rows[i][0]+1]; zmax=max(r[6] for r in seg); last=rows[i][0]; r=rows[i]
        print(f"{r[0]:5.1f} {r[1]:26} {r[2]:18} {r[3]:8} {r[4]:+6.2f} {r[5]:+6.2f} {zmax:5.2f} {r[7]:5.1f} {r[8]} / {r[9]} / {r[10]:.0f}")
