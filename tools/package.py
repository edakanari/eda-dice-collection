"""Package public runtime and corresponding source; no network required."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'dist';OUT.mkdir(exist_ok=True);version=json.loads((ROOT/'module.json').read_text())['version']
files=['module.json','README.md','INSTALLATION.md','CHANGELOG.md','LICENSE.md','THIRD_PARTY_NOTICES.md','STYLE-GUIDE.md','collection-preview.png','auxiliary-preview.jpg','docs/STYLE-GUIDE.md','docs/VALIDATION.md','docs/ORGANIC-REVIEW.md']
files += [str(f.relative_to(ROOT)) for folder in ['models','scripts','textures'] for f in sorted((ROOT/folder).rglob('*')) if f.is_file()]
with ZipFile(OUT/f'eda-dice-collection-v{version}.zip','w',ZIP_DEFLATED,compresslevel=9) as z:
 for name in files:z.write(ROOT/name,name)
source=[f for f in sorted(ROOT.rglob('*')) if f.is_file() and not any(x in {'.git','dist','build','__pycache__','node_modules'} for x in f.relative_to(ROOT).parts)]
with ZipFile(OUT/f'eda-dice-collection-source-v{version}.zip','w',ZIP_DEFLATED,compresslevel=9) as z:
 for f in source:z.write(f,'eda-dice-collection/'+str(f.relative_to(ROOT)))
(OUT/'module.json').write_bytes((ROOT/'module.json').read_bytes())
shutil.copyfile(ROOT/'auxiliary-preview.jpg',OUT/'auxiliary-preview.jpg')
shutil.copyfile(ROOT/'collection-preview.jpg',OUT/'collection-preview.jpg')
review=ROOT/f'eda-dice-review-v{version}.html';shutil.copyfile(review,OUT/review.name)
release=[OUT/f'eda-dice-collection-v{version}.zip',OUT/f'eda-dice-collection-source-v{version}.zip',OUT/'module.json',OUT/'auxiliary-preview.jpg',OUT/'collection-preview.jpg',OUT/review.name]
(OUT/'SHA256SUMS.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in release))
print('Install ZIP, corresponding source, manifest and checksums created.')
