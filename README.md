# Eda’s Dice Collection

41 custom ten-die sets for **Foundry VTT 14** and **Dice So Nice! 6.4.5/6.4.6**.

![Eda’s Dice Collection](collection-preview.png)

## Install

1. In Foundry Setup, open **Add-on Modules → Install Module**.
2. Paste this into **Manifest URL** and select **Install**:

   ```text
   https://github.com/edakanari/eda-dice-collection/releases/latest/download/module.json
   ```

3. In your world, enable **Dice So Nice!** and **Eda’s Dice Collection**, then reload.
4. Open **3D Dice Settings → Appearance → Dice Presets (Faces)** and choose an **Eda — …** style.

On The Forge, install through its module installer using the same manifest URL, or import the release install ZIP. Download the versioned **eda-dice-collection-v1.4.0.zip** asset for manual installation. The automatic GitHub source archives are not install packages.

## Collection

Every style includes **D2, heads/tails coin, D4, D6, Fate (+ / blank / −), D8, D10, D12, D20 and D100: 410 models**. Styles include rose-gold dragon scales, galaxies, woodland resin, rainbow opalite, openwork metal, clockwork, runic crystal, porcelain, stone, wood, miniature gardens and arcane finishes. See [the numbered style guide](STYLE-GUIDE.md).

The two cheeky D20s put FUCK YOU on the real 20 face and FUCK ME on the opposite real 1 face. Other results keep the normal face mapping. The module adds appearance and custom rune colliders; Foundry and Dice So Nice determine roll results.

## Version 1.4.0

Every style now includes a matching D2, heads/tails coin and Fate die: **41 styles, ten dice each, 410 models**.

The appearance review refines 28 styles with billowing resin pigment, folded reflective foil, curved petals, miniature gardens, continuous mineral grain and other physical details. Openwork dice retain their font with contrasting ivory caps and dark letter edges. Molten Obsidian has rough raised crust over irregular glowing fissures.

The other 13 styles retain all 91 original models exactly. Feywild Bloom remains extra 43, with its approved original models and lettering intact. Original concept numbers remain stable; retired slots 19/20 remain omitted. Preset IDs and module ID `eda-dragon-scale-dice` stay stable.

[Read the complete 41-style review](docs/ORGANIC-REVIEW.md) · [Preview the added dice](auxiliary-preview.jpg) · [Download the visual review](https://github.com/edakanari/eda-dice-collection/releases/download/v1.4.0/eda-dice-review-v1.4.0.html)

**564 automated checks pass. All 410 GLBs validate with zero errors/warnings.** All 410 added face orientations match the actual upstream result reader. Both cheeky D20s pass all 20 orientation checks, with the actual 1 and 20 opposite each other. The models load through the released Dice So Nice 6.4.6 loader and material callbacks.

Actual-model previews use Blender Cycles. A live Foundry/Forge scene, GPU shader compilation, multiplayer and dynamic physical throws have not been tested. Reflective foil, iridescence, glass and glow vary with the live renderer, lighting and angle.

## Source and licence

The **eda-dice-collection-source-v1.4.0.zip** release asset contains corresponding source, Blender generators, fonts/licences, authored maps, model inputs, tests and the local interactive viewer. To use the viewer, extract the source, run `python3 -m http.server 8000` from its folder, and open `http://localhost:8000/previews/`.

Source is **AGPL-3.0-or-later**; see [LICENSE.md](LICENSE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Concept reference sheets and private review documents are not part of the published package.
