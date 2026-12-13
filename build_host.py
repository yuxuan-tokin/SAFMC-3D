"""Adapt only the PC harness to variable yaw and height. Leave SLAM sources untouched."""
from pathlib import Path
import os, subprocess
src=Path(os.getenv("SAFMC_HOME",Path.home()/'SAFMC-core'))
lib=src/'components/nanoslam'
sim=src/'experiments/swarm'
code=(sim/'host.c').read_text()
def patch(old,new):
    global code
    assert old in code,old
    code=code.replace(old,new)
patch('o.z-=1;',"""o.z-=state[4];
    double cy=cos(state[5]),sy=sin(state[5]),dx=o.x-state[0],dy=o.y-state[1];
    o.x=state[0]+cy*dx-sy*dy;
    o.y=state[1]+sy*dx+cy*dy;""")
patch('double t=range(o,v', 'v=(vec){cy*v.x-sy*v.y,sy*v.x+cy*v.y,v.z}; double t=range(o,v')
patch('void project(','''static float heading(float *q) {
    return atan2f(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]*q[2]+q[3]*q[3]));
}
void project(''')
patch('frame->dx=current.x-origin.x;\n    frame->dy=current.y-origin.y;', '''float a=heading(origin.q),dx=current.x-origin.x,dy=current.y-origin.y;
    frame->dx=cosf(a)*dx+sinf(a)*dy;
    frame->dy=cosf(a)*dy-sinf(a)*dx;
    frame->dyaw=heading(current.q)-a;''')
patch('measured.q,0,','measured.q,heading(current.q),')
patch('origin.x,origin.y,0','origin.x,origin.y,heading(origin.q)')
patch('correction.yaw};','correction.yaw+raw.yaw};')
patch('correction.yaw=end[2];','correction.yaw=end[2]-heading(origin.q);')
Path('build').mkdir(exist_ok=True)
Path('build/host.c').write_text(code)
sources=[lib/x.strip() for x in (lib/'CMakeLists.txt').read_text().splitlines() if x.strip().endswith('.c')]
subprocess.run(['gcc','-shared','-fPIC','-O2','-I'+str(lib),'-I'+str(lib/'icp'),'-I'+str(lib/'ls-slam'),'-I'+str(src/'main'),'build/host.c',src/'main/motion_history.c',*sources,'-lm','-o','build/host.dll'],check=True)
