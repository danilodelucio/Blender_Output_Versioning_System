# Output Versioning System - the box with labels and buttons (end of the File
# Output node's Properties panel and of the Output panel) and the node tint.
#
# No timer and no polling: the disk is read only when a path is first drawn
# and after an event (version step, render finished or cancelled, a path edited
# in the UI, file loaded, the Refresh button).
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
from bpy.app.handlers import persistent

from . import core
from .ops import FILE_OUTPUT

# Saved on a tinted node: [use_custom_color, own r, g, b, tint r, g, b].
_TINT_KEY = "ovs_tint"


def prefs():
    addon = bpy.context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


# --- Panels -----------------------------------------------------------------

def _draw_box(layout, layout_data, st, operator, buttons_enabled=True):
    box = layout.box()  # dark box: easy to spot, apart from the path fields
    col = box.column(align=True)
    head = col.row()
    head.label(text="Output Versioning System", icon="OUTPUT")
    head.operator("ovs.refresh", text="", icon="FILE_REFRESH", emboss=False)

    if st.state == "NO_VERSION":
        col.label(text="No version (v001, _v1, .v01...) in the path", icon="INFO")
    else:
        token = layout_data.tokens[-1]
        row = col.row()
        row.label(text="Version: " + token[3] + token[4])
        if st.state == "OK":
            row.label(text="Latest on disk: " + (st.latest_label or "none"))
        if st.state == "UNRESOLVED":
            col.label(text="Can't check the disk for this path", icon="INFO")
        elif st.exists:
            row = col.row()
            row.alert = True
            row.label(text="This version already exists on disk", icon="ERROR")
        else:
            col.label(text="Available: nothing on disk for this version", icon="CHECKMARK")

    col.separator()
    row = col.row(align=True)
    row.enabled = buttons_enabled
    row.operator(operator, text="Version Down", icon="TRIA_DOWN").direction = "DOWN"
    row.operator(operator, text="Version Up", icon="TRIA_UP").direction = "UP"


def draw_node(self, context):
    node = context.active_node
    if node is None or node.bl_idname != FILE_OUTPUT:
        return
    layout_data = core.node_layout(node, context.scene)
    # Enabled even without a version here: other selected nodes may have one.
    _draw_box(self.layout, layout_data, core.status(layout_data), "ovs.version_nodes")


def draw_output(self, context):
    layout_data = core.output_layout(context.scene)
    st = core.status(layout_data)
    _draw_box(self.layout, layout_data, st, "ovs.version_output", st.state != "NO_VERSION")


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
        node[_TINT_KEY] = [float(node.use_custom_color)] + list(node.color) + list(color)
    elif not (node.use_custom_color and _close(node.color, saved[4:7])):
        return  # the user picked another colour while tinted: theirs wins
    elif _close(saved[4:7], color):
        return  # already this tint
    else:
        node[_TINT_KEY] = list(saved[:4]) + list(color)  # red <-> green, or a new shade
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


def refresh():
    """Read the disk again for every File Output node and output path, tint the
    nodes and redraw the panels. Only called on events, never on a timer."""
    core.clear_cache()
    p = prefs()
    if p is None:
        return
    for scene, node in _file_output_nodes():
        st = core.status(core.node_layout(node, scene))
        if st.state != "OK":
            _untint(node)
        elif st.exists and p.use_node_tint:
            _tint(node, tuple(p.tint_color))
        elif not st.exists and p.use_free_tint:
            _tint(node, tuple(p.free_color))
        else:
            _untint(node)
    wm = bpy.context.window_manager
    for window in (wm.windows if wm else ()):
        for area in window.screen.areas:
            if area.type in {"NODE_EDITOR", "PROPERTIES"}:
                area.tag_redraw()


def untint_all():
    for _scene, node in _file_output_nodes():
        _untint(node)


def on_tint_pref(_self, _context):
    refresh()


# --- Events -----------------------------------------------------------------

def _refresh_once():
    try:
        refresh()
    except Exception as error:
        print("Output Versioning System:", error)
    return None  # one shot


def refresh_soon():
    """Refresh on the main thread at the next idle moment (handlers may run
    off it, and several edits in a row give one refresh)."""
    if not bpy.app.timers.is_registered(_refresh_once):
        bpy.app.timers.register(_refresh_once, first_interval=0.1)


@persistent
def _on_render_done(*_args):
    refresh_soon()


@persistent
def _on_load(*_args):
    _subscribe()
    refresh_soon()


_owner = object()
_WATCHED = (
    (FILE_OUTPUT, "directory"),
    (FILE_OUTPUT, "file_name"),
    ("RenderSettings", "filepath"),
)


def _subscribe():
    """Path fields edited in the UI (message bus; cleared when a file loads)."""
    bpy.msgbus.clear_by_owner(_owner)
    for type_name, prop in _WATCHED:
        bpy.msgbus.subscribe_rna(
            key=(getattr(bpy.types, type_name), prop), owner=_owner, args=(), notify=refresh_soon,
        )


_HANDLERS = (
    (bpy.app.handlers.render_complete, _on_render_done),
    (bpy.app.handlers.render_cancel, _on_render_done),
    (bpy.app.handlers.load_post, _on_load),
)


# --- Register ---------------------------------------------------------------

_appended = []


def register():
    for name, draw in _PANELS:
        panel = getattr(bpy.types, name, None)
        if panel is not None:
            panel.append(draw)
            _appended.append((panel, draw))
    if bpy.app.background:
        return  # farm / command line: no tint, no events
    for handlers, func in _HANDLERS:
        if func not in handlers:
            handlers.append(func)
    _subscribe()
    refresh_soon()


def unregister():
    bpy.msgbus.clear_by_owner(_owner)
    for handlers, func in _HANDLERS:
        if func in handlers:
            handlers.remove(func)
    if bpy.app.timers.is_registered(_refresh_once):
        bpy.app.timers.unregister(_refresh_once)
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
