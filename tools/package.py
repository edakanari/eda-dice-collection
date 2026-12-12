"""Build and verify the Foundry installer and corresponding source for this release."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED
import json,hashlib,shutil
from verify_lock import verify
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'dist'
OUT.mkdir(exist_ok=True)
version=json.loads((ROOT/'module.json').read_text())['version']
verify()
installer=OUT/f'eda-dice-collection-v{version}.zip'
source=OUT/f'eda-dice-collection-source-v{version}.zip'
gallery=f'eda-dice-review-v{version}.html'
files=['module.json','README.md','INSTALLATION.md','CHANGELOG.md','LICENSE.md','THIRD_PARTY_NOTICES.md','STYLE-GUIDE.md','collection-preview.png','auxiliary-preview.jpg','docs/STYLE-GUIDE.md','docs/VALIDATION.md','docs/APPEARANCE.md','docs/appearance-review.json']
files.extend(f.relative_to(ROOT).as_posix() for folder in ['models','scripts','textures'] for f in sorted((ROOT/folder).rglob('*')) if f.is_file())
def write(z,p,name):
    z.write(p,name,compress_type=ZIP_STORED if p.suffix in ('.zip','.jpg','.png','.webp') else ZIP_DEFLATED,compresslevel=6)
with ZipFile(installer,'w') as z:
    for f in files:write(z,ROOT/f,f)
with ZipFile(installer) as z:
    verify(z)
    if z.read('module.json')!=(ROOT/'module.json').read_bytes():raise ValueError('Manifest mismatch')
with ZipFile(source,'w') as z:
    for f in sorted(ROOT.rglob('*')):
        p=f.relative_to(ROOT)
        if not f.is_file() or any(i in {'.git','dist','__pycache__','node_modules','.venv'} for i in p.parts):continue
        if p.parts[0]=='build' and p.as_posix()!='build/auxiliary/glyphs.json':continue
        write(z,f,'eda-dice-collection/'+p.as_posix())
release=[installer,source]
for n in ['module.json','auxiliary-preview.jpg','collection-preview.jpg',gallery]:
    shutil.copyfile(ROOT/n,OUT/n)
    release.append(OUT/n)
def checksum(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
(OUT/'SHA256SUMS.txt').write_text(''.join(f'{checksum(p)}  {p.name}\n' for p in release))
print('Installer, source, manifest, artwork and checksums ready.')
