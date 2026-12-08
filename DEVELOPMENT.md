# Output Versioning System - development notes

## Files
| File | What |
|---|---|
| `__init__.py` | add-on preferences (node tint on/off + colour), register |
| `core.py` | version tokens, path templates, disk scan (`scan()` / cached `status()`), `step()` |
| `ops.py` | `ovs.version_nodes` (selected + active File Output nodes of the edited tree) and `ovs.version_output` (scene render path); Ctrl+click sets `jump` in `invoke` |
| `ui.py` | box (name + Refresh, inner box with version / latest / status, version buttons, Render Image / Animation) appended to `NODE_PT_active_node_properties` (File Output only) and `RENDER_PT_output`; `refresh()` = re-read the disk, tint the nodes, redraw; the events that call it |
| `build.sh` | validate + build (`dist/Blender_Output_Versioning_System-<version>.zip`) + install into the real Blender (flatpak); `--zip` = build only |
| `tests/run.sh`, `tests/check.py` (local only, git-ignored) | build, install into a throwaway profile (`~/dl-pipeline/local/ovs-test`, `BLENDER_USER_RESOURCES`), headless checks incl. real Workbench renders |

## How it works
- Token: `(?<![A-Za-z0-9])([vV])(\d+)` in each field (node: `directory` + `file_name`, joined with `/` like Blender does; render: `filepath`). Same number everywhere -> all tokens move; otherwise the last one.
- Padding (`_pads`): 3+ digits or a leading zero keep their width; 2 digits ("v10") are padded only when the disk shows `v0X` names; else unpadded.
- On disk = a file in the folder starting with the file name (up to the first `#`). When the name ends in a digit and the rest starts with digits, the digit run must be exactly 4 (a frame), so `shot_v1` doesn't see `shot_v10...`.
- Latest on disk: names next to the first token (files, or subfolders when the token is in a folder) give candidate numbers, highest first, each confirmed with the on-disk check (so an empty `v004/` doesn't count).
- Templates: own resolver for `blend_name`, `blend_dir`, `scene_name`, `camera_name`, `node_name`, `resolution_x/y` (with %), `fps`, `:#.##` formats, `{{ }}`; checked against `RenderSettings.frame_path` in the tests. Unknown variable or unsaved file -> "Can't check the disk".
- **No timer, no polling.** `core.status(layout, max_age)` caches per path with the read time; `core.cached()` never
  reads. Preference `check_mode`: AUTO = draw reads uncached paths, re-reads the shown one after 2 s when
  `recheck_on_view` (only happens while the panel redraws; Viewport Render calls no render handler, this catches it)
  and `ui.refresh()` runs after the enabled events: `render_complete` / `render_cancel` (`on_render`), msgbus on the
  File Output `directory` / `file_name` and `RenderSettings.filepath` (`on_edit`), `load_post` (`on_load`).
  ON_REQUEST = draw uses the cache only, refresh on Version Up/Down + Refresh. OFF = no reads, no tint, plain steps
  skip the disk (`step(use_disk=False)`). `ui.apply_events()` hooks only the enabled events (called on register,
  preference change and load). Handlers schedule a one-shot timer (`refresh_soon`), so the work runs on the main
  thread. A draw that sees a changed status schedules a refresh to re-tint. Nothing of this runs in background mode.
- Tint: red = this version is on disk, green = available (each on/off + colour in the preferences); no version or
  an unresolvable path = no tint. The node keeps `ovs_tint` = [use_custom_color, own rgb, tint rgb]; a colour the user picks while tinted wins. Disabling the add-on untints.

## Not covered by the headless tests
Panel drawing and `ovs.version_nodes` from the Node Editor (needs a UI): test by hand.

## Planned (phase 2)
"Sync with .blend" version, "Version Up Scene" (save, save as next version, version outputs), dialog on F12 / Ctrl+F12 with Before / After render.
