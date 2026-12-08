# Output Versioning System
### Version Up / Version Down for your render outputs, with a warning before you overwrite

[![Blender 5.0+](https://img.shields.io/badge/Blender-5.0%2B-E87D0D?logo=blender&logoColor=white)](https://www.blender.org/download/)
[![License: GPL-3.0](https://img.shields.io/badge/license-GPL--3.0-lightgrey)](LICENSE)

✅ **Version Down / Version Up** buttons for the **File Output node** (Node → Properties) and the **Output** path (Output Properties → Output);
<br>✅ A red **"This version already exists on disk"** warning, and the **latest version on disk**;
<br>✅ **Ctrl+click** to jump: Version Up → the next free version, Version Down → the latest version on disk;
<br>✅ **Several File Output nodes at once**, each one from its own version (one on v005, another on v010...);
<br>✅ File Output nodes whose version is already on disk turn **red** in the node editor (colour and on/off in the add-on preferences);
<br>✅ Free and open source, for personal **and commercial** work.

# 🔢 Version patterns
A version is a `v` (or `V`) followed by digits, not glued to a letter or digit before it:

| Path | Version |
|---|---|
| `shot_v003_`, `shot.v1.`, `v01_`, `shot-V12` | ✅ 3, 1, 1, 12 |
| `env2_comp`, `dev10` | ❌ not a version |

- **Padding is kept**: `v009 → v010`, `v1 → v2`, `v99 → v100`. Version Down stops at **v0**.
- **Folder + file name**: when the same number is in both (`renders/v003/shot_v003_`), both move together. With different numbers, only the last one is the version.
- **Path templates** (`{blend_name}`, `{scene_name}`, `{camera_name}`, `{node_name}`, `{resolution_x}`, `{fps:#.##}`...) are resolved before checking the disk.
- Tip: put a separator after the version (`shot_v003_`). Without one, Blender glues the frame number to it (`shot_v0030001.exr`); that still works for the usual 4-digit frames.

# 💾 "Already exists on disk"
Blender adds frame numbers, pass names and the extension to the path, so a version counts as **on disk** when its folder has a file whose name starts with the path's file name. Relative paths (`//`) need the .blend to be saved first.

# 🧩 Blender compatibility
Blender **5.0+** (the File Output node's Directory / File Name fields and path templates are from 5.0).

# 📜 License
[GPL-3.0-or-later](LICENSE) © 2026 Danilo de Lucio
