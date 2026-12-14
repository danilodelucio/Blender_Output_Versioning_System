# Output Versioning System - the Version Up / Version Down operators.
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import core

FILE_OUTPUT = "CompositorNodeOutputFile"

_DIRECTIONS = [
    ("UP", "Up", "Next version"),
    ("DOWN", "Down", "Previous version"),
]


def _mode(direction, jump):
    if direction == "UP":
        return "NEXT_FREE" if jump else "UP"
    return "LATEST" if jump else "DOWN"


def _description(direction):
    if direction == "UP":
        return "Version up (+1).\nCtrl+click: jump to the next free version (latest on disk + 1)"
    return "Version down (-1, down to v0).\nCtrl+click: jump to the latest version on disk"


def _refresh():
    from . import ui  # ui imports this module
    ui.refresh()


def _use_disk():
    from . import ui
    p = ui.prefs()
    return p is None or p.check_mode != "OFF"


class _VersionStep:
    direction: bpy.props.EnumProperty(items=_DIRECTIONS, options={"SKIP_SAVE"})
    jump: bpy.props.BoolProperty(
        name="Jump",
        description="Go to the disk's next free version (up) or latest version (down)",
        options={"SKIP_SAVE"},
    )

    @classmethod
    def description(cls, _context, properties):
        return _description(properties.direction)

    def invoke(self, context, event):
        self.jump = event.ctrl
        return self.execute(context)


class OVS_OT_version_nodes(_VersionStep, bpy.types.Operator):
    """Version the selected File Output nodes, each from its own version"""

    bl_idname = "ovs.version_nodes"
    bl_label = "Version File Output Nodes"
    bl_options = {"REGISTER", "UNDO"}

    @staticmethod
    def _nodes(context):
        tree = getattr(context.space_data, "edit_tree", None)
        if tree is None:
            return []
        nodes = [n for n in tree.nodes if n.select and n.bl_idname == FILE_OUTPUT]
        active = tree.nodes.active
        if active is not None and active.bl_idname == FILE_OUTPUT and active not in nodes:
            nodes.append(active)
        return nodes

    @classmethod
    def poll(cls, context):
        return bool(cls._nodes(context))

    def execute(self, context):
        mode = _mode(self.direction, self.jump)
        changed, skipped = [], []
        for node in self._nodes(context):
            old, new = core.step(core.node_layout(node, context.scene), mode, _use_disk())
            if old is None:
                skipped.append("%s (%s)" % (node.name, new))
            else:
                changed.append("%s %s -> %s" % (node.name, old, new))
        if changed:
            _refresh()
            self.report({"INFO"}, "; ".join(changed))
        if skipped:
            self.report({"WARNING"}, "Unchanged: " + "; ".join(skipped))
        return {"FINISHED"} if changed else {"CANCELLED"}


class OVS_OT_version_output(_VersionStep, bpy.types.Operator):
    """Version the render output path"""

    bl_idname = "ovs.version_output"
    bl_label = "Version Output Path"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        return context.scene is not None

    def execute(self, context):
        old, new = core.step(core.output_layout(context.scene), _mode(self.direction, self.jump), _use_disk())
        if old is None:
            self.report({"WARNING"}, "Output path unchanged: " + new)
            return {"CANCELLED"}
        _refresh()
        self.report({"INFO"}, "Output path %s -> %s" % (old, new))
        return {"FINISHED"}


class OVS_OT_refresh(bpy.types.Operator):
    """Check the disk again (e.g. after a farm render wrote new files)"""

    bl_idname = "ovs.refresh"
    bl_label = "Refresh Versions"

    def execute(self, _context):
        _refresh()
        return {"FINISHED"}


class OVS_OT_open_folder(bpy.types.Operator):
    """Open the folder of this output path in the system's file explorer.
    If the version's folder doesn't exist yet, its nearest existing parent opens"""

    bl_idname = "ovs.open_folder"
    bl_label = "Open in File Explorer"

    target: bpy.props.EnumProperty(
        items=[("NODE", "Node", "The active File Output node"), ("OUTPUT", "Output", "The render output path")],
        options={"SKIP_SAVE"},
    )

    @staticmethod
    def _layout(context, target):
        if target == "OUTPUT":
            return core.output_layout(context.scene) if context.scene else None
        tree = getattr(context.space_data, "edit_tree", None)
        node = tree.nodes.active if tree is not None else None
        if node is None or node.bl_idname != FILE_OUTPUT:
            return None
        return core.node_layout(node, context.scene)

    def execute(self, context):
        layout = self._layout(context, self.target)
        if layout is None:
            self.report({"WARNING"}, "No output path to open")
            return {"CANCELLED"}
        folder, existing = core.output_folder(layout)
        if folder is None:
            self.report({"WARNING"}, "Can't open the folder: " + existing)
            return {"CANCELLED"}
        bpy.ops.wm.path_open(filepath=existing)
        if existing != folder:
            self.report({"INFO"}, "Not created yet: %s (opened %s)" % (folder, existing))
        return {"FINISHED"}


classes = (OVS_OT_version_nodes, OVS_OT_version_output, OVS_OT_refresh, OVS_OT_open_folder)
