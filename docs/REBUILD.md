# Rebuild the 1.5.0 models

Start with the [full 1.5.0 source archive](https://github.com/edakanari/eda-dice-collection/releases/download/v1.5.0/eda-dice-collection-source-v1.5.0.zip). Extract it into a fresh directory and run the commands from the folder containing `module.json`. The build overwrites model files for the 23 revised sets, so keep your own edits in a separate copy.

The release uses Python 3.12, Node.js 24 and npm. Install the Python dependencies in a virtual environment.

```sh
python3 -m pip install numpy==2.3.5 Pillow==13.0.0 scipy==1.17.0
```

## Reproduce and verify

Run these commands on Linux to build the same models and check their hashes.

```sh
OPENBLAS_NUM_THREADS=1 python3 tools/fit_concepts.py
python3 tools/check_study.py
python3 tools/verify_lock.py
node --test tests/*.test.mjs
npm run package
```

The source archive includes the 1.4.0 input at `tools/baselines/appearance-inputs-v1.4.0.zip`, the earlier volcanic model inputs in `tools/baselines/organic-inputs-v1.3.0.zip`, and the auxiliary letter shapes at `build/auxiliary/glyphs.json`. The bundled Three.js files support the offline tests. The installer and source archives go into `dist/`.

- `fit_concepts.py` builds the seven standard dice for each revised set, then derives its D2, coin and Fate die from the D6 materials. It leaves the other 18 sets intact.
- `check_study.py` compares the model files against 1.4.0, checks the set selection and face metadata, and writes `docs/appearance-review.json`.
- `verify_lock.py` checks model hashes against the approved 1.5.0 release. A deliberate model edit will produce a mismatch.

For a smaller rebuild, use `python3 tools/fit_concepts.py --styles cotton,obsidian`. Add `--d20-only` to build only the D20s. The older model generators remain available for earlier versions. Running those over the current models can overwrite 1.5.0 changes.

## Developer checks

The additional integration checks use separate Dice So Nice! 6.4.6 source and release files. The validator requires the Khronos glTF Validator package. See [validation](VALIDATION.md) for coverage and limitations.
