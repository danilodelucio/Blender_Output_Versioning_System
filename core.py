# Output Versioning System - finding the version in a path, checking which
# versions exist on disk and stepping to another one.
# Author: Danilo de Lucio (danilodelucio.com)
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import re
import time

import bpy

# A version token: "v"/"V" + digits, not glued to a letter or digit before it,
# so "_v001", ".v1", "/v03/", "-V2" and "v010" at the start count, while
# "env2" or "dev10" don't.
_TOKEN = re.compile(r"(?<![A-Za-z0-9])([vV])(\d+)")

# Blender writes the frame number (#### = 4 digits by default) straight after
# the file name, so a version at the very end of the name runs into it on disk:
# "shot_v003" + "0001" -> "shot_v0030001.exr".
_FRAME_DIGITS = 4

# Statuses by path, with the time they were read: filled when a path is first
# drawn, emptied by events (version step, render done, path edited, file loaded,
# Refresh), so nothing reads the disk in the background.
_cache = {}


class Status:
    """What the panels show for one path."""

    __slots__ = ("state", "current", "exists", "latest", "latest_label")

    def __init__(self, state, current=None, exists=False, latest=None, latest_label=""):
        self.state = state            # 'OK', 'NO_VERSION' or 'UNRESOLVED'
        self.current = current        # version number in the path
        self.exists = exists          # files for this version are on disk
        self.latest = latest          # highest version found on disk, or None
        self.latest_label = latest_label  # e.g. "v007", as written on disk


# --- Path templates ---------------------------------------------------------

def _format_number(value, fmt):
    """Blender's template format: "###" pads integers, "#.##" sets decimals."""
    whole, _, decimals = fmt.partition(".")
    if decimals:
        text = "%.*f" % (len(decimals), value)
    else:
        text = str(int(round(value)))
    head, dot, tail = text.partition(".")
    negative = head.startswith("-")
    head = head.lstrip("-").zfill(len(whole))
    return ("-" if negative else "") + head + dot + tail


def _variable(expr, scene, node):
    name, _, fmt = expr.partition(":")
    rd = scene.render
    blend = bpy.data.filepath
    if name == "blend_name":
        value = os.path.splitext(os.path.basename(blend))[0] if blend else None
    elif name == "blend_dir":
        value = os.path.dirname(blend) if blend else None
    elif name == "scene_name":
        value = scene.name
    elif name == "camera_name":
        value = scene.camera.name if scene.camera else None
    elif name == "node_name":
        value = node.name if node is not None else None
    elif name == "resolution_x":
        value = int(rd.resolution_x * rd.resolution_percentage / 100)
    elif name == "resolution_y":
        value = int(rd.resolution_y * rd.resolution_percentage / 100)
    elif name == "fps":
        value = rd.fps / rd.fps_base
    else:
        return None
    if value is None:
        return None
    if fmt:
        if isinstance(value, str) or set(fmt) - set("#."):
            return None
        return _format_number(value, fmt)
    return str(value)


def resolve_templates(text, scene, node=None):
    """Expand Blender's path templates ({blend_name}, {fps:#.##}, {{ and }}).
    None when a variable is unknown or has no value (e.g. an unsaved file)."""
    out = []
    i = 0
    while i < len(text):
        if text.startswith("{{", i):
            out.append("{")
            i += 2
        elif text.startswith("}}", i):
            out.append("}")
            i += 2
        elif text[i] == "{":
            end = text.find("}", i)
            if end < 0:
                return None
            value = _variable(text[i + 1:end], scene, node)
            if value is None:
                return None
            out.append(value)
            i = end + 1
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


# --- Version layout ---------------------------------------------------------

class Layout:
    """A path split around the version tokens that move together.

    fields:  the (owner, property) pairs the path is made of, e.g. a File Output
             node's directory + file name, or the render output path.
    texts:   their current values.
    tokens:  (field index, start, end, letter, digits) of each token that moves.
    """

    def __init__(self, fields, separators, scene, node=None):
        self.fields = fields
        self.separators = separators  # text between field i and i + 1
        self.scene = scene
        self.node = node
        self.texts = [getattr(owner, prop) for owner, prop in fields]
        found = []
        for index, text in enumerate(self.texts):
            for m in _TOKEN.finditer(text):
                found.append((index, m.start(), m.end(), m.group(1), m.group(2)))
        numbers = {int(t[4]) for t in found}
        # The same number everywhere (".../v003/shot_v003_") moves together;
        # different numbers: only the last one is the version.
        self.tokens = found if len(numbers) == 1 else found[-1:]

    @property
    def current(self):
        return int(self.tokens[-1][4]) if self.tokens else None

    def pieces(self):
        """The literal text around the moving tokens, joined across fields:
        len(tokens) + 1 strings."""
        pieces = [""]
        for index, text in enumerate(self.texts):
            pos = 0
            for t in self.tokens:
                if t[0] == index:
                    pieces[-1] += text[pos:t[1]]
                    pieces.append("")
                    pos = t[2]
            pieces[-1] += text[pos:]
            if index < len(self.separators):
                sep = self.separators[index]
                pieces[-1] += sep(text) if callable(sep) else sep
        return pieces

    def write(self, number, pads):
        """Put `number` in every moving token (padding per token)."""
        new_texts = list(self.texts)
        for index in range(len(self.texts)):
            text = self.texts[index]
            out = []
            pos = 0
            for k, t in enumerate(self.tokens):
                if t[0] == index:
                    out.append(text[pos:t[1]])
                    out.append(t[3] + str(number).zfill(pads[k]))
                    pos = t[2]
            out.append(text[pos:])
            new_texts[index] = "".join(out)
        for (owner, prop), old, new in zip(self.fields, self.texts, new_texts):
            if old != new:
                setattr(owner, prop, new)


