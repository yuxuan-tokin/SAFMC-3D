"""Adapt only the PC harness to variable yaw and height. Leave SLAM sources untouched."""
from pathlib import Path
import os, subprocess
src=Path(os.getenv("SAFMC_HOME",Path.home()/'SAFMC-core'))
pin=(Path(__file__).resolve().parent/'firmware-revision.txt').read_text().strip()
if subprocess.check_output(['git','-C',src,'rev-parse','HEAD'],text=True).strip()!=pin:
    raise SystemExit(f'Set SAFMC_HOME to the pinned firmware at {pin}')
lib=src/'components/nanoslam'
sim=Path(__file__).resolve().parent/'lightweight'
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
patch('void project(int k,', 'int project(int k,')
patch('int *ms, float samples[][6]', 'double pos[][5], int np, double att[][5], int na')
patch("""    for (int j=0;j<4;j++) {
        motion_push(&history.position,ms[j],samples[j]);
        motion_push(&history.attitude,ms[j],samples[j]+2);
    }""", """    for(int a=0;a<2;a++){
        double (*data)[5]=a?att:pos;
        for(int j=0;j<(a?na:np);j++){
            float v[4];
            for(int l=0;l<4;l++)v[l]=(float)data[j][l+1];
            motion_push(a?&history.attitude:&history.position,(uint32_t)data[j][0],v);
        }
    }""")
patch('assert(motion_lookup(&history,snapshot_us,&current));','''// Reference the last state available at snapshot time, as slam_bridge.c does.
    int ip=np-1,ia=na-1;
    while(ip>=0 && pos[ip][0]*1000>snapshot_us) --ip;
    while(ia>=0 && att[ia][0]*1000>snapshot_us) --ia;
    if(ip<0 || ia<0) return -1;
    current.x=pos[ip][1]; current.y=pos[ip][2];
    for(int l=0;l<4;l++) current.q[l]=att[ia][l+1];''')
patch('if (motion_lookup(&history,us,&measured))','if(us>snapshot_us || snapshot_us-us>100000 || !motion_lookup(&history,us,&measured)) return 0;')
patch('measured.x-current.x,measured.y-current.y);','''cosf(heading(current.q))*(measured.x-current.x)+sinf(heading(current.q))*(measured.y-current.y),
         -sinf(heading(current.q))*(measured.x-current.x)+cosf(heading(current.q))*(measured.y-current.y));
    return 1;''')
# Anchor translation and rotation must use the same map-to-odometry rotation.
patch('cosf(end[2]),s=sinf(end[2])','cosf(correction.yaw),s=sinf(correction.yaw)')
patch('int receive(', """static int peer_icp=1;
void enable_peer_icp(int enabled) { peer_icp=enabled; }
int receive(""")
# Store every delivered record for mapping before deciding whether to match.
patch('if (owner>self)', 'if (!peer_icp || owner>self)')
code += '\nvoid raw_origin(float *out){out[0]=origin.x;out[1]=origin.y;}\n'
Path('build').mkdir(exist_ok=True)
Path('build/host.c').write_text(code)
sources=[lib/x.strip() for x in (lib/'CMakeLists.txt').read_text().splitlines() if x.strip().endswith('.c')]
subprocess.run(['gcc','-shared','-fPIC','-O2','-I'+str(lib),'-I'+str(lib/'icp'),'-I'+str(lib/'ls-slam'),'-I'+str(src/'main'),'build/host.c',src/'main/motion_history.c',*sources,*(['-static','-lwinpthread'] if os.name=='nt' else []),'-lm','-o','build/host.dll'],check=True)
