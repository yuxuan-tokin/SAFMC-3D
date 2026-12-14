# Run in the WSL simulation environment after building the host library.
from replay import load_libs, np, window

lib=load_libs(1)[0]
assert lib.initialize(0)==1436
x=np.array([[950,1,0,0,0],[1050,1.1,0,0,0]],float)
a=np.array([[950,1,0,0,0],[1050,1,0,0,0]],float)
d=np.full(64,1000,np.int16)
v=np.full(64,5,np.uint8)
def project(us):
    return lib.project(0,0,0,us,1000000,d.ctypes.data,v.ctypes.data,x.ctypes.data,len(x),a.ctypes.data,len(a))

assert project(980000)==1
assert project(880000)==0
assert project(1000001)==0
assert project(949000)==0
x[1,0]=1060
assert project(980000)==1
x[1,0]=1061
assert project(980000)==0
assert len(window(x,1000000))==1
x[1,0]=1050
a[1,0]=1061
assert project(980000)==0
print('Capture interpolation, age, bracketing and gap tests passed')
