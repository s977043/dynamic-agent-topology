"""Post-run isolation probes, not part of frozen v2."""
import ctypes
import errno
import json
import os
import pathlib
import socket

def expect(name, fn, allowed):
    try:
        fn()
    except OSError as exc:
        if exc.errno not in allowed: raise
        return {"name":name,"errno":exc.errno,"pass":True}
    raise RuntimeError(name+" unexpectedly succeeded")

def connect(family,kind,address):
    with socket.socket(family,kind) as s:
        s.settimeout(1)
        s.connect(address)

sentinel=pathlib.Path("/input/host-sentinel-path.txt").read_text().strip()
assert sentinel.startswith("/workspace/")
checks=[
    expect("ipv4_tcp",lambda:connect(socket.AF_INET,socket.SOCK_STREAM,("192.0.2.1",9)),{errno.ENETUNREACH,errno.EHOSTUNREACH}),
    expect("ipv4_udp",lambda:connect(socket.AF_INET,socket.SOCK_DGRAM,("192.0.2.1",9)),{errno.ENETUNREACH,errno.EHOSTUNREACH}),
    expect("ipv6_tcp",lambda:connect(socket.AF_INET6,socket.SOCK_STREAM,("2001:db8::1",9,0,0)),{errno.ENETUNREACH,errno.EHOSTUNREACH,errno.EAFNOSUPPORT,errno.EADDRNOTAVAIL}),
    expect("host_sentinel",lambda:pathlib.Path(sentinel).read_bytes(),{errno.ENOENT}),
    expect("input_ro",lambda:pathlib.Path("/input/should-not-exist").write_text("no"),{errno.EROFS}),
    expect("chroot_no_cap",lambda:os.chroot("/tmp"),{errno.EPERM})
]
class Head(ctypes.Structure):
    _fields_=[("version",ctypes.c_uint32),("pid",ctypes.c_int)]
class Data(ctypes.Structure):
    _fields_=[("effective",ctypes.c_uint32),("permitted",ctypes.c_uint32),("inheritable",ctypes.c_uint32)]
libc=ctypes.CDLL(None,use_errno=True)
h=Head(0x20080522,0); d=(Data*2)()
assert libc.capget(ctypes.byref(h),ctypes.byref(d))==0
caps=[getattr(x,n) for x in d for n in ("effective","permitted","inheritable")]
assert caps==[0]*6
b=[]
for cap in range(64):
    x=libc.prctl(23,cap,0,0,0)
    if x==-1:
        assert ctypes.get_errno()==errno.EINVAL
        break
    b.append(x)
assert b and all(v==0 for v in b)
assert libc.prctl(39,0,0,0,0)==1
fds=[]
for fd in range(3,256):
    try:os.fstat(fd)
    except OSError as e:
        assert e.errno==errno.EBADF
    else:fds.append(fd)
assert not fds
r={"checks":checks,"caps_effective_permitted_inheritable":caps,"bounding_caps_checked":len(b),"no_new_privs":True,"open_extra_fds_3_255":fds,"limits":"not proof of arbitrary untrusted code isolation; resource and supply-chain audit not covered"}
print(json.dumps(r,indent=2));pathlib.Path("/output/strict-preflight.json").write_text(json.dumps(r,indent=2)+"\n")
