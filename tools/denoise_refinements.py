"""Denoise completed current renders once, never touch preserved previews."""
from pathlib import Path
import json,hashlib,subprocess,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'previews/actual';OIDN=Path(sys.argv[1])
rows=json.loads((ROOT/'docs/eda-decisions-v1.3.0.json').read_text())['styles'];count=0
for row in rows:
 if row['action']!='refine':continue
 for suffix in ['-d20','-set']+(['-d20-face1'] if row['key']=='midnight-cheeky' else []):
  base=row['key']+suffix;record=OUT/(base+'.json')
  if not record.exists():continue
  info=json.loads(record.read_text())
  if info.get('denoising') or info.get('version')!='1.3.0':continue
  assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in info['source_hashes'].items()),base
  subprocess.run([sys.executable,str(ROOT/'tools/denoise_previews.py'),'--oidn',str(OIDN),'--pattern',base+'.png'],check=True)
  info['denoising']='Intel Open Image Denoise 2.5.1, CPU LDR, high quality';record.write_text(json.dumps(info,indent=2)+'\n');count+=1
print('Current render previews denoised:',count,flush=True)
