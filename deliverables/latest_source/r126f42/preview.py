from pathlib import Path
import numpy as np,cv2
out=Path('deliverables/VisualAcceptance/NUKE_F41')
out.mkdir(exist_ok=True)
views=[]
for frame in (60,156,288):
 # Unmodified input voxels dumped by the VDB reader, before any grading.
 a=np.fromfile(Path("../DeepSeek's Workspace/wt_nuke/E1aWork")/f'{frame}_0.raw','<f4').reshape(224,128,128,4)[::-1]
 trans=np.ones((224,128,1))
 c=np.zeros((224,128,3))
 for z in range(128):
  t=np.exp(-a[:,z,:,3:]*1062.5*.0001)
  c+=trans*(1-t)*a[:,z,:,:3]
  trans*=t
 c+=trans*np.linspace([.085,.16,.32],[.72,.46,.28],224)[:,None]
 c=cv2.resize(c,(490,499),interpolation=cv2.INTER_CUBIC).clip(0)
 im=np.uint8(255*(c/(1+c))**.455)[:,:,::-1].copy()
 cv2.putText(im,f'E1   /   {frame/24:g} s',(16,32),0,.7,(255,255,255),1,16)
 views.append(im)
cv2.imwrite(str(out/'E1-volume.png'),np.hstack(views))
