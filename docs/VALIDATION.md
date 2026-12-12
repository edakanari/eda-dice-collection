# Validation

Version 1.4.0 includes 41 styles, ten types per style and 410 GLBs.

564 automated checks pass. All models pass Khronos validation with zero errors and warnings. The actual Dice So Nice 6.4.6 loader and released public API load all 410 models and run their material and shader callbacks. The Foundry shell and hook bus are stubbed; these checks do not run a live Foundry/Forge scene, GPU shader compilation, multiplayer or dynamic physical throws.

The native worker’s result reader checks all 410 added face orientations, using cannon-es collider normals and Dice So Nice’s Coin/Fate mappings. The crystal Fate die retains the elongated rune D6 collider. Both cheeky D20s pass actual 20/1 face-plane checks, opposite-normal checks and all 20 result-reader orientations. Their ordinary numbering and statements stay on their original faces.

The full appearance review revises 196 original models across 28 styles. The other 91 models and their catalogue appearance dictionaries remain byte-for-byte identical to the public v1.3.0 installer. Feywild Bloom also preserves its three locked preview images. Every added D2, coin and Fate model copies the exact current D6 material table and embedded artwork for its own style.

New checks cover contained three-dimensional inclusions, bounded draw calls, openwork cap/back contrast, separate lava and crust geometry, coin-plane glitter motion and preservation of authored optical settings. Detailed reports and original model hashes are included in the corresponding source archive.
