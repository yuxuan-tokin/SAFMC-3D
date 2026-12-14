import gzip,json,sys
from pathlib import Path
import xml.etree.ElementTree as E
base=Path(sys.argv[1])
arena=json.loads(gzip.decompress(Path('data/'+sys.argv[2]+'.gz').read_bytes()))
tree=E.parse(base/'Tools/simulation/gz/worlds/default.sdf')
world=tree.find('world')
# Give the virtual IMUs and MAVLink streams CPU headroom on a laptop.
world.find('physics/real_time_factor').text='0.35'
world.find('physics/real_time_update_rate').text='87.5'
for plugin in world.findall('plugin'):
    if plugin.get('name').split('::')[-1] in ('NavSat','Sensors'):
        world.remove(plugin)
def solid(i,x,y,z,shape):
    world.append(E.fromstring(f"""<model name="arena_{i}"><static>true</static>
    <pose>{x} {y} {z} 0 0 0</pose><link name="body">
    <collision name="solid"><geometry>{shape}</geometry></collision>
    <visual name="visible"><geometry>{shape}</geometry></visual>
    </link></model>"""))
for i,(n,N,e,F,h) in enumerate(arena['walls']):
    solid(i,(e+F)/2,(n+N)/2,h/2,f'<box><size>{F-e} {N-n} {h}</size></box>')
for i,(n,e) in enumerate(arena['pillars']):
    for r,h in [(.15,2),(.25,.15)]:
        solid(f'p{i}_{h}',e,n,h/2,f'<cylinder><radius>{r}</radius><length>{h}</length></cylinder>')
tree.write('build/arena.sdf')
