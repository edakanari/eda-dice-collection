# Validation for 1.5.0

All 565 automated checks passed for **41 sets and 410 models**. The [full source archive](https://github.com/edakanari/eda-dice-collection/releases/download/v1.5.0/eda-dice-collection-source-v1.5.0.zip) contains the scripts and detailed reports.

| Check | Result |
|---|---|
| Release models | All 410 model files match the release lock. Compared with 1.4.0, 230 models changed and 180 are byte-for-byte identical. |
| glTF files | The Khronos validator reported zero errors and zero warnings across all 410 GLBs. |
| Presets | All 41 styles register all ten die types. Their face values and physics shapes match 1.4.0. |
| Materials | Each D2, heads/tails coin and Fate die uses its own style’s D6 materials and embedded artwork. |
| Dice So Nice! | The offline 6.4.6 test loaded all 410 models and exercised the material and shader callbacks. |
| Results | The 6.4.6 result reader matched all 410 D2, coin and Fate face orientations using the collider normals and result mappings. |
| Cheeky D20s | Both D20s passed all 20 orientation checks. Their two phrases sit on opposite faces 20 and 1, without a background panel. The other number geometry is unchanged. |

## What to check in play

The integration test uses stand-ins for the Foundry environment and hooks. It does not cover a live Foundry or Forge session, GPU shader compilation, multiplayer synchronisation or dynamic throws. The previews use Blender Cycles. Glass, foil, metallic ink and glow can look different with your table lighting.

The [installation guide](../INSTALLATION.md) includes sample rolls for checking the collection in your world.
