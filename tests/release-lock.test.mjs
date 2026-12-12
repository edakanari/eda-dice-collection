import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createHash} from 'node:crypto';
import {COLLECTION,DIE_TYPES,modelPath} from '../scripts/register.js';
const root = new URL('../', import.meta.url);
test('the 41 approved sets match every checksum in the v1.5.0 lock', () => {
  const data = fs.readFileSync(new URL('docs/appearance-review.json', root));
  const sha = s => createHash('sha256').update(s).digest('hex');
  assert.equal(sha(data), 'fd6c3954955ea57e1c8a5e21ae0fbdc133d343a00cc8cb16724a1a7b6e4d4e41');
  const {models} = JSON.parse(data);
  const paths = COLLECTION.flatMap(set => DIE_TYPES.map(type => modelPath(set,type)));
  assert.deepEqual(paths.sort(),Object.keys(models).sort());
  for (const file of paths) {
    assert.equal(sha(fs.readFileSync(new URL(file,root))),models[file].after,file);
  }
});
