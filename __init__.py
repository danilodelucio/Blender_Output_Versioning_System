# Output Versioning System
# Version Up / Version Down for File Output nodes and the render output path,
# with a warning when the version already exists on disk.
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import ops, ui


class OVS_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    use_node_tint: bpy.props.BoolProperty(
        name="Already on disk",
        description="Colour File Output nodes whose version already exists on disk",
        default=True,
        update=ui.on_tint_pref,
    )
    tint_color: bpy.props.FloatVectorProperty(
        name="Tint Color",
        subtype="COLOR",
        size=3,
        min=0.0,
        max=1.0,
        default=(0.45, 0.16, 0.16),
        update=ui.on_tint_pref,
    )
    use_free_tint: bpy.props.BoolProperty(
        name="Available",
        description="Colour File Output nodes whose version has nothing on disk yet",
        default=True,
        update=ui.on_tint_pref,
    )
    free_color: bpy.props.FloatVectorProperty(
        name="Available Color",
        subtype="COLOR",
        size=3,
        min=0.0,
        max=1.0,
        default=(0.16, 0.36, 0.2),
        update=ui.on_tint_pref,
    )

    def draw(self, _context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        col = layout.column(heading="Tint File Output Nodes")
        for use, color in (("use_node_tint", "tint_color"), ("use_free_tint", "free_color")):
            row = col.row(align=True)
            row.prop(self, use)
            sub = row.row()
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
