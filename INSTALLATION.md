# Install Eda’s Dice Collection 1.5.0

Use **Foundry VTT 14** with **Dice So Nice!** version 6.4.5 or later. The release checks use Dice So Nice! 6.4.6.

## Update an existing installation

In **Foundry Setup → Add-on Modules**, select **Check Updates**, install the update and reload your world. Version 1.5.0 keeps the module ID and all 41 active preset IDs. If you still have a preset from retired slots 19 or 20, choose another style.

## Install from the manifest

1. Open **Foundry Setup → Add-on Modules → Install Module**.
2. Paste this address into **Manifest URL** and select **Install**.

   ```text
   https://github.com/edakanari/eda-dice-collection/releases/latest/download/module.json
   ```

3. Enable **Dice So Nice!** and **Eda’s Dice Collection** in your world and reload.
4. In **3D Dice Settings → Appearance → Dice Presets (Faces)**, select an **Eda —** preset. Save the settings and roll a die.

## Manual installation and The Forge

Download [eda-dice-collection-v1.5.0.zip](https://github.com/edakanari/eda-dice-collection/releases/download/v1.5.0/eda-dice-collection-v1.5.0.zip). For a local install, extract it into the Foundry user data folder so that the manifest sits at `Data/modules/eda-dragon-scale-dice/module.json`. Check for an extra nested folder if Foundry cannot see the module.

On The Forge, use the manifest above in the module installer or import the same install ZIP. The separate source archive is for development.

## Check your table

Try these chat commands one at a time.

```text
/r 1d2 + 1d4 + 1d6 + 1d8 + 1d10 + 1d12 + 1d20 + 1d100
/r 1dc
/r 4df
```

Compare the face values with the individual dice in chat. Runes of Opal has an elongated, top-reading D4. When a preset offers **High-contrast numbers**, try that setting if the numbers are hard to read against your table.

If the presets are missing, check that both modules are active, reload the world and reopen the dice settings. For a persistent issue, [report the set, die type, Foundry version and Dice So Nice! version](https://github.com/edakanari/eda-dice-collection/issues).
