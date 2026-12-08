# Output Versioning System - the buttons and labels (end of the File Output
# node's Properties panel and of the Output panel) and the red node tint.
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import core
from .ops import FILE_OUTPUT

# Saved on a tinted node: its own colour, to give back when the tint goes.
_TINT_KEY = "ovs_tint"
_TICK_SECONDS = 1.0


def prefs():
    addon = bpy.context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


# --- Panels -----------------------------------------------------------------

def _draw_block(layout, st, operator, buttons_enabled=True):
    col = layout.column(align=True)
    col.separator()
    if st.state == "NO_VERSION":
        col.label(text="No version (v001, _v1, .v01...) in the path", icon="INFO")
    elif st.state == "UNRESOLVED":
        col.label(text="Can't check the disk for this path", icon="INFO")
    else:
        if st.exists:
            row = col.row()
            row.alert = True
            row.label(text="This version already exists on disk", icon="ERROR")
        if st.latest is not None:
            col.label(text="Latest on disk: " + st.latest_label, icon="FILE_FOLDER")
    row = col.row(align=True)
    row.enabled = buttons_enabled
    row.operator(operator, text="Version Down", icon="TRIA_DOWN").direction = "DOWN"
    row.operator(operator, text="Version Up", icon="TRIA_UP").direction = "UP"


def draw_node(self, context):
    node = context.active_node
    if node is None or node.bl_idname != FILE_OUTPUT:
        return
    st = core.status(core.node_layout(node, context.scene))
    # Enabled even without a version here: other selected nodes may have one.
    _draw_block(self.layout, st, "ovs.version_nodes")


def draw_output(self, context):
    st = core.status(core.output_layout(context.scene))
    _draw_block(self.layout, st, "ovs.version_output", st.state != "NO_VERSION")


_PANELS = (
    ("NODE_PT_active_node_properties", draw_node),
    ("RENDER_PT_output", draw_output),
)


# --- Node tint --------------------------------------------------------------

def _close(a, b):
    return all(abs(x - y) < 1e-3 for x, y in zip(a, b))


def _tint(node, color):
    saved = node.get(_TINT_KEY)
    if saved is None:
        # [use_custom_color, own r, g, b, tint r, g, b]
        node[_TINT_KEY] = [float(node.use_custom_color)] + list(node.color) + list(color)
    elif not (node.use_custom_color and _close(node.color, saved[4:7])):
        return  # the user picked another colour while tinted: theirs wins
    elif _close(saved[4:7], color):
        return  # already tinted
    else:
        node[_TINT_KEY] = list(saved[:4]) + list(color)  # the tint colour changed
    node.use_custom_color = True
    node.color = color


def _untint(node):
    saved = node.get(_TINT_KEY)
    if saved is None:
        return
    # A colour the user picked while the tint was on stays.
    if node.use_custom_color and _close(node.color, saved[4:7]):
        node.use_custom_color = bool(saved[0])
        node.color = saved[1:4]
    del node[_TINT_KEY]


def _file_output_nodes():
    for scene in bpy.data.scenes:
        tree = getattr(scene, "compositing_node_group", None)
        if tree is None:
            continue
        for node in tree.nodes:
            if node.bl_idname == FILE_OUTPUT:
                yield scene, node


_last_signature = None


def tick():
    """Every second: tint File Output nodes whose version is on disk, and
    redraw the panels when something on disk changed."""
    global _last_signature
    try:
        p = prefs()
        if p is None:
            return _TICK_SECONDS
        color = tuple(p.tint_color)
        signature = []
        for scene, node in _file_output_nodes():
            st = core.status(core.node_layout(node, scene))
            exists = st.state == "OK" and st.exists
            if exists and p.use_node_tint:
                _tint(node, color)
            else:
                _untint(node)
            signature.append((node.as_pointer(), exists, st.latest))
        for scene in bpy.data.scenes:
            st = core.status(core.output_layout(scene))
            signature.append((scene.as_pointer(), st.exists, st.latest))
        if signature != _last_signature:
            _last_signature = signature
            for window in bpy.context.window_manager.windows:
                for area in window.screen.areas:
                    if area.type in {"NODE_EDITOR", "PROPERTIES"}:
                        area.tag_redraw()
    except Exception as error:  # keep the timer alive
        print("Output Versioning System:", error)
    return _TICK_SECONDS


def untint_all():
    for _scene, node in _file_output_nodes():
        _untint(node)


def on_tint_pref(_self, _context):
    global _last_signature
    _last_signature = None
    if not prefs().use_node_tint:
        untint_all()
    else:
        tick()


# --- Register ---------------------------------------------------------------

_appended = []


def register():
    for name, draw in _PANELS:
        panel = getattr(bpy.types, name, None)
        if panel is not None:
            panel.append(draw)
            _appended.append((panel, draw))
    if not bpy.app.background and not bpy.app.timers.is_registered(tick):
        bpy.app.timers.register(tick, first_interval=_TICK_SECONDS, persistent=True)


def unregister():
    if bpy.app.timers.is_registered(tick):
        bpy.app.timers.unregister(tick)
    try:
        untint_all()
    except Exception:
        pass
    for panel, draw in _appended:
        try:
            panel.remove(draw)
        except (ValueError, RuntimeError):
            pass
    _appended.clear()
