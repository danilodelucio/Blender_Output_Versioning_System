# Output Versioning System
### Version Up / Version Down for your renders, and a warning before you overwrite one

[![Blender 5.0+](https://img.shields.io/badge/Blender-5.0%2B-E87D0D?logo=blender&logoColor=white)](https://www.blender.org/download/)
[![Release](https://img.shields.io/github/v/release/danilodelucio/Blender_Output_Versioning_System?label=release&color=blue)](https://github.com/danilodelucio/Blender_Output_Versioning_System/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/danilodelucio/Blender_Output_Versioning_System/total?color=brightgreen)](https://github.com/danilodelucio/Blender_Output_Versioning_System/releases)
[![File Output | Output](https://img.shields.io/badge/File%20Output%20%7C%20Output-supported-5A5A5A)](#-where-to-find-it)
[![License: GPL-3.0](https://img.shields.io/github/license/danilodelucio/Blender_Output_Versioning_System?color=lightgrey&v=1)](LICENSE)
[![Stars](https://img.shields.io/github/stars/danilodelucio/Blender_Output_Versioning_System?color=yellow)](https://github.com/danilodelucio/Blender_Output_Versioning_System/stargazers)

<img width="100%" alt="OVS - Cover v2" src="https://github.com/user-attachments/assets/a6aea2eb-51d7-4509-a7d6-7e8fc0c7d3a8" />

<img width="100%" alt="how-it-works" src="https://github.com/user-attachments/assets/db617bc0-c187-4ce5-b317-b89282778209" />


<img width="100%" alt="node-colors" src="https://github.com/user-attachments/assets/e0e36a68-4709-4dd0-82d8-0545ddab046d" />

<br>✅ **Version Up / Version Down** buttons for the **File Output node** and the **Output** path;
<br>✅ The **current version** next to the **latest version on disk**, and a red **"This version already exists on disk"** warning;
<br>✅ **Ctrl+click** to jump: to the next free version, or to the latest one on disk;
<br>✅ **Several File Output nodes at once**, each one from its own version (one on v005, another on v010...);
<br>✅ File Output nodes turn **red** when their version is already on disk and **green** when it's free;
<br>✅ **Open in File Explorer**: the output folder in one click (or its nearest existing parent, if the version's folder isn't there yet);
<br>✅ **Render Image / Render Animation** buttons right where you version;
<br>✅ **No background polling**, and you choose how (or whether) the disk is checked;
<br>✅ Free and open source, for personal **and commercial** work.

# 📍 Where to find it

<img width="100%" alt="compositor-vs-output" src="https://github.com/user-attachments/assets/2e88a488-a422-4585-8887-bf4f06e05da8" />

- **File Output node:** select it and open _Node → Properties_ in the Compositor's sidebar (**N**). The panel is at the end, after the node's own settings.
- **Output path:** _Output Properties → Output_, at the end of the panel.

| Button | Click | Ctrl+click |
|---|---|---|
| **Version Up** | next version (+1) | the next **free** version (latest on disk + 1) |
| **Version Down** | previous version (-1, down to **v0**) | the **latest** version on disk |

With **several File Output nodes selected**, every one of them moves from its own version.

The **⟳** button checks the disk again, and **⚙** opens the add-on preferences.

# 🔢 Version patterns
A version is a `v` (or `V`) followed by digits, not glued to a letter or digit before it:

| Path | Version |
|---|---|
| `shot_v003_`, `shot.v1.`, `v01_`, `shot-V12` | ✅ 3, 1, 1, 12 |
| `env2_comp`, `dev10` | ❌ not a version |

- **Padding is kept:** `v009 → v010`, `v1 → v2`, `v99 → v100`.
- **Folder + file name:** when the same number is in both (`renders/v003/shot_v003_`), both move together. With different numbers, only the last one is the version.
- **Path templates** (`{blend_name}`, `{scene_name}`, `{camera_name}`, `{node_name}`, `{resolution_x}`, `{fps:#.##}`...) are resolved before checking the disk.

> _Tip: put a separator after the version (`shot_v003_`). Without one, Blender glues the frame number to it (`shot_v0030001.exr`); that still works with the usual 4-digit frame numbers, but it's harder to read._

# 💾 "Already exists on disk"
Blender adds frame numbers, pass names and the extension to the path, so a version counts as **on disk** when its folder has a file whose name starts with the path's file name.

<img width="398" height="152" alt="already-on-disk" src="https://github.com/user-attachments/assets/7490a284-6c42-42e7-9c4b-25a4e9ca317c" />

Relative paths (`//`) need the `.blend` to be saved first.

# ⚙️ Disk checks
In the add-on preferences (or the **⚙** button), choose how the disk is checked.

<img width="100%" alt="preferences" src="https://github.com/user-attachments/assets/8f7710dc-172d-4c97-920d-4c663f82a14f" />

| Mode | When the disk is read |
|---|---|
| **Automatic** (default) | when a path is shown, and after the events you keep on (below) |
| **On Request** | only when you click **Version Up / Down** or **⟳** |
| **Off** | never: no warning, no latest version, no node colours. The buttons still step the version (Ctrl+click still looks at the disk, since that's what it's for) |

> [!NOTE]
> _There is **no timer and nothing running in the background**: each automatic check is a Blender event that is only hooked up while its option is on. The node colours (and their shades), the **Open in File Explorer** button and the **Render Image / Render Animation** buttons can be turned off in the same place._

# 🖥️ Render farms & command line
Nothing of the add-on runs in command line / farm renders: no checks, no colours. Your paths are plain text, so the farm renders exactly what the `.blend` says, with or without the add-on installed.

# 🧡 Blender Compatibility
- **Output Versioning System** was developed in **Blender 5.3** and works with **Blender 5.0 or newer** (the File Output node's Directory / File Name fields and path templates came with 5.0).

# 📥 Download & Install
There are two ways to install **Output Versioning System**. Pick the one you like best:

<details>
<summary><b>🧩 Blender Extensions (inside Blender)</b></summary>
<br>

<img width="100%" alt="installing" src="https://github.com/user-attachments/assets/30f56a86-acae-422e-bdd3-9f48fe3cb06d" />

**Output Versioning System** is on the official [Blender Extensions](https://extensions.blender.org/add-ons/output-versioning-system/) platform, so you can install it right inside Blender:

- Go to _Edit → Preferences → Get Extensions_;
- If it's your first time there, click **Allow Online Access**;
- Search for **Output Versioning System** and click **Install**.

> _This is the recommended way: Blender will let you know when a new version is out, and you can update it from the same place._

</details>

<details>
<summary><b>📦 Download Zip</b></summary>
<br>

- ⬇️ [**Download Output Versioning System**](https://github.com/danilodelucio/Blender_Output_Versioning_System/releases/download/v0.1.3/Blender_Output_Versioning_System-0.1.3.zip);
- In Blender, go to _Edit → Preferences → Add-ons_;
- Click the **⌄** menu at the top right and choose **Install from Disk...**;
- Select the `.zip` you downloaded (no need to unzip it).

> _Installed this way, Blender won't update it for you. Come back here for new versions, or switch to **Blender Extensions** to get updates automatically._

</details>

Now select a File Output node (or open _Output Properties → Output_) and version away.

Enjoy!

# 📜 License

**Output Versioning System** is free and open source, released under the [GNU GPL v3](LICENSE) (the same license as Blender itself), and you can use it for personal **and commercial** projects, at no cost.

# ☕ Support me!

![Supporters Page](https://danilodelucio.com/wp-content/uploads/2025/12/supporter-badges.jpg)

## Enjoying this tool?
Support me with a coffee on my [Supporters](https://www.danilodelucio.com/supporters) page — get a badge and join the wall of supporters! 😎

You can also ⭐ _star this repository_ ⭐ — it helps a lot with visibility and motivates me to keep developing tools for VFX.

Sharing this project or sending me a positive message would help me in the same way.

# Cheers! 🥂
