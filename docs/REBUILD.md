# Rebuilding the organic pass

The corresponding source ZIP includes the ready models, authoring code, model inputs, fonts and licences. Install Python 3 with NumPy/Pillow and Blender 4.3 or later. Use the project root as the working directory.

```sh
python3 -m pip install numpy pillow
blender -b -P tools/make_auxiliary_glyphs.py
python3 tools/build_organic.py
python3 tools/refine_playability.py
python3 tools/finalize_organic.py
npm test
```

`build_organic.py --styles key,key` can regenerate selected styles. The generators read the immutable bundled v1.3.0 installer, retaining ordinary face numbering and colliders. `finalize_organic.py` adds portable tangent frames, refreshes all 123 matching auxiliary dice, reapplies openwork contrast and verifies the native model preservation contract.

The 13 preserved original styles and Feywild Bloom’s lock are deliberate. Changing one requires updating its approved baseline intentionally. The older generators are retained as source history; running them over the whole collection would overwrite later approved refinements.

Actual-model rendering:

```sh
blender -b -t 6 -P tools/render_models.py -- --styles key --samples 24 --size 1200
blender -b -t 6 -P tools/render_models.py -- --full-set --samples 16 --size 1600
python3 tools/make_collection_review.py
python3 tools/package.py
```

The previews show exported geometry through Blender Cycles. Optical differences between Cycles and Dice So Nice remain possible. Full runtime integration requires the separately obtained tagged Dice So Nice 6.4.6 source and release API; GLB validation requires the Khronos glTF validator. These dependencies are not bundled into the Foundry runtime package.