def _dir_join(directory):
    return "" if not directory or directory.endswith(("/", "\\")) else "/"


def node_layout(node, scene):
    return Layout([(node, "directory"), (node, "file_name")], [_dir_join], scene, node)


def output_layout(scene):
    return Layout([(scene.render, "filepath")], [], scene)


# --- Disk -------------------------------------------------------------------

def _files(directory, listing):
    """Names of the files in a folder (cached for one scan)."""
    if directory not in listing:
        try:
            with os.scandir(directory) as it:
                listing[directory] = [e.name for e in it if not e.name.startswith(".") and e.is_file()]
        except OSError:
            listing[directory] = []
    return listing[directory]


def _subdirs(directory):
    try:
        with os.scandir(directory) as it:
            return [e.name for e in it if e.is_dir()]
    except OSError:
        return []


def _absolute(path):
    if path.startswith("//"):
        if not bpy.data.filepath:
            return None  # relative to a file that isn't saved yet
        path = bpy.path.abspath(path)
    return path.replace("\\", "/")


def _hash_run(text):
    """Length of the first run of # (Blender's frame placeholder), 0 if none."""
    start = text.find("#")
    if start < 0:
        return 0
    return len(text[start:]) - len(text[start:].lstrip("#"))


def path_exists(path, listing):
    """Blender appends frame numbers, item names and extensions to the path, so
    a version is "on disk" when its folder holds a file starting with the name
    (up to the first # frame placeholder)."""
    directory, _, name = path.rpartition("/")
    prefix, hashes = name.split("#", 1)[0], _hash_run(name)
    frame_digits = hashes or _FRAME_DIGITS
    for f in _files(directory or "/", listing):
        if not f.startswith(prefix):
            continue
        rest = f[len(prefix):]
        if prefix[-1:].isdigit() and rest[:1].isdigit():
            # "shot_v1" + "0001.exr" is a frame of v1, "shot_v10..." is v10.
            run = len(rest) - len(rest.lstrip("0123456789"))
            if run != frame_digits:
                continue
        return True
    return False


def _resolved_pieces(layout):
    out = []
    for piece in layout.pieces():
        text = resolve_templates(piece, layout.scene, layout.node)
        if text is None:
            return None
        out.append(text)
    return out


def _pads(layout, disk_raws=()):
    """Digits per token: "v003" keeps 3, "v1" grows freely, and a 2-digit
    version like "v10" is padded only if the disk shows "v0X" names."""
    pads = []
    for t in layout.tokens:
        digits = t[4]
        if len(digits) >= 3 or (digits.startswith("0") and len(digits) > 1):
            pads.append(len(digits))
        elif any(len(r) == len(digits) and r.startswith("0") for r in disk_raws):
            pads.append(len(digits))
        else:
            pads.append(1)
    return pads


def _build(pieces, layout, digits):
    """The path with digits[k] in token k."""
    parts = [pieces[0]]
    for k, t in enumerate(layout.tokens):
        parts.append(t[3] + digits[k] + pieces[k + 1])
    return "".join(parts)


