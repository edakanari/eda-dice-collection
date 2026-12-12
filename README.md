# Eda’s Dice Collection

41 custom seven-die sets for **Foundry VTT 14** and **Dice So Nice! 6.4.5/6.4.6**.

![Eda’s Dice Collection](collection-preview.png)

## Install

1. In Foundry Setup, open **Add-on Modules → Install Module**.
2. Paste this into **Manifest URL** and select **Install**:

   ```text
   https://github.com/edakanari/eda-dice-collection/releases/latest/download/module.json
   ```

3. In your world, enable **Dice So Nice!** and **Eda’s Dice Collection**, then reload.
4. Open **3D Dice Settings → Appearance → Dice Presets (Faces)** and choose an **Eda — …** style.

On The Forge, install through its module installer using the same manifest URL, or import the release install ZIP. Download the versioned **eda-dice-collection-v1.3.0.zip** asset for manual installation. The automatic GitHub source archives are not install packages.

## Collection

Every style includes D4, D6, D8, D10, D12, D20 and D100: **287 models**. Styles include rose-gold dragon scales, galaxies, woodland resin, rainbow opalite, openwork metal, clockwork, runic crystal, porcelain, stone, wood, miniature gardens and arcane finishes. See [the numbered style guide](STYLE-GUIDE.md).

The two cheeky D20s put FUCK YOU on the real 20 face and FUCK ME on the opposite real 1 face. Other results keep the normal face mapping. The module adds appearance and custom rune colliders; Foundry and Dice So Nice determine roll results.

## Version 1.3.0

23 styles have concept-directed refinements; 18 retained styles are unchanged. Original review numbers remain stable and retired slots 19/20 are omitted. Feywild Bloom remains extra set 43. Existing retained preset IDs and module ID `eda-dragon-scale-dice` stay stable.

**405 automated checks pass. All 287 GLBs validate with zero errors/warnings and load through the checked Dice So Nice engine classes.** The geometry-based 20/1 placement check passes all 20 orientations for both cheeky D20s. A live Foundry/Forge multiplayer world and dynamic physical throws have not been tested. Optical sparkle, glass depth and glow vary with renderer, lighting and angle.

## Source and licence

The **eda-dice-collection-source-v1.3.0.zip** release asset contains corresponding source, Blender generators, fonts/licences, authored maps, model inputs, tests and the local interactive viewer. To use the viewer, extract the source, run `python3 -m http.server 8000` from its folder, and open `http://localhost:8000/previews/`.

Source is **AGPL-3.0-or-later**; see [LICENSE.md](LICENSE.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Concept reference sheets and private review documents are not part of the published package.
