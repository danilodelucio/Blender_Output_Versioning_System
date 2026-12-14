# Output Versioning System
# Version Up / Version Down for File Output nodes and the render output path,
# with a warning when the version already exists on disk.
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import ops, ui


_CHECK_MODES = [
    ("AUTO", "Automatic",
     "Check the disk when a path is shown and after the events below (renders, path edits, file loads)"),
    ("ON_REQUEST", "On Request",
     "Check the disk only when you click Version Up / Down or Refresh"),
    ("OFF", "Off",
     "Never check the disk: no warnings, no latest version, no node colours (Ctrl+click still looks)"),
]


def _bool(name, description, default=True, update=None):
    return bpy.props.BoolProperty(name=name, description=description, default=default, update=update)


def _color(name, default):
    return bpy.props.FloatVectorProperty(
        name=name, subtype="COLOR", size=3, min=0.0, max=1.0, default=default, update=ui.on_tint_pref,
    )


class OVS_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    check_mode: bpy.props.EnumProperty(
        name="Disk Checks", items=_CHECK_MODES, default="AUTO", update=ui.on_check_pref,
    )
    recheck_on_view: _bool(
        "While the panel is on screen",
        "Read the shown path again when its panel redraws, at most every 2 seconds. Catches files written "
        "by anything else (Viewport Render, a farm); costs nothing while the panel is hidden",
        update=ui.on_check_pref,
    )
    on_render: _bool("After a render", "Check again when a render finishes or is cancelled", update=ui.on_check_pref)
    on_edit: _bool("After editing a path", "Check again when you change a directory, file name or output path",
                   update=ui.on_check_pref)
    on_load: _bool("After opening a file", "Check when a .blend is opened", update=ui.on_check_pref)

    show_open_folder: _bool(
        "Open in File Explorer button",
        "Show the Open in File Explorer button at the bottom of the box",
    )
    show_render_buttons: _bool(
        "Render Image / Render Animation buttons",
        "Show the Render Image and Render Animation buttons under Version Up / Down",
    )

    use_node_tint: _bool("Already on disk", "Colour File Output nodes whose version already exists on disk",
                         update=ui.on_tint_pref)
    tint_color: _color("Already on Disk Color", (0.45, 0.16, 0.16))
    use_free_tint: _bool("Available", "Colour File Output nodes whose version has nothing on disk yet",
                         update=ui.on_tint_pref)
    free_color: _color("Available Color", (0.16, 0.36, 0.2))

    def draw(self, _context):
        layout = self.layout
        auto = self.check_mode == "AUTO"

        box = layout.box()
        box.label(text="Disk Checks", icon="FILE_FOLDER")
        box.row().prop(self, "check_mode", expand=True)
        col = box.column(align=True)
        col.active = auto
        col.label(text="Automatic checks:")
        for name in ("recheck_on_view", "on_render", "on_edit", "on_load"):
            col.prop(self, name)
        note = box.column(align=True)
        note.active = False
        note.label(text="Clicking Version Up / Down or Refresh always checks (unless Off).")
        note.label(text="Nothing runs in the background or on the farm (command line renders).")

        box = layout.box()
        box.label(text="Panel", icon="WINDOW")
        col = box.column(align=True)
        col.prop(self, "show_render_buttons")
        col.prop(self, "show_open_folder")

        box = layout.box()
        box.label(text="File Output Node Colours", icon="COLOR")
        col = box.column(align=True)
        col.active = self.check_mode != "OFF"
        for use, color in (("use_node_tint", "tint_color"), ("use_free_tint", "free_color")):
            split = col.split(factor=0.4)
            split.prop(self, use)
            sub = split.row()
            sub.active = getattr(self, use)
            sub.prop(self, color, text="")


classes = (OVS_Preferences,) + ops.classes


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    ui.register()


def unregister():
    ui.unregister()  # untints the nodes, so it still needs the preferences
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