def scan(layout):
    """Status of a layout: does the current version exist, and which is the
    latest one on disk. Also returns the raw digit strings seen on disk."""
    if not layout.tokens:
        return Status("NO_VERSION"), []
    pieces = _resolved_pieces(layout)
    if pieces is None:
        return Status("UNRESOLVED", layout.current), []
    first = _absolute(pieces[0] + "x")  # keep a trailing "/" through abspath
    if first is None:
        return Status("UNRESOLVED", layout.current), []
    pieces = [first[:-1]] + pieces[1:]

    listing = {}
    current_path = _build(pieces, layout, [t[4] for t in layout.tokens])
    exists = path_exists(current_path, listing)

    # Candidate versions: the names next to the first token, in its folder.
    parent, _, before = pieces[0].rpartition("/")
    parent = parent or "/"
    after = pieces[1]
    in_name = "/" not in "".join(pieces[1:])  # the token sits in the file name
    cut = after.find("/")
    after_component = after if cut < 0 else after[:cut]
    if len(pieces) > 2 and cut < 0:
        after_component = after  # more tokens later in the same name: prefix only
    # "#" is Blender's frame placeholder, not literal text: match up to it.
    frame_digits = _hash_run(after_component) or _FRAME_DIGITS
    after_component = after_component.split("#", 1)[0]
    pattern = re.compile(re.escape(before) + re.escape(layout.tokens[0][3]) + r"(\d+)" + re.escape(after_component))
    names = _files(parent, listing) if in_name else _subdirs(parent)

    raws = {}
    for name in names:
        m = pattern.match(name)
        if not m or (not in_name and m.end() != len(name) and cut >= 0):
            continue
        digits = m.group(1)
        if in_name and not after_component and len(digits) > frame_digits:
            digits = digits[:-frame_digits]  # the frame number ran into it
        raws.setdefault(int(digits), digits)

    pads = _pads(layout, raws.values())
    latest = None
    for number in sorted(raws, reverse=True):
        digits = [raws[number]] + [str(number).zfill(p) for p in pads[1:]]
        path = _build(pieces, layout, digits)
        if path_exists(path, listing):
            latest = number
            break
    label = layout.tokens[0][3] + raws[latest] if latest is not None else ""
    return Status("OK", layout.current, exists, latest, label), list(raws.values())


def _key(layout):
    return (tuple(layout.texts), _resolved_key(layout))


def cached(layout):
    """The cached status, or None: never reads the disk."""
    hit = _cache.get(_key(layout))
    return hit[1] if hit else None


def status(layout, max_age=None):
    """scan() behind the cache (panels redraw often). max_age: seconds after
    which a cached status is read again; None = until the next event."""
    key = _key(layout)
    now = time.monotonic()
    hit = _cache.get(key)
    if hit and (max_age is None or now - hit[0] < max_age):
        return hit[1]
    result = scan(layout)[0]
    if len(_cache) > 256:
        _cache.clear()
    _cache[key] = (now, result)
    return result


def output_folder(layout):
    """The folder the current path writes into, and the nearest folder of it
    that exists (a new version's folder may not be there yet).
    Returns (folder, existing), or (None, reason) when it can't be resolved."""
    pieces = _resolved_pieces(layout)
    if pieces is None:
        return None, "the path has a template that can't be resolved"
    path = _build(pieces, layout, [t[4] for t in layout.tokens])
    if not path.strip():
        return None, "the path is empty"
    absolute = _absolute(path + "x")  # keep a trailing "/" through abspath
    if absolute is None:
        return None, "the path is relative and the .blend isn't saved yet"
    folder = absolute[:-1].rpartition("/")[0] or "/"
    if not os.path.isabs(folder):
        return None, "the path isn't absolute or relative to the .blend (//)"
    existing = folder
    while not os.path.isdir(existing):
        parent = existing.rpartition("/")[0] or "/"
        if parent == existing:
            return None, "no folder of the path exists"
        existing = parent
    return folder, existing


def _resolved_key(layout):
    scene = layout.scene
    return (bpy.data.filepath, scene.name, scene.camera.name if scene.camera else "",
            layout.node.name if layout.node is not None else "")


def clear_cache():
    _cache.clear()


# --- Stepping ---------------------------------------------------------------

def step(layout, mode, use_disk=True):
    """Move a layout to another version.
    mode: 'UP' (+1), 'DOWN' (-1, not below 0), 'NEXT_FREE' (latest on disk + 1)
    or 'LATEST' (the latest version on disk).
    use_disk=False (disk checks off): plain up/down without reading the disk.
    Returns (old label, new label), or (None, reason) when nothing changed."""
    if not layout.tokens:
        return None, "no version in the path"
    current = layout.current
    if use_disk or mode in ("NEXT_FREE", "LATEST"):
        st, raws = scan(layout)
    else:
        st, raws = Status("OK", current), []
    if mode == "UP":
        number = current + 1
    elif mode == "DOWN":
        if current == 0:
            return None, "already at version 0"
        number = current - 1
    elif mode == "NEXT_FREE":
        if st.state != "OK":
            return None, "can't read the disk for this path"
        number = st.latest + 1 if st.latest is not None else current
    elif mode == "LATEST":
        if st.state != "OK":
            return None, "can't read the disk for this path"
        if st.latest is None:
            return None, "no version on disk yet"
        number = st.latest
    else:
        raise ValueError(mode)
    pads = _pads(layout, raws)
    old = layout.tokens[-1][3] + layout.tokens[-1][4]
    new = layout.tokens[-1][3] + str(number).zfill(pads[-1])
    if old == new:
        return None, "already at " + old
    layout.write(number, pads)
    clear_cache()
    return old, new
