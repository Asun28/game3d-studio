import hashlib, json, pathlib, zipfile, sys, time
import numpy as np
from gnm.shape import gnm_numpy
root=pathlib.Path(sys.argv[1])
expected={'head':'89bfb586614cf9baf7afbbe552877d6e96ea9d1877117fb8d01ebca0b0a2fc44','body':'262c7a3ff1a3b28926b3b251324a58c465eace7a8d1950c9da28f41db3556353'}
for name,digest in expected.items():
 p=root/f'gnm_{name}.npz'
 assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==digest
 with zipfile.ZipFile(p) as z:
  infos=z.infolist(); assert len(infos)<100 and sum(i.file_size for i in infos)<500_000_000
  assert all(not i.filename.startswith('/') and '..' not in pathlib.PurePosixPath(i.filename).parts and i.filename.endswith('.npy') for i in infos)
 with np.load(p,allow_pickle=False) as z:
  for key in z.files:
   x=z[key]; assert not x.dtype.hasobject
 t=time.monotonic(); m=gnm_numpy.GNM.from_custom_file(str(p))
 ident=np.zeros(m.identity_dim,np.float32); exp=np.zeros(m.expression_dim,np.float32); rot=np.zeros((m.num_joints,3),np.float32); trans=np.zeros(3,np.float32)
 base=m(ident,exp,rot,trans)
 assert base.shape==(m.num_vertices,3) and np.isfinite(base).all()
 assert np.array_equal(base,m(ident,exp,rot,trans))
 f=np.asarray(m.triangles); assert f.ndim==2 and f.shape[1]==3 and f.min()>=0 and f.max()<len(base)
 ident[0]=.5; shaped=m(ident,exp,rot,trans); assert np.isfinite(shaped).all() and np.max(np.abs(shaped-base))>1e-6
 ident[0]=0; exp[0]=.4; expressive=m(ident,exp,rot,trans); assert np.isfinite(expressive).all() and np.max(np.abs(expressive-base))>1e-6
 exp[0]=0; rot[1,0]=.10; posed=m(ident,exp,rot,trans); assert np.isfinite(posed).all() and np.max(np.abs(posed-base))>1e-6
 rot[1,0]=0; trans[:]=[.10,-.02,.03]; translated=m(ident,exp,rot,trans); assert np.allclose(translated-base,trans,atol=2e-5)
 print(json.dumps({'model':name,'vertices':int(m.num_vertices),'triangles':len(f),'joints':int(m.num_joints),'identity_delta_max':float(np.max(np.abs(shaped-base))),'expression_delta_max':float(np.max(np.abs(expressive-base))),'pose_delta_max':float(np.max(np.abs(posed-base))),'duration_s':round(time.monotonic()-t,2),'checks':'hash,nonpickle,finite,index,determinism,identity,expression,pose,translation'}),flush=True)
 del m
