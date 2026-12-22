#dev/creator=tubakhxn
import sys, os, json, math
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,ROOT); os.chdir(ROOT)
from simulation import Simulation
from robot_controller import RobotController
cfg=json.load(open('config/config.json'))
sim=Simulation(cfg,ROOT); rc=RobotController(cfg,sim)
dec=int(round(1/(cfg['sim']['control_hz']*sim.dt))); dt=dec*sim.dt
def adv(secs,log=None):
    for k in range(int(secs/sim.dt)):
        if k%dec==0: rc.update(dt)
        sim.step()
        if log is not None and k%int(0.05/sim.dt)==0: log.append((rc.state, sim.data.qpos[2], math.degrees(sim.attitude()[1]), math.degrees(sim.attitude()[0]), sim.feet_in_contact()))
adv(1.5)
x0=sim.data.qpos[0]; rc.request_jump(); log=[]; adv(3.5,log)
zmax=max(l[1] for l in log); pmax=max(abs(l[2]) for l in log); rmax=max(abs(l[3]) for l in log)
air=any(l[4]==0 for l in log); drift=abs(sim.data.qpos[0]-x0)
print(f"peak z {zmax:.2f} m | max pitch {pmax:.1f} deg | max roll {rmax:.1f} deg | airborne {air} | drift {drift:.2f} m | final z {sim.data.qpos[2]:.3f} tilt {sim.tilt_deg():.1f}")
ok = zmax>0.40 and pmax<12 and rmax<15 and air and drift<0.25 and sim.tilt_deg()<5 and sim.feet_in_contact()==4 and 0.25<sim.data.qpos[2]<0.29
print('JUMP TEST', 'PASS' if ok else 'FAIL'); sys.exit(0 if ok else 1)
