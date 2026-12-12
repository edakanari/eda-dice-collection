"""Optional standard render denoising with Intel Open Image Denoise (CPU).
The render geometry, dimensions and labels are retained. No generative imagery.
"""
from pathlib import Path
import argparse,subprocess,tempfile,json
import numpy as np
from PIL import Image
p=argparse.ArgumentParser();p.add_argument('--oidn',required=True);p.add_argument('--directory',type=Path,default=Path(__file__).resolve().parents[1]/'previews/actual');p.add_argument('--pattern',default='*-set.png');args=p.parse_args()
root=Path(__file__).resolve().parents[1]
protected=json.loads((root/'docs/feywild-bloom-lock.json').read_text()).get('approved_render_hashes',{})
for source in sorted(args.directory.glob(args.pattern)):
 if source.resolve().is_relative_to(root) and source.resolve().relative_to(root).as_posix() in protected:continue
 with tempfile.TemporaryDirectory(prefix='dice-render-') as tmp:
  im=np.asarray(Image.open(source).convert('RGB'),dtype=np.float32)/255;h,w=im.shape[:2];a=Path(tmp)/'input.pfm';b=Path(tmp)/'output.pfm'
  with a.open('wb') as f:f.write(f'PF\n{w} {h}\n-1.0\n'.encode());np.flipud(im).astype('<f4').tofile(f)
  result=subprocess.run([args.oidn,'--device','cpu','--ldr',str(a),'--srgb','--quality','high','--threads','4','-o',str(b)],capture_output=True,text=True)
  if result.returncode:raise RuntimeError(result.stdout+result.stderr)
  with b.open('rb') as f:
   assert f.readline().strip()==b'PF';ww,hh=map(int,f.readline().split());scale=float(f.readline());out=np.fromfile(f,dtype='<f4' if scale<0 else '>f4').reshape(hh,ww,3)
  assert (ww,hh)==(w,h)
  target=source.with_suffix('.denoising.png')
  Image.fromarray(np.uint8(np.clip(np.flipud(out)*255+.5,0,255)),'RGB').save(target)
  target.replace(source)
 print('DENOISED',source.name,flush=True)
