#dev/creator=tubakhxn
import sys, json, math, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,ROOT); os.chdir(ROOT)
from simulation import Simulation
from robot_controller import RobotController
cfg=json.load(open(os.path.join(ROOT,'config','config.json')))
sim=Simulation(cfg,ROOT); rc=RobotController(cfg,sim)
dec=int(round(1/(cfg['sim']['control_hz']*sim.dt))); dt=dec*sim.dt
fails=0
def run(label,secs,cmd=(0,0,0),sit=None,jump=False,estop=None):
    if estop is not None: rc.set_estop(estop)
    if sit is not None: rc.set_sit(sit)
    rc.set_command(*cmd)
    if jump: rc.request_jump()
    p0=sim.pos(); y0=sim.yaw(); zmax=0
    for k in range(int(secs/sim.dt)):
        if k%dec==0: rc.update(dt)
        sim.step(); zmax=max(zmax,sim.data.qpos[2])
    p=sim.pos()-p0
    print(f"{label:24s} d=({p[0]:+.2f},{p[1]:+.2f}) dyaw={math.degrees(sim.yaw()-y0):+5.1f} z={sim.data.qpos[2]:.3f} zmax={zmax:.2f} tilt={sim.tilt_deg():4.1f} {rc.state} {rc.walk_dir}")
    return p, zmax
def check(name,cond):
    global fails; print('  ->',('PASS' if cond else 'FAIL'),name); fails+=(not cond)
run('stand',1.5)
p,_=run('forward (5 fingers)',4,(1,0,0));  check('forward is straight (|y| < 8% of x)', p[0]>1.0 and abs(p[1])<0.08*p[0])
run('fist stop',2)
p,_=run('backward (1 finger)',4,(-1,0,0)); check('backward is straight', p[0]<-1.0 and abs(p[1])<0.08*abs(p[0]))
run('stop',1.5)
run('sit (2 fingers)',3,sit=True);         check('sitting: low body, state SITTING', sim.data.qpos[2]<0.23 and rc.state=='SITTING' and sim.feet_in_contact()==4)
p,_=run('hold sit',2);                     check('sit holds position', abs(p[0])<0.02 and abs(p[1])<0.02)
run('forward from sit',3,(1,0,0),sit=False); check('stood up and walked', sim.data.qpos[2]>0.25 and rc.walk_dir=='FORWARD')
run('stop',1.5)
_,z=run('jump (3 fingers)',3.5,jump=True); check('jump clears 0.40 m and lands standing', z>0.40 and sim.tilt_deg()<5 and 0.25<sim.data.qpos[2]<0.29)
run('jump during cooldown',1,jump=True)
run('sit then jump request',3,sit=True); run('jump ignored while sitting',1,jump=True); check('no jump while sitting', rc.state in ('SITTING',))
run('stand up',2.5,sit=False)
run('e-stop',1.5,(1,0,0),estop=True)
run('release e-stop',1.5,(0,0,0),estop=False)
rc.reset(); sim.reset(); print('reset ok z=',round(sim.data.qpos[2],3))
print('FAILS:',fails); sys.exit(1 if fails else 0)
