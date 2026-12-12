> For current models, use [the 1.5.0 rebuild guide](REBUILD.md). The earlier generation commands below belong to previous versions.

# Authoring and tests

Blender 4.3+, Python/Pillow/NumPy and Node 24 author these assets. Run npm test for model, face-value, symmetry, registration and preservation checks. The subset of original model inputs required by tools/build_refinements.py is bundled under tools/baselines; tools/make_refinement_art.py regenerates its authored maps. Earlier builders author the original models; do not run them unscoped over retained designs when reproducing the refined collection.

All texture data is embedded in GLBs. Native physical materials use transparency/volume/IOR, clearcoat, iridescence, emission and sheen where relevant. Scoped conceptRevision material handling prevents a second tint from multiplying the new embedded colours while retaining legacy style behaviour. The module registers visuals and custom rune hulls, rather than generating roll results.

To inspect the actual upstream engine integration, supply the tagged Dice So Nice 6.4.6 module source and released bundled api.js to tests/offline-integration.mjs. The upstream repository is https://gitlab.com/riccisi/foundryvtt-dice-so-nice. tools/validate_glb.mjs accepts the Khronos gltf-validator module path. tools/verify_d20_replacements.mjs accepts upstream source, a comparison GLB, optional style key and output path.

## Added dice in 1.3.1

D2 and heads/tails models use the native D2 cylinder collider; authored +Z becomes Cannon −Y after Dice So Nice’s +90° X rotation, so +Z is result 2 (Heads) and −Z is result 1 (Tails). Coin results map 0→Tails and 1→Heads. Fate uses D6, with two + faces, two blank faces and two − faces. Runes of Opal retains its existing elongated D6 collider for Fate.

Rebuild additions with Blender 4.3+: `blender -b --factory-startup --python-exit-code 1 --python tools/make_auxiliary_glyphs.py`, then Python 3 with NumPy: `python tools/build_auxiliary.py`. The builder reads existing D6s without writing them, copies their materials and embedded artwork, and curves their decorations onto round coin panels. It adds lettering with the bundled serif font. `docs/auxiliary-models.json` records every result face and the input hash.
