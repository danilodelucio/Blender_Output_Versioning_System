# Output Versioning System - the box with labels and buttons (end of the File
# Output node's Properties panel and of the Output panel) and the node tint.
#
# No timer and no polling. With Disk checks on Automatic the disk is read when a
# path is drawn (again at most every 2 s while its panel redraws) and after an
# event (version step, render finished or cancelled, a path edited in the UI,
# file loaded, the Refresh button); each automatic event can be turned off.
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

RECHECK_SECONDS = 2.0


def _panel_status(layout_data):
    """The status to draw, following the Disk checks preference. None = not
    checked (On request mode, before Refresh)."""
    p = prefs()
    mode = p.check_mode if p else "AUTO"
    if mode == "OFF":
        return None
    if mode == "ON_REQUEST":
        return core.cached(layout_data)
    before = core.cached(layout_data)
    st = core.status(layout_data, RECHECK_SECONDS if p is None or p.recheck_on_view else None)
    if before is not None and (before.exists, before.latest) != (st.exists, st.latest):
        refresh_soon()  # something else wrote files (a playblast, a farm): re-tint
    return st


def _centered(parent, text, icon="NONE", alert=False):
    row = parent.row()
    row.alignment = "CENTER"
    row.alert = alert
    row.label(text=text, icon=icon)


def _draw_box(layout, layout_data, operator, target, buttons_enabled=True):
    p = prefs()
    mode = p.check_mode if p else "AUTO"
    st = _panel_status(layout_data)

    box = layout.box()  # dark box: easy to spot, apart from the path fields
    col = box.column(align=True)
    head = col.row()
    head.label(text="Output Versioning System", icon="OUTPUT")
    if mode != "OFF":
        head.operator("ovs.refresh", text="", icon="FILE_REFRESH", emboss=False)
    head.operator("preferences.addon_show", text="", icon="PREFERENCES", emboss=False).module = __package__

    info = col.box().column(align=True)  # the version labels, one shade darker
    if not layout_data.tokens:
        _centered(info, "No version (v001, _v1, .v01...) in the path", "INFO")
    else:
        token = layout_data.tokens[-1]
        version = "Version: " + token[3] + token[4]
        if st is not None and st.state == "OK":
            # Two small boxes, each over its button (Version Up | Version Down):
            # they read like buttons without being clickable.
            halves = info.split(factor=0.5)
            _centered(halves.box(), version)
            _centered(halves.box(), "Latest on disk: " + (st.latest_label or "none"))
        else:
            _centered(info.box(), version)
        if mode == "OFF":
            pass
        elif st is None:
            _centered(info, "Not checked: press Refresh", "FILE_REFRESH")
        elif st.state == "UNRESOLVED":
            _centered(info, "Can't check the disk for this path", "INFO")
        elif st.exists:
            _centered(info, "This version already exists on disk", "ERROR", alert=True)
        else:
            # Labels can't be green: the icon carries the colour.
            _centered(info, "Available: nothing on disk for this version", "STRIP_COLOR_04")

    col.separator()
    row = col.row(align=True)
    row.enabled = buttons_enabled
    row.operator(operator, text="Version Up", icon="TRIA_UP").direction = "UP"
    row.operator(operator, text="Version Down", icon="TRIA_DOWN").direction = "DOWN"
    if p is None or p.show_open_folder:
        col.operator("ovs.open_folder", text="Open in File Explorer", icon="FILEBROWSER").target = target
    if p is not None and not p.show_render_buttons:
        return
    row = col.row(align=True)
    row.operator_context = "INVOKE_DEFAULT"  # same as Render > Render Image / Animation
    row.operator("render.render", text="Render Image", icon="RENDER_STILL").animation = False
    row.operator("render.render", text="Render Animation", icon="RENDER_ANIMATION").animation = True


def draw_node(self, context):
    node = context.active_node
    if node is None or node.bl_idname != FILE_OUTPUT:
        return
    # Enabled even without a version here: other selected nodes may have one.
    _draw_box(self.layout, core.node_layout(node, context.scene), "ovs.version_nodes", "NODE")


def draw_output(self, context):
    layout_data = core.output_layout(context.scene)
    _draw_box(self.layout, layout_data, "ovs.version_output", "OUTPUT", bool(layout_data.tokens))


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
        if p.check_mode == "OFF":
            _untint(node)
            continue
        st = core.status(core.node_layout(node, scene))
        if st.state != "OK":
            _untint(node)
        elif st.exists and p.use_node_tint:
            _tint(node, tuple(p.tint_color))
        elif not st.exists and p.use_free_tint:
            _tint(node, tuple(p.free_color))
        else:
            _untint(node)
    if p.check_mode != "OFF":
        for scene in bpy.data.scenes:
            core.status(core.output_layout(scene))  # the Output panel's path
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


def on_check_pref(_self, _context):
    apply_events()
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


def _auto(option):
    p = prefs()
    return p is not None and p.check_mode == "AUTO" and getattr(p, option)


@persistent
def _on_render_done(*_args):
    if _auto("on_render"):
        refresh_soon()


@persistent
def _on_load(*_args):
    apply_events()
    if _auto("on_load"):
        refresh_soon()


def _on_path_edit(*_args):
    if _auto("on_edit"):
        refresh_soon()


_owner = object()
_WATCHED = (
    (FILE_OUTPUT, "directory"),
    (FILE_OUTPUT, "file_name"),
    ("RenderSettings", "filepath"),
)
_RENDER_HANDLERS = (bpy.app.handlers.render_complete, bpy.app.handlers.render_cancel)


def apply_events():
    """Hook up only the events the preferences ask for, so a check that is off
    costs nothing. The load handler always stays: it re-applies this after a
    file load (which clears message bus subscriptions)."""
    bpy.msgbus.clear_by_owner(_owner)
    for handlers in _RENDER_HANDLERS:
        if _on_render_done in handlers:
            handlers.remove(_on_render_done)
    if _auto("on_render"):
        for handlers in _RENDER_HANDLERS:
            handlers.append(_on_render_done)
    if _auto("on_edit"):
        for type_name, prop in _WATCHED:
            bpy.msgbus.subscribe_rna(
                key=(getattr(bpy.types, type_name), prop), owner=_owner, args=(), notify=_on_path_edit,
            )


def _remove_events():
    bpy.msgbus.clear_by_owner(_owner)
    for handlers in _RENDER_HANDLERS:
        if _on_render_done in handlers:
            handlers.remove(_on_render_done)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)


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
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)
    apply_events()
    refresh_soon()


def unregister():
    _remove_events()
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
