"""Verify the approved v1.5.0 dice in a source directory or install archive."""
from pathlib import Path
import hashlib, json, sys, zipfile
ROOT = Path(__file__).resolve().parents[1]
APPROVED = 'fd6c3954955ea57e1c8a5e21ae0fbdc133d343a00cc8cb16724a1a7b6e4d4e41'
def digest(b):
    return hashlib.sha256(b).hexdigest()
def verify(archive=None):
    data = (ROOT/'docs/appearance-review.json').read_bytes()
    if digest(data) != APPROVED:
        raise ValueError('The approved v1.5.0 model inventory changed.')
    files = json.loads(data)['models']
    if len(files)!=410 or len({v['number'] for v in files.values()})!=41:
        raise ValueError('Expected ten dice in each of 41 sets.')
    if archive is None:
        names = [p.relative_to(ROOT).as_posix() for p in (ROOT/'models').rglob('*.glb')]
        read = lambda f: (ROOT/f).read_bytes()
    else:
        names = [n for n in archive.namelist() if n.endswith('.glb')]
        read = archive.read
    if sorted(names)!=sorted(files):
        raise ValueError('Unexpected, missing or duplicate model path.')
    for name, row in files.items():
        if digest(read(name))!=row['after']:
            raise ValueError('Model differs from the approved render input '+name)
    print('All 410 models match the locked v1.5.0 inventory.')
if __name__=='__main__':
    if len(sys.argv)==2:
        with zipfile.ZipFile(sys.argv[1]) as bundle: verify(bundle)
    else: verify()
