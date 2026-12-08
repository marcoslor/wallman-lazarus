#!/usr/bin/env python3
"""Shared machinery for the WallMan live-wallpaper APK port (PORTING_SPEC.md Part A).

Python 3 standard library only. Every patch is an exact-count operation: a mismatch
raises PatchCountError instead of silently applying less than the spec requires.
"""

from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import zipfile
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Sequence

# --------------------------------------------------------------------------------------
# Locations and constants
# --------------------------------------------------------------------------------------

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SMALI_SRC_DIR = os.path.join(SCRIPT_DIR, "smali")
HELPER_SRC = os.path.join(SMALI_SRC_DIR, "WallmanCompat.smali")
REDRAW_TEMPLATE = os.path.join(SCRIPT_DIR, "templates", "surfaceRedrawNeeded.smali.tmpl")

DEFAULT_APKS_ROOT = "/Users/marcos/dev/wallman-apks"
DEFAULT_KEYSTORE_ENV = "/Users/marcos/dev/wallman-keystore/keystore.env"
DEFAULT_BUILD_TOOLS = "36.0.0"
DEFAULT_APKTOOL = "/opt/homebrew/bin/apktool"
DEFAULT_FFMPEG = "/opt/homebrew/bin/ffmpeg"  # ffprobe is taken from the same directory
JAVA_HOME_17 = "/opt/homebrew/opt/openjdk@17/libexec/openjdk.jdk/Contents/Home"
RELEASE_TAG = "v1.0-android16-snapdragon"
TARGET_SDK = 36

HELPER_CLASS = "Lwallman/compat/WallmanCompat;"
HELPER_REL = os.path.join("wallman", "compat", "WallmanCompat.smali")

# Every pack port_all.py builds. Only a run that rebuilds all of them may drop entries
# from ported/manifest.json; any smaller run merges into it.
CATALOGUE_PACKS = ("P", "P1", "P2", "P3", "P4", "P4a", "P5", "P6", "P6_EXT", "PFOLD")
# Packs that bundle libGDX (com.badlogic.gdx, obfuscated to smali/vy.smali in P).
LIBGDX_PACKS = ("P", "P1", "P2", "P3", "P4", "P4a", "P5")

# --------------------------------------------------------------------------------------
# Errors
# --------------------------------------------------------------------------------------


class PatchCountError(AssertionError):
    """A patch matched a different number of sites than PORTING_SPEC.md requires."""

    def __init__(self, patch_id: str, expected: int, actual: int, files=None):
        self.patch_id = patch_id
        self.expected = expected
        self.actual = actual
        self.files = dict(files or {})
        detail = ""
        if self.files:
            shown = ", ".join(f"{k}:{v}" for k, v in sorted(self.files.items()))
            detail = f" ({shown})"
        super().__init__(
            f"patch {patch_id!r}: expected {expected} match(es), got {actual}{detail}"
        )


class VerifyError(AssertionError):
    """A built APK failed one of the PORTING_SPEC.md §A2 verification steps."""

    def __init__(self, step: str, pack: str, detail: str = ""):
        self.step = step
        self.pack = pack
        suffix = f": {detail}" if detail else ""
        super().__init__(f"{pack}: verification step {step} failed{suffix}")


class ToolError(RuntimeError):
    """An external tool (apktool, zipalign, apksigner, aapt2, keytool) failed."""

    def __init__(self, tool: str, exit_code: int, detail: str = ""):
        self.tool = tool
        self.exit_code = exit_code
        super().__init__(f"{tool} exited {exit_code}" + (f": {detail}" if detail else ""))


# --------------------------------------------------------------------------------------
# Configuration dataclasses (PORTING_SPEC.md §A8.2)
# --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class RegexPatch:
    id: str
    files: str
    pattern: str
    repl: object  # str | Callable[[re.Match], str]
    flags: int = 0
    expect: int = 1  # total over all matched files


@dataclass(frozen=True)
class AnchoredRegexPatch(RegexPatch):
    """RegexPatch restricted to files containing a literal anchor string (§A5.5)."""

    anchor: str = ""


@dataclass(frozen=True)
class ExactLine:
    id: str
    file: str
    old: str
    new: str
    expect: int = 1  # whole-line, whitespace-trimmed match


@dataclass(frozen=True)
class MethodReplace:
    id: str
    file: str
    signature: str
    body: str
    preconditions: tuple = ()  # ((file, exact substring), ...)


@dataclass(frozen=True)
class ManifestOp:
    kind: str
    arg: object
    expect: int


@dataclass(frozen=True)
class VideoReencode:
    """Re-encode one H.264 MP4 in the work tree (PORTING_SPEC.md §A5.13).

    Size, frame rate and exact frame count are asserted with ffprobe on the source
    and kept in the output; audio is dropped. `level` is the smallest H.264 level
    that admits the frame size and macroblock rate (1440x3216 @ 60 fps needs 5.2).
    `preset` and `threads` are pinned because libx264's output depends on both:
    the default thread count follows the host's CPU count.
    """

    id: str
    path: str  # work-relative, e.g. assets/unlocked.mp4
    width: int
    height: int
    fps: int
    frames: int  # exact frame count of the source, kept in the output
    profile: str = "main"
    level: str = "5.2"
    crf: int = 20
    maxrate: str = "12M"
    bufsize: str = "24M"
    preset: str = "medium"
    threads: int = 8


@dataclass(frozen=True)
class PackConfig:
    name: str
    base_apk: str
    out_name: str
    package: str
    min_sdk: object  # int | None (None = keep)
    version_code: int  # expected new code (old + 1); asserted
    manifest: Sequence[ManifestOp] = ()
    delete_paths: Sequence[str] = ()
    smali: Sequence[object] = ()
    res: Sequence[object] = ()
    res_write: dict = field(default_factory=dict)
    inject_helper: bool = True
    expect: dict = field(default_factory=dict)
    videos: Sequence[VideoReencode] = ()
    # Extra classes copied from scripts/port-apks/smali/<rel> into the pack's last smali
    # dir at the same relative path (§A5.18). Counted as the `extra_smali` metric.
    extra_smali: Sequence[str] = ()
    # Pack-specific post-patch invariants: callables (work) -> {metric: count}; the
    # returned counts join the patch metrics and are checked against `expect`.
    checks: Sequence[Callable] = ()


# --------------------------------------------------------------------------------------
# File helpers
# --------------------------------------------------------------------------------------


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8", newline=None) as fh:
        return fh.read()


def write_text(path: str, text: str) -> None:
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def iter_files(work: str, pattern: str) -> list:
    """Expand a work-relative glob in sorted path order (determinism, §A8.4)."""
    files = [
        path
        for path in glob.glob(os.path.join(work, pattern), recursive=True)
        if os.path.isfile(path)
    ]
    # `**/` matches zero directories in modern Python; make the intent explicit anyway.
    if "**" in pattern:
        direct = pattern.replace(os.sep + "**", "").replace("**" + os.sep, "")
        if direct != pattern:
            files.extend(
                path
                for path in glob.glob(os.path.join(work, direct), recursive=True)
                if os.path.isfile(path)
            )
    return sorted(set(files))


def _indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


# --------------------------------------------------------------------------------------
# Smali patch primitives
# --------------------------------------------------------------------------------------


def apply_regex_patches(work: str, patches: Sequence[RegexPatch]) -> dict:
    counts: dict = {}
    for patch in patches:
        files = iter_files(work, patch.files)
        if isinstance(patch, AnchoredRegexPatch) and patch.anchor:
            files = [path for path in files if patch.anchor in read_text(path)]
        rx = re.compile(patch.pattern, patch.flags)
        total = 0
        per_file = {}
        for path in files:
            text = read_text(path)
            new_text, n = rx.subn(patch.repl, text)
            if n:
                write_text(path, new_text)
                per_file[os.path.relpath(path, work)] = n
                total += n
        if total != patch.expect:
            raise PatchCountError(patch.id, patch.expect, total, per_file)
        counts[patch.id] = counts.get(patch.id, 0) + total
    return counts


def apply_exact_lines(work: str, patches: Sequence[ExactLine]) -> dict:
    counts: dict = {}
    for patch in patches:
        path = os.path.join(work, patch.file)
        if not os.path.isfile(path):
            raise PatchCountError(patch.id, patch.expect, 0, {patch.file: 0})
        text = read_text(path)
        lines = text.split("\n")
        hits = [i for i, line in enumerate(lines) if line.strip() == patch.old.strip()]
        if len(hits) != patch.expect:
            raise PatchCountError(
                patch.id, patch.expect, len(hits), {patch.file: len(hits)}
            )
        for i in hits:
            lines[i] = _indent_of(lines[i]) + patch.new.strip()
        trailer = "\n" if text.endswith("\n") else ""
        write_text(path, "\n".join(lines).rstrip("\n") + trailer)
        counts[patch.id] = counts.get(patch.id, 0) + len(hits)
    return counts


def _method_span(lines: Sequence[str], signature: str):
    needle = ".method " + signature
    starts = [i for i, line in enumerate(lines) if line.strip() == needle]
    if len(starts) != 1:
        return starts, None
    for i in range(starts[0] + 1, len(lines)):
        if lines[i].strip() == ".end method":
            return starts, (starts[0], i)
    return starts, None


def apply_method_replacements(work: str, patches: Sequence[MethodReplace]) -> dict:
    counts: dict = {}
    for patch in patches:
        for rel, needle in patch.preconditions:
            path = os.path.join(work, rel)
            if not os.path.isfile(path) or needle not in read_text(path):
                raise PatchCountError(f"{patch.id}:precondition", 1, 0, {rel: 0})
        path = os.path.join(work, patch.file)
        if not os.path.isfile(path):
            raise PatchCountError(patch.id, 1, 0, {patch.file: 0})
        text = read_text(path)
        lines = text.split("\n")
        starts, span = _method_span(lines, patch.signature)
        if len(starts) != 1 or span is None:
            raise PatchCountError(patch.id, 1, len(starts), {patch.file: len(starts)})
        start, end = span
        body = patch.body.rstrip("\n").split("\n")
        new_lines = lines[:start] + body + lines[end + 1 :]
        trailer = "\n" if text.endswith("\n") else ""
        write_text(path, "\n".join(new_lines).rstrip("\n") + trailer)
        counts[patch.id] = counts.get(patch.id, 0) + 1
    return counts


def apply_smali(work: str, patches: Sequence[object]) -> dict:
    counts: dict = {}
    for patch in patches:
        if isinstance(patch, ExactLine):
            _merge(counts, apply_exact_lines(work, [patch]))
        elif isinstance(patch, MethodReplace):
            _merge(counts, apply_method_replacements(work, [patch]))
        elif isinstance(patch, RegexPatch):
            _merge(counts, apply_regex_patches(work, [patch]))
        else:  # pragma: no cover - defensive
            raise TypeError(f"unsupported smali patch type: {type(patch)!r}")
    return counts


def _merge(dst: dict, src: dict) -> None:
    for key, value in src.items():
        dst[key] = dst.get(key, 0) + value


# --------------------------------------------------------------------------------------
# Manifest tokenizer and operations (§A3)
# --------------------------------------------------------------------------------------

COMPONENT_TAGS = ("service", "activity", "activity-alias", "receiver", "provider")
ELEMENT_RE = re.compile(
    r"<(service|activity|activity-alias|receiver|provider)\b([^>]*?)(/?)>", re.S
)


def _elements(text: str):
    """Yield (tag, attrs_text, start, end, self_closing) in document order."""
    for match in ELEMENT_RE.finditer(text):
        tag = match.group(1)
        self_closing = match.group(3) == "/"
        if self_closing:
            end = match.end()
        else:
            close = "</%s>" % tag
            idx = text.find(close, match.end())
            if idx == -1:
                raise ValueError(f"unterminated <{tag}> element")
            end = idx + len(close)
        yield tag, match.group(2), match.start(), end, self_closing


def _attr(attrs: str, name: str):
    match = re.search(r'android:%s="([^"]*)"' % re.escape(name), attrs)
    return match.group(1) if match else None


def _expand_removal(text: str, start: int, end: int) -> tuple:
    line_start = text.rfind("\n", 0, start) + 1
    if not text[line_start:start].strip():
        start = line_start
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    if not text[end:line_end].strip():
        end = line_end + 1
    return start, end


def _find_element_by(text: str, tag: str, attr_name: str, value: str):
    """Find any tag (not just components), e.g. <uses-permission>."""
    rx = re.compile(r"<%s\b([^>]*?)(/?)>" % re.escape(tag), re.S)
    for match in rx.finditer(text):
        if _attr(match.group(1), attr_name) != value:
            continue
        if match.group(2) == "/":
            return match.group(1), match.start(), match.end()
        close = "</%s>" % tag
        idx = text.find(close, match.end())
        end = idx + len(close) if idx != -1 else match.end()
        return match.group(1), match.start(), end
    return None


def _op_add_exported(text: str, _arg, expect: int) -> tuple:
    inserts = []
    for tag, attrs, start, end, self_closing in _elements(text):
        if tag not in ("service", "activity", "activity-alias", "receiver"):
            continue
        if self_closing:
            continue
        body_start = text.find(">", start) + 1
        if "<intent-filter" not in text[body_start:end]:
            continue
        if _attr(attrs, "exported") is not None:
            continue
        inserts.append(start + 1 + len(tag))
    if len(inserts) != expect:
        raise PatchCountError("manifest:add_exported", expect, len(inserts))
    for pos in sorted(inserts, reverse=True):
        text = text[:pos] + ' android:exported="true"' + text[pos:]
    return text, len(inserts)


def _op_remove_element(text: str, arg, expect: int) -> tuple:
    name = arg if isinstance(arg, str) else arg[0]
    spans = []
    for _tag, attrs, start, end, _ in _elements(text):
        if _attr(attrs, "name") == name or _attr(attrs, "authorities") == name:
            spans.append(_expand_removal(text, start, end))
    if len(spans) != expect:
        raise PatchCountError(f"manifest:remove_element:{name}", expect, len(spans))
    for start, end in sorted(spans, reverse=True):
        text = text[:start] + text[end:]
    return text, len(spans)


def _op_remove_simple(text: str, tag: str, arg: str, expect: int, kind: str):
    rx = re.compile(r"<%s\b[^>]*?/>" % re.escape(tag))
    spans = []
    for match in rx.finditer(text):
        if _attr(match.group(0), "name") == arg:
            spans.append(_expand_removal(text, match.start(), match.end()))
    if len(spans) != expect:
        raise PatchCountError(f"manifest:{kind}:{arg}", expect, len(spans))
    for start, end in sorted(spans, reverse=True):
        text = text[:start] + text[end:]
    return text, len(spans)


def _op_rename_component(text: str, arg, expect: int) -> tuple:
    old, new = arg
    pattern = 'android:name="%s"' % re.escape(old)
    text_new, n = re.subn(pattern, 'android:name="%s"' % new, text)
    if n != expect:
        raise PatchCountError(f"manifest:rename_component:{old}", expect, n)
    return text_new, n


def _op_set_attr_on_element(text: str, arg, expect: int) -> tuple:
    name, attr_name, value = arg
    found = None
    for tag, attrs, start, end, _ in _elements(text):
        if _attr(attrs, "name") == name:
            found = (tag, attrs, start, end)
            break
    if found is None:
        raise PatchCountError(f"manifest:set_attr:{name}", expect, 0)
    tag, attrs, start, _end = found
    tag_end = text.find(">", start)
    head = text[start : tag_end + 1]
    if _attr(attrs, attr_name) is not None:
        new_head = re.sub(
            r'android:%s="[^"]*"' % re.escape(attr_name),
            'android:%s="%s"' % (attr_name, value),
            head,
            count=1,
        )
    else:
        insert_at = 1 + len(tag)
        new_head = (
            head[:insert_at] + ' android:%s="%s"' % (attr_name, value) + head[insert_at:]
        )
    return text[:start] + new_head + text[tag_end + 1 :], 1


def _op_add_permission_after(text: str, arg, expect: int) -> tuple:
    anchor, new_name = arg
    anchor_el = _find_element_by(text, "uses-permission", "name", anchor)
    existing = _find_element_by(text, "uses-permission", "name", new_name)
    if expect == 0:
        if anchor_el is None or existing is None:
            raise PatchCountError(f"manifest:add_permission_after:{anchor}", expect, 0)
        return text, 0
    if anchor_el is None or existing is not None:
        raise PatchCountError(f"manifest:add_permission_after:{anchor}", expect, 0)
    _attrs, start, end = anchor_el
    line_end = text.find("\n", end)
    if line_end == -1:
        line_end = len(text)
    indent = _indent_of(text[text.rfind("\n", 0, start) + 1 : start])
    addition = '\n%s<uses-permission android:name="%s"/>' % (indent, new_name)
    return text[:line_end] + addition + text[line_end:], 1


def _op_add_application_attr(text: str, arg, expect: int) -> tuple:
    attr_name, value = arg
    match = re.search(r"<application\b", text)
    if match is None:
        raise PatchCountError(f"manifest:add_application_attr:{attr_name}", expect, 0)
    start = match.start()
    tag_end = text.find(">", start)
    head = text[start : tag_end + 1]
    if _attr(head, attr_name) is not None:
        if expect != 0:
            raise PatchCountError(
                f"manifest:add_application_attr:{attr_name}", expect, 0
            )
        return text, 0
    if expect == 0:
        raise PatchCountError(f"manifest:add_application_attr:{attr_name}", expect, 0)
    insert_at = start + 1 + len("application")
    addition = ' android:%s="%s"' % (attr_name, value)
    return text[:insert_at] + addition + text[insert_at:], 1


def _op_set_gles(text: str, arg, expect: int) -> tuple:
    text_new, n = re.subn(
        r'android:glEsVersion="[^"]*"', 'android:glEsVersion="%s"' % arg, text
    )
    if n != expect:
        raise PatchCountError("manifest:set_gles", expect, n)
    return text_new, n


def _op_add_gles(text: str, arg, expect: int) -> tuple:
    if "android:glEsVersion" in text:
        raise PatchCountError("manifest:add_gles", expect, 0)
    match = re.search(r"<application\b", text)
    if match is None:
        raise PatchCountError("manifest:add_gles", expect, 0)
    line_start = text.rfind("\n", 0, match.start()) + 1
    indent = _indent_of(text[line_start : match.start()])
    element = (
        '%s<uses-feature android:glEsVersion="%s" android:required="true"/>\n'
        % (indent, arg)
    )
    return text[:line_start] + element + text[line_start:], 1


def apply_manifest(work: str, ops: Sequence[ManifestOp]) -> dict:
    path = os.path.join(work, "AndroidManifest.xml")
    text = read_text(path)
    counts: dict = {}
    for op in ops:
        if op.kind == "add_exported":
            text, n = _op_add_exported(text, op.arg, op.expect)
            key = "exported"
        elif op.kind == "remove_element":
            text, n = _op_remove_element(text, op.arg, op.expect)
            key = "manifest_edits"
        elif op.kind == "rename_component":
            text, n = _op_rename_component(text, op.arg, op.expect)
            key = "manifest_edits"
        elif op.kind == "set_attr_on_element":
            text, n = _op_set_attr_on_element(text, op.arg, op.expect)
            key = "manifest_edits"
        elif op.kind == "remove_meta":
            text, n = _op_remove_simple(text, "meta-data", op.arg, op.expect, op.kind)
            key = "manifest_edits"
        elif op.kind == "remove_permission":
            text, n = _op_remove_simple(
                text, "uses-permission", op.arg, op.expect, op.kind
            )
            key = "manifest_edits"
        elif op.kind == "add_permission_after":
            text, n = _op_add_permission_after(text, op.arg, op.expect)
            key = "coarse_permission"
        elif op.kind == "add_application_attr":
            text, n = _op_add_application_attr(text, op.arg, op.expect)
            key = "extract" if op.arg[0] == "extractNativeLibs" else "back"
        elif op.kind == "set_gles":
            text, n = _op_set_gles(text, op.arg, op.expect)
            key = "gles"
        elif op.kind == "add_gles":
            text, n = _op_add_gles(text, op.arg, op.expect)
            key = "gles"
        else:  # pragma: no cover - defensive
            raise ValueError(f"unknown manifest op: {op.kind}")
        counts[key] = counts.get(key, 0) + n
    write_text(path, text)
    return counts


# --------------------------------------------------------------------------------------
# Resource edits
# --------------------------------------------------------------------------------------


def apply_res(work: str, patches: Sequence[object], writes: dict) -> dict:
    counts: dict = {}
    for patch in patches:
        if isinstance(patch, ExactLine):
            _merge(counts, apply_exact_lines(work, [patch]))
        elif isinstance(patch, RegexPatch):
            _merge(counts, apply_regex_patches(work, [patch]))
        else:  # pragma: no cover - defensive
            raise TypeError(f"unsupported res patch type: {type(patch)!r}")
    for rel, content in writes.items():
        path = os.path.join(work, rel)
        old = read_text(path) if os.path.isfile(path) else ""
        old_thumb = re.search(r'android:thumbnail="([^"]*)"', old)
        new_thumb = re.search(r'android:thumbnail="([^"]*)"', content)
        if new_thumb is not None:
            if old_thumb is None or old_thumb.group(1) != new_thumb.group(1):
                raise PatchCountError(f"res_write:{rel}", 1, 0, {rel: 0})
        write_text(path, content)
    return counts


# --------------------------------------------------------------------------------------
# Helper injection, SDK/version edits
# --------------------------------------------------------------------------------------


def last_smali_dir(work: str) -> str:
    candidates = []
    for name in os.listdir(work):
        if name == "smali":
            candidates.append((1, name))
        else:
            match = re.fullmatch(r"smali_classes(\d+)", name)
            if match:
                candidates.append((int(match.group(1)), name))
    if not candidates:
        raise FileNotFoundError(f"no smali directory under {work}")
    return os.path.join(work, max(candidates)[1])


def inject_helper(work: str, source: str = HELPER_SRC) -> str:
    dest = os.path.join(last_smali_dir(work), HELPER_REL)
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    shutil.copyfile(source, dest)
    return dest


def inject_extra_smali(work: str, rels: Sequence[str], root: str = SMALI_SRC_DIR) -> dict:
    """Copy each scripts/port-apks/smali/<rel> to <last smali dir>/<rel>. A class the
    pack already defines, in any smali dir, is a collision and fails the pack."""
    if not rels:
        return {}
    if len(set(rels)) != len(rels):
        raise PatchCountError("extra_smali:duplicate", len(set(rels)), len(rels))
    dest_root = last_smali_dir(work)
    for rel in rels:
        src = os.path.join(root, rel)
        if not os.path.isfile(src):
            raise PatchCountError("extra_smali:source", 1, 0, {rel: 0})
        clash = [p for p in iter_files(work, os.path.join("smali*", rel))]
        if clash:
            raise PatchCountError("extra_smali:collision", 0, len(clash), {rel: len(clash)})
        dest = os.path.join(dest_root, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copyfile(src, dest)
    return {"extra_smali": len(rels)}


def _sub_once(pattern: str, repl: str, text: str, what: str, flags=re.M) -> str:
    new_text, n = re.subn(pattern, repl, text, flags=flags)
    if n != 1:
        raise PatchCountError(what, 1, n)
    return new_text


def set_sdk_and_version(
    work: str, min_sdk, new_version_code: int
) -> tuple:
    """Edit apktool.yml only: no manifest has <uses-sdk> (§A3.1)."""
    path = os.path.join(work, "apktool.yml")
    text = read_text(path)
    text = _sub_once(
        r"^(\s*targetSdkVersion:\s*)'?\d+'?\s*$",
        r"\g<1>'%d'" % TARGET_SDK,
        text,
        "apktool.yml:targetSdkVersion",
    )
    if min_sdk is not None:
        text = _sub_once(
            r"^(\s*minSdkVersion:\s*)'?\d+'?\s*$",
            r"\g<1>'%d'" % int(min_sdk),
            text,
            "apktool.yml:minSdkVersion",
        )

    match = re.search(r"^(\s*versionCode:\s*)'?(\d+)'?\s*$", text, re.M)
    if match is None:
        raise PatchCountError("apktool.yml:versionCode", 1, 0)
    old_code = int(match.group(2))
    if old_code + 1 != new_version_code:
        raise PatchCountError(
            "apktool.yml:versionCode(old+1)", new_version_code, old_code + 1
        )
    text = text[: match.start()] + match.group(1) + str(new_version_code) + text[match.end() :]

    match = re.search(r"^(\s*versionName:\s*)(.*?)\s*$", text, re.M)
    if match is None:
        raise PatchCountError("apktool.yml:versionName", 1, 0)
    old_name = match.group(2)
    if len(old_name) >= 2 and old_name[0] in "'\"" and old_name[-1] == old_name[0]:
        old_name = old_name[1:-1]
    new_name = old_name + " wallman.1"
    rendered = "'%s'" % new_name if (" " in new_name or "(" in new_name) else new_name
    text = text[: match.start()] + match.group(1) + rendered + text[match.end() :]
    write_text(path, text)

    min_match = re.search(r"^\s*minSdkVersion:\s*'?(\d+)'?\s*$", text, re.M)
    return (int(min_match.group(1)) if min_match else None, new_name)


# --------------------------------------------------------------------------------------
# Post-patch invariants (§A8.2 step 12)
# --------------------------------------------------------------------------------------

PI_RAW_RE = re.compile(r"Landroid/app/PendingIntent;->get(?:Activity|Broadcast|Activities)\(")
SYSPROP_RAW_RE = re.compile(r"Landroid/os/SystemProperties;->get\(")
NETINFO_RAW_RE = re.compile(
    r"invoke-virtual \{[vp]\d+, [vp]\d+\}, Landroid/net/ConnectivityManager;->getNetworkInfo\(Landroid/net/Network;\)Landroid/net/NetworkInfo;"
)
NETINFO_UNGUARDED_RE = re.compile(
    r"(invoke-virtual \{[vp]\d+, [vp]\d+\}, Landroid/net/ConnectivityManager;->getNetworkInfo\(Landroid/net/Network;\)Landroid/net/NetworkInfo;\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*move-result-object (?P<a>[vp]\d+)\n)"
    r"(?P<mid>(?:[ \t]*(?:\.line[^\n]*|\.local[^\n]*)?\n)*?[ \t]*invoke-virtual \{(?P=a)\}, Landroid/net/NetworkInfo;->isConnected\(\)Z\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*move-result (?P<b>[vp]\d+)\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*if-eqz (?P=b), (?P<lbl>:\w+))"
)
KILL_ANCHOR = "assuming deadlock and killing"
KILL_RE = re.compile(r"\n[ \t]*invoke-static \{[vp]\d+\}, Landroid/os/Process;->killProcess\(I\)V\n")


def _smali_files(work: str) -> list:
    return iter_files(work, "smali*/**/*.smali")


def assert_pending_intents_clean(work: str) -> None:
    per_file = {}
    for path in _smali_files(work):
        if os.path.basename(path) == "WallmanCompat.smali":
            continue
        n = len(PI_RAW_RE.findall(read_text(path)))
        if n:
            per_file[os.path.relpath(path, work)] = n
    if per_file:
        raise PatchCountError("post:pendingintent", 0, sum(per_file.values()), per_file)


def assert_sysprop_clean(work: str) -> None:
    per_file = {}
    for path in _smali_files(work):
        n = len(SYSPROP_RAW_RE.findall(read_text(path)))
        if n:
            per_file[os.path.relpath(path, work)] = n
    if per_file:
        raise PatchCountError("post:sysprop", 0, sum(per_file.values()), per_file)


def assert_netinfo_guarded(work: str, expected: int) -> None:
    raw = 0
    unguarded = {}
    for path in _smali_files(work):
        text = read_text(path)
        raw += len(NETINFO_RAW_RE.findall(text))
        n = len(NETINFO_UNGUARDED_RE.findall(text))
        if n:
            unguarded[os.path.relpath(path, work)] = n
    if raw != expected or unguarded:
        raise PatchCountError("post:netinfo", expected, raw, unguarded)


def assert_kill_removed(work: str) -> None:
    per_file = {}
    for path in _smali_files(work):
        text = read_text(path)
        if KILL_ANCHOR not in text:
            continue
        n = len(KILL_RE.findall(text))
        if n:
            per_file[os.path.relpath(path, work)] = n
    if per_file:
        raise PatchCountError("post:kill", 0, sum(per_file.values()), per_file)


PEDANTIC_ANCHOR = "no uniform with name"
# The private fetchUniformLocation(String) wrapper: reads the static pedantic flag and
# passes it to fetchUniformLocation(String, boolean). Names are R8-obfuscated in P.
PEDANTIC_READ_RE = re.compile(
    r"sget-boolean ([vp]\d+), (L[^;\s]+;)->(\w+):Z\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*"
    r"invoke-virtual \{p0, p1, \1\}, \2->\w+\(Ljava/lang/String;Z\)I"
)
_NON_INSTRUCTION_RE = re.compile(r"^\s*(?:$|\.line\b|\.local\b|\.end local\b|\.restart local\b)")


def assert_pedantic_off(work: str) -> None:
    """libGDX ShaderProgram.pedantic is false from class init on, and nothing sets it.

    With pedantic true, a uniform the GLSL compiler optimised out (Adreno 830 folds
    `x * 0.0` and drops u_normalMap from Mars/Pluto) makes fetchUniformLocation throw
    IllegalArgumentException("no uniform with name ..."). With it false the location is
    -1, which glUniform* ignores.
    """
    files = _smali_files(work)
    shader_files = [path for path in files if PEDANTIC_ANCHOR in read_text(path)]
    if len(shader_files) != 1:
        raise PatchCountError(
            "post:pedantic",
            1,
            len(shader_files),
            {os.path.relpath(path, work): 1 for path in shader_files},
        )
    shader = shader_files[0]
    reads = {(m.group(2), m.group(3)) for m in PEDANTIC_READ_RE.finditer(read_text(shader))}
    if len(reads) != 1:
        raise PatchCountError(
            "post:pedantic:read", 1, len(reads), {os.path.relpath(shader, work): len(reads)}
        )
    owner, name = reads.pop()
    bad = {}
    decl = re.findall(
        r"^\.field [^\n]*\bstatic [^\n]*\b%s:Z(?: = (\w+))?\s*$" % re.escape(name),
        read_text(shader),
        re.M,
    )
    if len(decl) != 1 or decl[0] not in ("", "false"):
        bad[os.path.relpath(shader, work) + ":field"] = 1
    store = re.compile(
        r"^\s*sput-boolean ([vp]\d+), %s->%s:Z\s*$" % (re.escape(owner), re.escape(name))
    )
    for path in files:
        lines = read_text(path).split("\n")
        for i, line in enumerate(lines):
            match = store.match(line)
            if not match:
                continue
            j = i - 1
            while j >= 0 and _NON_INSTRUCTION_RE.match(lines[j]):
                j -= 1
            if j < 0 or lines[j].strip() != "const/4 %s, 0x0" % match.group(1):
                rel = os.path.relpath(path, work)
                bad[rel] = bad.get(rel, 0) + 1
    if bad:
        raise PatchCountError("post:pedantic", 0, sum(bad.values()), bad)


def assert_pfold_advance(work: str) -> None:
    per_file = {}
    for path in iter_files(work, "smali*/**/*.smali"):
        text = read_text(path)
        n = len(
            re.findall(
                r"const-wide/16 v20, 0x0\n(?:\s*\n)*\s*move/from16 v0, v18\n"
                r"(?:\s*\n)*\s*move-wide/from16 v1, v20\n(?:\s*\n)*\s*"
                r"invoke-virtual \{v4, v0, v1, v2\}, Landroid/media/MediaCodec;->releaseOutputBuffer\(IJ\)V",
                text,
            )
        )
        if n:
            per_file[os.path.relpath(path, work)] = n
    if per_file:
        raise PatchCountError("post:pfold_advance", 0, sum(per_file.values()), per_file)


def assert_no_helper_refs(work: str) -> None:
    """A pack built without WallmanCompat (PFOLD) must not reference it anywhere."""
    per_file = {}
    for path in _smali_files(work):
        n = read_text(path).count(HELPER_CLASS)
        if n:
            per_file[os.path.relpath(path, work)] = n
    if per_file:
        raise PatchCountError("post:no_helper", 0, sum(per_file.values()), per_file)


# Register-flow helpers for the invariants below. Smali is read as straight-line text
# inside one method: good enough to pin a constant to the call that consumes it when
# both sit in the same basic block, which every caller below checks.
_NO_DEST_OPS = re.compile(
    r"^(?:invoke|if-|goto|return|throw|iput|sput|aput|fill-array-data|packed-switch|"
    r"sparse-switch|monitor-|nop)"
)
_INSN_RE = re.compile(r"^\s*([a-z][\w/-]*) ([vp]\d+)\b")


def _reg_num(reg: str) -> int:
    return int(reg[1:])


def _last_write(lines: Sequence[str], index: int, reg: str):
    """Nearest line above `index` (same method) that writes `reg`, or None.

    A wide op writing v(n-1) also overwrites vn, and a wide op writing vn writes
    v(n+1), so both count as writes to the pair.
    """
    kind, num = reg[0], _reg_num(reg)
    for j in range(index - 1, -1, -1):
        line = lines[j]
        if line.startswith(".method ") or line.startswith(".end method"):
            return None
        match = _INSN_RE.match(line)
        if not match or _NO_DEST_OPS.match(match.group(1)):
            continue
        op, dest = match.group(1), match.group(2)
        if dest[0] != kind:
            continue
        n = _reg_num(dest)
        wide = "-wide" in op
        if n == num or (wide and n + 1 == num):
            return line.strip()
    return None


def _method_start(lines: Sequence[str], index: int) -> int:
    for j in range(index, -1, -1):
        if lines[j].startswith(".method "):
            return j
    return 0


# ---- §A5.12 P4 GPSTracker location request interval -----------------------------------

GPS_FILE = "smali_classes3/com/breel/wallpapers19/compass/sensors/GPSTracker.smali"
GPS_CALL = (
    "Landroid/location/LocationManager;->requestLocationUpdates("
    "Ljava/lang/String;JFLandroid/location/LocationListener;)V"
)
GPS_TIME_LITERAL = "0xea60"  # 60_000 ms; needs const-wide/32 (> 0x7fff)
GPS_DISTANCE_LITERAL = "0x42c80000"  # 100.0f; exact in const/high16
_GAP = r"(?:[ \t]*(?:\.line \d+)?\n)*"
GPS_PATTERN = (
    r"^(?P<i>[ \t]*)const-wide/16 (?P<t>v\d+), 0x1\n"
    r"(?P<g1>" + _GAP + r")"
    r"[ \t]*const/4 (?P<d>v\d+), 0x0\n"
    r"(?P<tail>" + _GAP + r"[ \t]*const-string (?P<s>v\d+), \"(?:network|gps)\"\n"
    + _GAP + r"[ \t]*move-object (?P<l>v\d+), p0\n" + _GAP + r"[ \t]*"
    r"invoke-virtual/range \{(?P<a>v\d+) \.\. (?P<e>v\d+)\}, " + re.escape(GPS_CALL) + r")"
)


def _gps_repl(match: "re.Match") -> str:
    # invoke-virtual/range {a .. a+5}: manager, provider, minTime (wide a+2/a+3),
    # minDistance (a+4), listener (a+5). Every constant must feed exactly that slot.
    base = _reg_num(match.group("a"))
    want = {"s": base + 1, "t": base + 2, "d": base + 4, "l": base + 5, "e": base + 5}
    for name, num in want.items():
        if match.group(name) != "v%d" % num:
            raise PatchCountError("gps:registers", 1, 0, {name: _reg_num(match.group(name))})
    i = match.group("i")
    return (
        f"{i}const-wide/32 {match.group('t')}, {GPS_TIME_LITERAL}\n"
        f"{match.group('g1')}"
        f"{i}const/high16 {match.group('d')}, {GPS_DISTANCE_LITERAL}    # 100.0f\n"
        f"{match.group('tail')}"
    )


def gps_interval_patch(file: str = GPS_FILE, expect: int = 2) -> RegexPatch:
    """requestLocationUpdates(provider, 1L, 0.0f, this) -> (provider, 60000L, 100.0f, this)."""
    return RegexPatch("gps", file, GPS_PATTERN, _gps_repl, flags=re.M, expect=expect)


def assert_gps_throttled(work: str, file: str = GPS_FILE, expected: int = 2) -> dict:
    """Every requestLocationUpdates in `file` reads 60000 ms / 100 m from its own slots."""
    rel = file
    path = os.path.join(work, rel)
    if not os.path.isfile(path):
        raise PatchCountError("post:gps", expected, 0, {rel: 0})
    lines = read_text(path).split("\n")
    calls = 0
    bad = 0
    for i, line in enumerate(lines):
        if "requestLocationUpdates(" not in line:
            continue
        match = re.search(r"invoke-virtual/range \{(v\d+) \.\. v\d+\}, " + re.escape(GPS_CALL), line)
        if not match:
            bad += 1  # any other overload would bypass the interval
            continue
        calls += 1
        base = _reg_num(match.group(1))
        t, d = "v%d" % (base + 2), "v%d" % (base + 4)
        if _last_write(lines, i, t) != f"const-wide/32 {t}, {GPS_TIME_LITERAL}":
            bad += 1
        wd = _last_write(lines, i, d) or ""
        if not re.match(r"const/high16 %s, %s\b" % (d, GPS_DISTANCE_LITERAL), wd):
            bad += 1
    if calls != expected or bad:
        raise PatchCountError("post:gps", expected, calls, {rel: bad})
    return {}


def gps_check(file: str = GPS_FILE, expected: int = 2) -> Callable:
    return lambda work: assert_gps_throttled(work, file, expected)


# ---- §A5.14 60 Hz frame-rate vote on every wallpaper engine surface -------------------

ENGINE_SUPER_CLASS = "Landroid/service/wallpaper/WallpaperService$Engine;"
ENGINE_SUPER = ".super " + ENGINE_SUPER_CLASS
FRAMERATE_CALL = (
    "invoke-static {p1}, Lwallman/compat/WallmanCompat;->"
    "capFrameRate(Landroid/view/SurfaceHolder;)V"
)
FRAMERATE_PATTERN = (
    r"^(\.method public onSurface(?:Created\(Landroid/view/SurfaceHolder;\)V"
    r"|Changed\(Landroid/view/SurfaceHolder;III\)V)\n"
    r"[ \t]*\.(?:locals|registers) \d+\n)"
)
# p1 (the holder) is only read; invoke-static has no result, so no register changes.
FRAMERATE_REPL = r"\1\n    " + FRAMERATE_CALL + "\n"
_SURFACE_METHOD_RE = re.compile(
    r"^\.method [^\n]*\bonSurface(Created|Changed)\(Landroid/view/SurfaceHolder;(?:III)?\)V$"
)
_SKIP_DIRECTIVE_RE = re.compile(
    r"^\s*(?:$|#|\.locals\b|\.registers\b|\.param\b|\.end param\b|\.line\b|\.prologue\b)"
)


def framerate_patch(expect: int) -> AnchoredRegexPatch:
    """Call WallmanCompat.capFrameRate(holder) first in each direct Engine subclass's
    onSurfaceCreated(SurfaceHolder) and onSurfaceChanged(SurfaceHolder, III)."""
    return AnchoredRegexPatch(
        "framerate",
        "smali*/**/*.smali",
        FRAMERATE_PATTERN,
        FRAMERATE_REPL,
        flags=re.M,
        expect=expect,
        anchor=ENGINE_SUPER,
    )


def _first_instruction(lines: Sequence[str], start: int) -> str:
    in_annotation = False
    for line in lines[start + 1 :]:
        stripped = line.strip()
        if stripped.startswith(".annotation"):
            in_annotation = True
            continue
        if in_annotation:
            if stripped == ".end annotation":
                in_annotation = False
            continue
        if _SKIP_DIRECTIVE_RE.match(line):
            continue
        return stripped
    return ""


def assert_frame_rate_capped(work: str, expected: int) -> dict:
    """Every Engine surface callback runs capFrameRate(p1) before anything else.

    Direct WallpaperService$Engine subclasses must start each onSurfaceCreated /
    onSurfaceChanged with the call; deeper subclasses that override them must call
    super (so the hooked base runs). The call appears nowhere else.
    """
    files = _smali_files(work)
    supers, texts = {}, {}
    for path in files:
        text = read_text(path)
        cls = re.search(r"^\.class [^\n]*?(L[^;\s]+;)\s*$", text, re.M)
        sup = re.search(r"^\.super (L[^;\s]+;)\s*$", text, re.M)
        if cls and sup:
            supers[cls.group(1)] = sup.group(1)
            texts[cls.group(1)] = (path, text)

    def depth(cls):
        seen = 0
        while cls in supers and seen < 64:
            cls = supers[cls]
            seen += 1
            if cls == ENGINE_SUPER_CLASS:
                return seen
        return 0

    hooked = 0
    bad = {}
    for cls, (path, text) in texts.items():
        level = depth(cls)
        if not level:
            continue
        lines = text.split("\n")
        rel = os.path.relpath(path, work)
        for i, line in enumerate(lines):
            match = _SURFACE_METHOD_RE.match(line)
            if not match:
                continue
            if level == 1:
                if _first_instruction(lines, i) == FRAMERATE_CALL:
                    hooked += 1
                else:
                    bad[rel] = bad.get(rel, 0) + 1
            else:
                end = next(
                    (j for j in range(i, len(lines)) if lines[j].strip() == ".end method"),
                    len(lines),
                )
                body = "\n".join(lines[i:end])
                if not re.search(
                    r"invoke-super \{p0, p1[^}]*\}, L[^;]+;->onSurface%s\(" % match.group(1),
                    body,
                ):
                    bad[rel] = bad.get(rel, 0) + 1
    total_calls = 0
    for path in files:
        if os.path.basename(path) == "WallmanCompat.smali":
            continue
        total_calls += read_text(path).count("Lwallman/compat/WallmanCompat;->capFrameRate(")
    if expected:
        helper = [p for p in files if p.endswith(os.path.join("wallman", "compat", "WallmanCompat.smali"))]
        helper_text = read_text(helper[0]) if len(helper) == 1 else ""
        if (
            ".method public static capFrameRate(Landroid/view/SurfaceHolder;)V" not in helper_text
            or "Landroid/view/Surface;->setFrameRate(FI)V" not in helper_text
        ):
            bad["WallmanCompat.smali"] = 1
    if hooked != expected or total_calls != expected or bad:
        raise PatchCountError("post:framerate", expected, hooked, bad)
    return {}


# ---- §A5.15 EGL context kept across pause (libGDX packs; already upstream) ------------

EGL_PRESERVE_NAME = "setPreserveEGLContextOnPause"
GLSV20 = "Lcom/badlogic/gdx/backends/android/surfaceview/GLSurfaceView20;"


def assert_egl_preserved(work: str) -> dict:
    """libGDX AndroidGraphics already asks the GLSurfaceView to keep its EGL context.

    The AndroidGraphics constructor (P: R8 `qn.<init>`) stores the view from
    createGLSurfaceView and then calls preserveEGLContextOnPause() (P: `qn.j()`),
    which, for a GLSurfaceView20 (a subclass of android.opengl.GLSurfaceView, the
    class AndroidGraphicsLiveWallpaper builds on API > 10), reflectively calls
    setPreserveEGLContextOnPause(true). Asserted per pack instead of patched: a second,
    direct call would change nothing. Returns {"egl_preserve": 1}.
    """
    files = _smali_files(work)
    owners = [
        p
        for p in files
        if '"%s"' % EGL_PRESERVE_NAME in read_text(p)
        and os.sep + "surfaceview" + os.sep not in p
    ]
    if len(owners) != 1:
        raise PatchCountError(
            "post:egl_preserve", 1, len(owners), {os.path.relpath(p, work): 1 for p in owners}
        )
    path = owners[0]
    rel = os.path.relpath(path, work)
    text = read_text(path)
    lines = text.split("\n")
    cls = re.search(r"^\.class [^\n]*?(L[^;\s]+;)\s*$", text, re.M).group(1)
    problems = []

    idx = next(i for i, line in enumerate(lines) if '"%s"' % EGL_PRESERVE_NAME in line)
    start = _method_start(lines, idx)
    header = re.match(r"^\.method (?:protected|public) (\w+)\(\)V$", lines[start])
    end = next(j for j in range(idx, len(lines)) if lines[j].strip() == ".end method")
    body = lines[start:end]
    if header is None:
        problems.append("method")
    if not any(re.search(r"instance-of [vp]\d+, [vp]\d+, " + re.escape(GLSV20), l) for l in body):
        problems.append("instance-of")
    value_of = [
        (k, m.group(1))
        for k, l in enumerate(body)
        for m in [re.search(r"invoke-static \{([vp]\d+)\}, Ljava/lang/Boolean;->valueOf\(Z\)", l)]
        if m
    ]
    if len(value_of) != 1 or _last_write(body, value_of[0][0], value_of[0][1]) != (
        "const/4 %s, 0x1" % value_of[0][1] if value_of else None
    ):
        problems.append("true")
    if not any("Ljava/lang/reflect/Method;->invoke(" in l for l in body):
        problems.append("invoke")

    if header is not None:
        call = "invoke-virtual {p0}, %s->%s()V" % (cls, header.group(1))
        ctor_ok = False
        for i, line in enumerate(lines):
            if not re.match(r"^\.method [^\n]*constructor <init>\(", line):
                continue
            stop = next(j for j in range(i, len(lines)) if lines[j].strip() == ".end method")
            ctor = [l.strip() for l in lines[i:stop]]
            store = [k for k, l in enumerate(ctor) if re.match(
                r"iput-object [vp]\d+, p0, %s->\w+:Landroid/view/View;$" % re.escape(cls), l)]
            calls = [k for k, l in enumerate(ctor) if l == call]
            if store and calls and store[0] < calls[0]:
                ctor_ok = True
        if not ctor_ok:
            problems.append("constructor")

    view20 = [p for p in files if p.endswith(os.path.join("surfaceview", "GLSurfaceView20.smali"))]
    if len(view20) != 1 or ".super Landroid/opengl/GLSurfaceView;" not in read_text(view20[0]):
        problems.append("GLSurfaceView20 super")
    direct = [
        os.path.relpath(p, work)
        for p in files
        if os.sep + "surfaceview" + os.sep not in p
        and re.search(r"->%s\(Z\)V" % EGL_PRESERVE_NAME, read_text(p))
    ]
    if direct:
        problems.append("direct setter")
    if problems:
        raise PatchCountError("post:egl_preserve", 0, len(problems), {rel: ",".join(problems)})
    return {"egl_preserve": 1}


# ---- §A5.16 Satellite clouds root.json baseUrl http:// -> https:// --------------------

CLOUDS_TASK_GLOB = "smali*/**/CloudsProvider$CloudUpdatingTask.smali"
CLOUDS_ROOT_URL = "https://mw1.google.com/mw-weather/clouds-cubemap/root.json"
_REPLACE_RE = re.compile(
    r"invoke-virtual \{([vp]\d+), ([vp]\d+), ([vp]\d+)\}, Ljava/lang/String;->replace\("
    r"Ljava/lang/CharSequence;Ljava/lang/CharSequence;\)Ljava/lang/String;"
)


def count_https_rewrites(text: str) -> int:
    """`url.replace("http://", "https://")` sites. The "https://" operand must be
    written right before the call; the "http://" operand is either written right
    before it too (P1) or set earlier in the method and the same pair is checked by
    `url.startsWith(old)` just before (P3)."""
    lines = text.split("\n")
    n = 0
    for i, line in enumerate(lines):
        match = _REPLACE_RE.search(line)
        if not match:
            continue
        url, old, new = match.groups()
        if _last_write(lines, i, new) != 'const-string %s, "https://"' % new:
            continue
        if _last_write(lines, i, old) == 'const-string %s, "http://"' % old:
            n += 1
            continue
        start = _method_start(lines, i)
        seg = lines[start:i]
        set_old = [k for k, l in enumerate(seg) if l.strip() == 'const-string %s, "http://"' % old]
        guard = [k for k, l in enumerate(seg) if l.strip() == (
            "invoke-virtual {%s, %s}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z"
            % (url, old))]
        if set_old and guard and set_old[0] < guard[-1]:
            n += 1
    return n


def assert_clouds_https(work: str, expected: int) -> dict:
    """Exactly one CloudUpdatingTask, fetching the https root.json, with `expected`
    http->https rewrites of its baseUrl. Returns {"clouds_https": n}."""
    files = iter_files(work, CLOUDS_TASK_GLOB)
    if len(files) != 1:
        raise PatchCountError("post:clouds_https", 1, len(files))
    text = read_text(files[0])
    rel = os.path.relpath(files[0], work)
    if text.count('"%s"' % CLOUDS_ROOT_URL) != 1:
        raise PatchCountError("post:clouds_https:root", 1, text.count(CLOUDS_ROOT_URL), {rel: 0})
    n = count_https_rewrites(text)
    if n != expected:
        raise PatchCountError("post:clouds_https", expected, n, {rel: n})
    return {"clouds_https": n}


def clouds_check(expected: int) -> Callable:
    return lambda work: assert_clouds_https(work, expected)


# ---- §A5.17 wind and storm feeds from the WallMan live-weather branch -----------------

# Published by the NOAA-GFS generator, format-compatible with the frozen Google files.
# HTTPS is required: the storm task casts its connection to HttpsURLConnection.
LIVE_WEATHER_BASE = "https://raw.githubusercontent.com/marcoslor/WallManAssets/live-weather/"
LIVE_STORMS_URL = LIVE_WEATHER_BASE + "storm_locations"
GSTATIC_WIND_BASE = "https://www.gstatic.com/pixel/livewallpaper/windy/"
GSTATIC_STORMS_URL = "https://www.gstatic.com/pixel/livewallpaper/myworld/storm_locations"
# Only ever compared with equals() to decide whether to inflate the body; never fetched.
GSTATIC_STORMS_COMPRESSED = (
    "https://www.gstatic.com/pixel/livewallpaper/temp/storm_locations.compressed"
)
_FEED_GAP = r"(?:[ \t]*(?:\.line \d+|\.local [^\n]*|\.end local [^\n]*)?\n)*"


def _const_url_pattern(url: str) -> str:
    # The closing quote right after the URL keeps `.../storm_locations.compressed` out.
    return r'^([ \t]*const-string [vp]\d+, )"' + re.escape(url) + r'"$'


def wind_url_patch(expect: int = 1) -> AnchoredRegexPatch:
    """WindVectorField.requestGribUpdate: `GSTATIC_WIND_BASE + zoomLevel + ".jpg"` ->
    `LIVE_WEATHER_BASE + zoomLevel + ".jpg"` (zoomLevel: gfs_wind_500 / gfs_wind_1000)."""
    return AnchoredRegexPatch(
        "wind_url", "smali*/**/*.smali", _const_url_pattern(GSTATIC_WIND_BASE),
        r'\1"' + LIVE_WEATHER_BASE + '"', flags=re.M, expect=expect, anchor=GSTATIC_WIND_BASE,
    )


def storms_url_patch(expect: int = 1) -> AnchoredRegexPatch:
    """StormsProvider$StormsUpdatingTask.doInBackground: the fetched storm_locations URL."""
    return AnchoredRegexPatch(
        "storms_url", "smali*/**/*.smali", _const_url_pattern(GSTATIC_STORMS_URL),
        r'\1"' + LIVE_STORMS_URL + '"', flags=re.M, expect=expect, anchor=GSTATIC_STORMS_URL,
    )


_FEED_FIELD_NEW = {GSTATIC_WIND_BASE: LIVE_WEATHER_BASE, GSTATIC_STORMS_URL: LIVE_STORMS_URL}
FEED_FIELD_PATTERN = (
    r'^(\.field [^\n]*static final \w+:Ljava/lang/String; = )"('
    + re.escape(GSTATIC_WIND_BASE) + "|" + re.escape(GSTATIC_STORMS_URL) + r')"$'
)


def feed_consts_patch(expect: int) -> RegexPatch:
    """The javac-inlined `PROXY_SERVER_URL` / `STORMS_URL` constants. Nothing reads
    them at runtime; rewritten so no frozen feed URL is left in the pack."""
    return RegexPatch(
        "feed_consts", "smali*/**/*.smali", FEED_FIELD_PATTERN,
        lambda m: '%s"%s"' % (m.group(1), _FEED_FIELD_NEW[m.group(2)]),
        flags=re.M, expect=expect,
    )


WIND_HOUR_ANCHOR = '"wind_field_"'
WIND_HOUR_PATTERN = (
    r"^(?P<i>[ \t]*)const/16 (?P<r>[vp]\d+), 0xa\n"
    r"(?P<tail>" + _FEED_GAP
    + r"[ \t]*invoke-virtual \{[vp]\d+, (?P=r)\}, Landroid/icu/util/Calendar;->get\(I\)I\n"
    + _FEED_GAP + r"[ \t]*move-result (?P<h>[vp]\d+)\n"
    + _FEED_GAP + r"[ \t]*rem-int/lit8 [vp]\d+, (?P=h), 0x6\n)"
)


def wind_hour_patch(expect: int = 1) -> AnchoredRegexPatch:
    """The 6-hour wind cache slot reads Calendar.HOUR (0xa, 12-hour clock), so 00-05h
    and 12-17h share a key and the afternoon refresh is skipped. Read HOUR_OF_DAY (0xb)."""
    return AnchoredRegexPatch(
        "wind_hour", "smali*/**/*.smali", WIND_HOUR_PATTERN,
        r"\g<i>const/16 \g<r>, 0xb    # Calendar.HOUR_OF_DAY (was HOUR)\n\g<tail>",
        flags=re.M, expect=expect, anchor=WIND_HOUR_ANCHOR,
    )


def _has_internet_permission(work: str) -> bool:
    text = read_text(os.path.join(work, "AndroidManifest.xml"))
    return _find_element_by(text, "uses-permission", "name", "android.permission.INTERNET") is not None


def assert_live_feeds(work: str, wind: int, storms: int) -> dict:
    """No frozen gstatic wind/storm URL is left anywhere; `wind` fetch bases and
    `storms` fetch URLs point at LIVE_WEATHER_BASE; each wind file's cache slot is
    derived from HOUR_OF_DAY, never HOUR; the pack may use the network."""
    if not LIVE_WEATHER_BASE.startswith("https://"):
        raise PatchCountError("post:feeds:https", 1, 0)
    left = {}
    base_hits = {}
    storm_hits = 0
    for path in _smali_files(work):
        text = read_text(path)
        rel = os.path.relpath(path, work)
        n = text.count('"%s"' % GSTATIC_WIND_BASE) + text.count('"%s"' % GSTATIC_STORMS_URL)
        if n:
            left[rel] = n
        base = len(re.findall(r'^[ \t]*const-string [vp]\d+, "%s"$' % re.escape(LIVE_WEATHER_BASE), text, re.M))
        if base:
            base_hits[rel] = base
        storm_hits += len(re.findall(r'^[ \t]*const-string [vp]\d+, "%s"$' % re.escape(LIVE_STORMS_URL), text, re.M))
    if left:
        raise PatchCountError("post:feeds:gstatic", 0, sum(left.values()), left)
    if sum(base_hits.values()) != wind:
        raise PatchCountError("post:feeds:wind", wind, sum(base_hits.values()), base_hits)
    if storm_hits != storms:
        raise PatchCountError("post:feeds:storms", storms, storm_hits)
    hour_bad = {}
    for rel in base_hits:
        text = read_text(os.path.join(work, rel))
        old = len(re.findall(WIND_HOUR_PATTERN, text, re.M))
        new = len(re.findall(WIND_HOUR_PATTERN.replace("0xa\\n", "0xb\\b[^\\n]*\\n", 1), text, re.M))
        if old or new != 1:
            hour_bad[rel] = old
    if hour_bad:
        raise PatchCountError("post:feeds:hour", 0, sum(hour_bad.values()), hour_bad)
    if (wind or storms) and not _has_internet_permission(work):
        raise PatchCountError("post:feeds:internet", 1, 0)
    return {}


def feeds_check(wind: int, storms: int) -> Callable:
    return lambda work: assert_live_feeds(work, wind, storms)


# ---- §A5.18 P4 Compass place search: Open-Meteo Geocoding instead of Google Places ----

PLACES_PKG = "Lcom/google/android/libraries/places/compat/"
PICKER = "Lcom/breel/wallpapers19/location/PlacePickerActivity;"
PICKER_ADAPTER = "Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter;"
PICKER_ROW = "Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder;"
PICKER_ROW_CLICK = (
    "Lcom/breel/wallpapers19/location/PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1;"
)
PICKER_WATCHER = "Lcom/breel/wallpapers19/location/PlacePickerActivity$1;"
WALLMAN_PLACE = "Lcom/breel/wallpapers19/location/WallmanPlace;"
WALLMAN_PLACE_SEARCH = "Lcom/breel/wallpapers19/location/WallmanPlaceSearch;"
PLACE_SEARCH_QUERY = (
    WALLMAN_PLACE_SEARCH + "->query(" + PICKER + "Ljava/lang/String;)V"
)
PLACE_SEARCH_ENDPOINT = "https://geocoding-api.open-meteo.com/v1/search"
PICKER_DIR = "smali_classes3/com/breel/wallpapers19/location/"
# Copied from scripts/port-apks/smali/ into the pack's last smali dir (§A5.18). Same
# package as the picker, so the helper can call its package-private adapter.
PLACE_SEARCH_SMALI = tuple(
    "com/breel/wallpapers19/location/" + name
    for name in (
        "WallmanPlace.smali",
        "WallmanPlaceSearch.smali",
        "WallmanPlaceSearch$Deliver.smali",
        "WallmanPlaceSearch$Fetch.smali",
        "WallmanPlaceSearch$Pending.smali",
    )
)
# The Places Task listeners the replaced methods created. Nothing references them after
# the patch, so they are deleted rather than left as dead Places-coupled code.
PLACES_DEAD_LISTENERS = (
    PICKER_DIR + "PlacePickerActivity$1$1.smali",
    PICKER_DIR + "PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1$1.smali",
)

_PLACES_INIT_PATTERN = (
    r"^[ \t]*invoke-static \{p0\}, " + re.escape(
        PLACES_PKG + "Places;->getGeoDataClient(Landroid/app/Activity;)" + PLACES_PKG
        + "GeoDataClient;") + r"\n"
    + _GAP + r"[ \t]*move-result-object (v\d+)\n"
    + _GAP + r"[ \t]*iput-object \1, p0, " + re.escape(
        PICKER + "->mGeoDataClient:" + PLACES_PKG + "GeoDataClient;") + r"\n"
)

_QUERY_BODY = f"""\
.method public afterTextChanged(Landroid/text/Editable;)V
    .locals 3
    .param p1, "s"    # Landroid/text/Editable;

    # wallman (PORTING_SPEC.md §A5.18): Open-Meteo geocoding instead of Places autocomplete.
    iget-object v0, p0, {PICKER_WATCHER}->val$searchClear:Landroid/view/ViewGroup;

    iget-object v1, p0, {PICKER_WATCHER}->val$searchEdit:Landroidx/appcompat/widget/AppCompatEditText;

    invoke-virtual {{v1}}, Landroidx/appcompat/widget/AppCompatEditText;->length()I

    move-result v1

    const/4 v2, 0x4

    if-lez v1, :cond_0

    const/4 v2, 0x0

    :cond_0
    invoke-virtual {{v0, v2}}, Landroid/view/ViewGroup;->setVisibility(I)V

    iget-object v0, p0, {PICKER_WATCHER}->this$0:{PICKER}

    invoke-virtual {{p1}}, Ljava/lang/Object;->toString()Ljava/lang/String;

    move-result-object v1

    invoke-static {{v0, v1}}, {PLACE_SEARCH_QUERY}

    return-void
.end method"""

_ROW_BODY = f"""\
.method public setPlace({WALLMAN_PLACE})V
    .locals 2
    .param p1, "place"    # {WALLMAN_PLACE}

    iput-object p1, p0, {PICKER_ROW}->mItem:{WALLMAN_PLACE}

    iget-object v0, p0, {PICKER_ROW}->mPrimaryText:Landroid/widget/TextView;

    iget-object v1, p1, {WALLMAN_PLACE}->name:Ljava/lang/String;

    invoke-virtual {{v0, v1}}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    iget-object v0, p0, {PICKER_ROW}->mSecondaryText:Landroid/widget/TextView;

    iget-object v1, p1, {WALLMAN_PLACE}->subtitle:Ljava/lang/String;

    invoke-virtual {{v0, v1}}, Landroid/widget/TextView;->setText(Ljava/lang/CharSequence;)V

    return-void
.end method"""

# Places did a second round trip here (getPlaceById); the geocoding result already has
# the coordinates, so the row hands its place straight to the original result path.
_CLICK_BODY = f"""\
.method public onClick(Landroid/view/View;)V
    .locals 2
    .param p1, "view"    # Landroid/view/View;

    iget-object v0, p0, {PICKER_ROW_CLICK}->this$2:{PICKER_ROW}

    iget-object v1, v0, {PICKER_ROW}->mItem:{WALLMAN_PLACE}

    if-eqz v1, :cond_0

    iget-object v0, v0, {PICKER_ROW}->this$1:{PICKER_ADAPTER}

    invoke-static {{v0, v1}}, {PICKER_ADAPTER}->access$300({PICKER_ADAPTER}{WALLMAN_PLACE})V

    iget-object v0, v0, {PICKER_ADAPTER}->this$0:{PICKER}

    invoke-virtual {{v0}}, {PICKER}->finish()V

    :cond_0
    return-void
.end method"""

_ACCESS_BODY = f"""\
.method static synthetic access$300({PICKER_ADAPTER}{WALLMAN_PLACE})V
    .locals 0

    invoke-direct {{p0, p1}}, {PICKER_ADAPTER}->sendLocationPickerResult({WALLMAN_PLACE})V

    return-void
.end method"""

# Same intent, same extras, same types and same order as the Places version: the
# settings broadcast that CompassSettingsProvider.setLocationFromIntent and
# CompassEngine read (`extra_name`, `extra_latitude`, `extra_longitude`) and the
# `extra_compass_location_picker_result` flag (false unless a place is present).
_RESULT_BODY = f"""\
.method private sendLocationPickerResult({WALLMAN_PLACE})V
    .locals 6
    .param p1, "place"    # {WALLMAN_PLACE}

    iget-object v0, p0, {PICKER_ADAPTER}->mContext:Landroid/content/Context;

    iget-object v1, p0, {PICKER_ADAPTER}->this$0:{PICKER}

    invoke-static {{v1}}, {PICKER}->access$400({PICKER})Ljava/lang/String;

    move-result-object v1

    invoke-static {{v1}}, Landroid/text/TextUtils;->isEmpty(Ljava/lang/CharSequence;)Z

    move-result v1

    if-eqz v1, :cond_0

    const-string v1, "com.breel.wallpapers19.action.LOCATION_PICKED"

    goto :goto_0

    :cond_0
    iget-object v1, p0, {PICKER_ADAPTER}->this$0:{PICKER}

    invoke-static {{v1}}, {PICKER}->access$400({PICKER})Ljava/lang/String;

    move-result-object v1

    :goto_0
    invoke-static {{v0, v1}}, Lcom/breel/wallpapers19/settings/broadcast/SettingsBroadcastReceiver;->createIntent(Landroid/content/Context;Ljava/lang/String;)Landroid/content/Intent;

    move-result-object v0

    const-string v1, "extra_compass_location_picker_result"

    const/4 v2, 0x0

    invoke-virtual {{v0, v1, v2}}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Z)Landroid/content/Intent;

    if-eqz p1, :cond_1

    iget-wide v2, p1, {WALLMAN_PLACE}->latitude:D

    const-string v4, "extra_latitude"

    invoke-virtual {{v0, v4, v2, v3}}, Landroid/content/Intent;->putExtra(Ljava/lang/String;D)Landroid/content/Intent;

    iget-wide v2, p1, {WALLMAN_PLACE}->longitude:D

    const-string v4, "extra_longitude"

    invoke-virtual {{v0, v4, v2, v3}}, Landroid/content/Intent;->putExtra(Ljava/lang/String;D)Landroid/content/Intent;

    iget-object v2, p1, {WALLMAN_PLACE}->name:Ljava/lang/String;

    const-string v3, "extra_name"

    invoke-virtual {{v0, v3, v2}}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Ljava/lang/CharSequence;)Landroid/content/Intent;

    const/4 v2, 0x1

    invoke-virtual {{v0, v1, v2}}, Landroid/content/Intent;->putExtra(Ljava/lang/String;Z)Landroid/content/Intent;

    :cond_1
    iget-object v1, p0, {PICKER_ADAPTER}->mContext:Landroid/content/Context;

    const/16 v2, 0x3e8

    invoke-static {{v1, v0, v2}}, Lcom/breel/wallpapers19/settings/broadcast/SettingsBroadcastReceiver;->createPendingIntent(Landroid/content/Context;Landroid/content/Intent;I)Landroid/app/PendingIntent;

    move-result-object v1

    :try_start_0
    invoke-virtual {{v1}}, Landroid/app/PendingIntent;->send()V
    :try_end_0
    .catch Landroid/app/PendingIntent$CanceledException; {{:try_start_0 .. :try_end_0}} :catch_0

    goto :goto_1

    :catch_0
    move-exception v2

    :goto_1
    return-void
.end method"""


def place_search_patches() -> list:
    """P4 picker: Places autocomplete + details -> WallmanPlaceSearch (§A5.18)."""
    adapter = PICKER_DIR + "PlacePickerActivity$PlaceAdapter.smali"
    row = PICKER_DIR + "PlacePickerActivity$PlaceAdapter$PlaceViewHolder.smali"
    prediction = PLACES_PKG + "AutocompletePrediction;"
    buffer = PLACES_PKG + "PlaceBufferResponse;"
    return [
        RegexPatch(
            "places_init", PICKER_DIR + "PlacePickerActivity.smali", _PLACES_INIT_PATTERN,
            "    # wallman (PORTING_SPEC.md §A5.18): the Places SDK is never initialised;"
            " mGeoDataClient stays null.\n",
            flags=re.M,
        ),
        MethodReplace(
            "places_query", PICKER_DIR + "PlacePickerActivity$1.smali",
            "public afterTextChanged(Landroid/text/Editable;)V", _QUERY_BODY,
        ),
        ExactLine(
            "places_item", row, f".field mItem:{prediction}", f".field mItem:{WALLMAN_PLACE}",
        ),
        MethodReplace("places_row", row, f"public setPlace({prediction})V", _ROW_BODY),
        ExactLine(
            "places_bind", adapter, f"check-cast v2, {prediction}",
            f"check-cast v2, {WALLMAN_PLACE}",
        ),
        ExactLine(
            "places_bind", adapter,
            f"invoke-virtual {{v1, v2}}, {PICKER_ROW}->setPlace({prediction})V",
            f"invoke-virtual {{v1, v2}}, {PICKER_ROW}->setPlace({WALLMAN_PLACE})V",
        ),
        MethodReplace(
            "places_click", PICKER_DIR + "PlacePickerActivity$PlaceAdapter$PlaceViewHolder$1.smali",
            "public onClick(Landroid/view/View;)V", _CLICK_BODY,
        ),
        MethodReplace(
            "places_access", adapter,
            f"static synthetic access$300({PICKER_ADAPTER}{buffer})V", _ACCESS_BODY,
        ),
        MethodReplace(
            "places_result", adapter, f"private sendLocationPickerResult({buffer})V",
            _RESULT_BODY,
        ),
    ]


_SDK_OWNERS = r"L(?:com/google/android/libraries/places|com/google/android/gms/tasks)/[^;\s]*;"
_SDK_MEMBER_RE = re.compile(_SDK_OWNERS + "->")
_SDK_TYPE_OP_RE = re.compile(
    r"^[ \t]*(?:check-cast|new-instance|instance-of|const-class|new-array) [vp]\d+, (?:\[)*"
    + _SDK_OWNERS, re.M,
)
PICKER_PATH_GLOBS = (
    "smali*/com/breel/wallpapers19/location/PlacePicker*.smali",
    "smali*/com/breel/wallpapers19/compass/wallpaper/settings/CompassSettingsProvider.smali",
)
_RESULT_EXTRAS = (
    "extra_compass_location_picker_result", "extra_latitude", "extra_longitude", "extra_name",
)


def assert_places_offline(work: str) -> dict:
    """Nothing on the P4 picker path touches the Places SDK or a Places Task; the
    search field calls WallmanPlaceSearch.query exactly once; the helper uses HTTPS,
    timeouts and no logging; selection still sends the four original extras."""
    files = []
    for pattern in PICKER_PATH_GLOBS:
        files.extend(iter_files(work, pattern))
    if len(files) < 2:
        raise PatchCountError("post:places:files", 2, len(files))
    sdk = {}
    for path in files:
        text = read_text(path)
        n = len(_SDK_MEMBER_RE.findall(text)) + len(_SDK_TYPE_OP_RE.findall(text))
        if n:
            sdk[os.path.relpath(path, work)] = n
    if sdk:
        raise PatchCountError("post:places:sdk", 0, sum(sdk.values()), sdk)

    dead_names = [os.path.basename(p)[: -len(".smali")] for p in PLACES_DEAD_LISTENERS]
    query_sites = {}
    stray = {}
    for path in _smali_files(work):
        text = read_text(path)
        rel = os.path.relpath(path, work)
        if os.path.basename(path).startswith("WallmanPlace"):
            continue
        n = text.count(PLACE_SEARCH_QUERY)
        if n:
            query_sites[rel] = n
        bad = text.count(PICKER + "->access$000(") + sum(
            text.count("location/%s;" % name) for name in dead_names
        )
        if bad:
            stray[rel] = bad
    if stray:
        raise PatchCountError("post:places:dead_refs", 0, sum(stray.values()), stray)
    if list(query_sites.values()) != [1] or not next(iter(query_sites)).endswith(
        "PlacePickerActivity$1.smali"
    ):
        raise PatchCountError("post:places:query", 1, sum(query_sites.values()), query_sites)
    for rel in PLACES_DEAD_LISTENERS:
        if os.path.exists(os.path.join(work, rel)):
            raise PatchCountError("post:places:dead_listener", 0, 1, {rel: 1})

    helpers = iter_files(work, "smali*/com/breel/wallpapers19/location/WallmanPlace*.smali")
    if len(helpers) != len(PLACE_SEARCH_SMALI):
        raise PatchCountError("post:places:helper", len(PLACE_SEARCH_SMALI), len(helpers))
    helper_text = {os.path.basename(p): read_text(p) for p in helpers}
    search = helper_text.get("WallmanPlaceSearch.smali", "")
    problems = []
    if len(re.findall(r'^[ \t]*const-string [vp]\d+, "%s\?name="$' % re.escape(PLACE_SEARCH_ENDPOINT), search, re.M)) != 1:
        problems.append("endpoint")
    for call in ("setConnectTimeout(I)V", "setReadTimeout(I)V"):
        if search.count("Ljava/net/HttpURLConnection;->" + call) != 1:
            problems.append(call)
    if "Landroid/os/Handler;->post(" not in "".join(helper_text.values()):
        problems.append("main-thread delivery")
    if any("Landroid/util/Log;" in t or "printStackTrace" in t for t in helper_text.values()):
        problems.append("logging")
    if problems:
        raise PatchCountError("post:places:helper:" + ",".join(problems), 0, len(problems))

    adapter = read_text(os.path.join(work, PICKER_DIR + "PlacePickerActivity$PlaceAdapter.smali"))
    lines = adapter.split("\n")
    starts, span = _method_span(lines, "private sendLocationPickerResult(%s)V" % WALLMAN_PLACE)
    if span is None:
        raise PatchCountError("post:places:result", 1, len(starts))
    body = "\n".join(lines[span[0] : span[1]])
    missing = [x for x in _RESULT_EXTRAS if '"%s"' % x not in body]
    if missing:
        raise PatchCountError("post:places:result:" + ",".join(missing), 0, len(missing))
    if not _has_internet_permission(work):
        raise PatchCountError("post:places:internet", 1, 0)
    return {}


def places_check() -> Callable:
    return assert_places_offline


# --------------------------------------------------------------------------------------
# External tools
# --------------------------------------------------------------------------------------


def tool_env(java_home: str = JAVA_HOME_17, extra: dict | None = None) -> dict:
    env = dict(os.environ)
    if java_home and os.path.isdir(java_home):
        env["JAVA_HOME"] = java_home
        env["PATH"] = os.path.join(java_home, "bin") + os.pathsep + env.get("PATH", "")
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


def run_tool(cmd, log, *, env=None, what=None, timeout=None):
    label = what or os.path.basename(str(cmd[0]))
    started = time.monotonic()
    try:
        proc = subprocess.run(
            cmd, capture_output=True, text=True, env=env, timeout=timeout
        )
    except OSError as exc:
        raise ToolError(label, -1, str(exc))
    duration = time.monotonic() - started
    log(f"{label}: exit {proc.returncode} in {duration:.1f}s")
    if proc.returncode != 0:
        tail = "\n".join((proc.stderr or proc.stdout or "").strip().splitlines()[-20:])
        raise ToolError(label, proc.returncode, tail)
    return proc.stdout, proc.stderr


def decode(apktool: str, base_apk: str, work: str, log) -> None:
    if os.path.isdir(work):
        shutil.rmtree(work)
    os.makedirs(os.path.dirname(work), exist_ok=True)
    run_tool(
        [apktool, "d", "-f", "-o", work, base_apk],
        log,
        env=tool_env(),
        what="apktool d",
    )


def delete_paths(work: str, paths: Sequence[str]) -> None:
    for rel in paths:
        path = os.path.join(work, rel)
        if not os.path.exists(path):
            raise FileNotFoundError(f"delete_paths: missing {rel}")
        if os.path.isdir(path):
            shutil.rmtree(path)
        else:
            os.remove(path)


VIDEO_STEP = "A5.13 reencode"
PROBE_STEP = "A5.13 probe"


def h264_level_idc(level: str) -> int:
    """"5.2" -> 52, the `level` value ffprobe reports for an H.264 stream."""
    return int(round(float(level) * 10))


# ITU-T H.264 Table A-1 (level 1b omitted):
# (level, MaxFS macroblocks per frame, MaxMBPS macroblocks per second).
H264_LEVEL_LIMITS = (
    ("1", 99, 1485),
    ("1.1", 396, 3000),
    ("1.2", 396, 6000),
    ("1.3", 396, 11880),
    ("2", 396, 11880),
    ("2.1", 792, 19800),
    ("2.2", 1620, 20250),
    ("3", 1620, 40500),
    ("3.1", 3600, 108000),
    ("3.2", 5120, 216000),
    ("4", 8192, 245760),
    ("4.1", 8192, 245760),
    ("4.2", 8704, 522240),
    ("5", 22080, 589824),
    ("5.1", 36864, 983040),
    ("5.2", 36864, 2073600),
    ("6", 139264, 4177920),
    ("6.1", 139264, 8355840),
    ("6.2", 139264, 16711680),
)


def min_h264_level(width: int, height: int, fps: int) -> str:
    """Smallest Table A-1 level admitting the frame size and macroblock rate."""
    mbs = -(-width // 16) * -(-height // 16)
    for level, max_fs, max_mbps in H264_LEVEL_LIMITS:
        if mbs <= max_fs and mbs * fps <= max_mbps:
            return level
    raise ValueError(f"{width}x{height}@{fps} exceeds level 6.2")


def probe_video(ffprobe: str, path: str, log) -> dict:
    """ffprobe `path` (decoding every frame) and return {"streams": [...], "video": {...}}.

    `-count_frames` makes ffprobe decode the stream, so `nb_read_frames` is the
    number of frames that really decode, next to the container's `nb_frames`.
    Only stream metadata is read, and nothing about it is logged (§0.1).
    """
    label = os.path.basename(path)
    if not os.path.isfile(path):
        raise VerifyError(PROBE_STEP, label, "missing")
    stdout, _ = run_tool(
        [ffprobe, "-v", "error", "-count_frames", "-show_streams", "-of", "json", path],
        log,
        what="ffprobe",
    )
    try:
        payload = json.loads(stdout or "{}")
    except ValueError as exc:
        raise VerifyError(PROBE_STEP, label, "unparsable ffprobe output") from exc
    streams = list(payload.get("streams") or [])
    video = [s for s in streams if s.get("codec_type") == "video"]
    if len(video) != 1:
        raise VerifyError(PROBE_STEP, label, f"{len(video)} video streams")
    return {"streams": streams, "video": video[0]}


def _int_field(stream: dict, key: str):
    try:
        return int(stream[key])
    except (KeyError, TypeError, ValueError):
        return None


def video_problems(v: VideoReencode, probe: dict, *, output: bool) -> list:
    """Every way `probe` differs from what §A5.13 requires; [] when it conforms.

    Source and output: one H.264 video stream of v.width x v.height, constant
    v.fps (`r_frame_rate` and `avg_frame_rate` both `<fps>/1`) and exactly
    v.frames frames, by container count and by decoded count. Output also: no
    other stream (audio, subtitle, data), profile v.profile, level v.level and
    yuv420p.
    """
    stream = probe["video"]
    problems = []
    if output and len(probe["streams"]) != 1:
        problems.append(f"{len(probe['streams'])} output streams")
    if stream.get("codec_name") != "h264":
        problems.append(f"codec {stream.get('codec_name')}")
    size = (_int_field(stream, "width"), _int_field(stream, "height"))
    if size != (v.width, v.height):
        problems.append(f"size {size[0]}x{size[1]} != {v.width}x{v.height}")
    rate = f"{v.fps}/1"
    if stream.get("r_frame_rate") != rate or stream.get("avg_frame_rate") != rate:
        problems.append(
            f"rate {stream.get('r_frame_rate')}/{stream.get('avg_frame_rate')} != {rate}"
        )
    frames = (_int_field(stream, "nb_frames"), _int_field(stream, "nb_read_frames"))
    if frames != (v.frames, v.frames):
        problems.append(f"frames {frames[0]}/{frames[1]} != {v.frames}")
    if output:
        if str(stream.get("profile", "")).lower() != v.profile.lower():
            problems.append(f"profile {stream.get('profile')}")
        if _int_field(stream, "level") != h264_level_idc(v.level):
            problems.append(f"level {stream.get('level')}")
        if stream.get("pix_fmt") != "yuv420p":
            problems.append(f"pix_fmt {stream.get('pix_fmt')}")
    return problems


def mp4_top_level_boxes(path: str) -> list:
    """Top-level ISO-BMFF box types in file order. Raises ValueError if malformed."""
    boxes = []
    size = os.path.getsize(path)
    with open(path, "rb") as fh:
        pos = 0
        while pos < size:
            fh.seek(pos)
            header = fh.read(8)
            if len(header) != 8:
                raise ValueError("truncated box header")
            length, kind = struct.unpack(">I4s", header)
            if length == 1:
                large = fh.read(8)
                if len(large) != 8:
                    raise ValueError("truncated largesize")
                length = struct.unpack(">Q", large)[0]
            elif length == 0:
                length = size - pos
            if length < 8 or pos + length > size:
                raise ValueError("bad box length")
            boxes.append(kind.decode("latin-1"))
            pos += length
    return boxes


def moov_first(path: str) -> bool:
    """`-movflags +faststart` held: the `moov` index precedes the `mdat` payload."""
    try:
        boxes = mp4_top_level_boxes(path)
    except ValueError:
        return False
    return "moov" in boxes and "mdat" in boxes and boxes.index("moov") < boxes.index("mdat")


def ffmpeg_argv(ffmpeg: str, v: VideoReencode, src: str, dst: str) -> list:
    """The exact §A5.13 command. Every option that affects the bytes is explicit."""
    return [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        src,
        "-map",
        "0:v:0",
        "-an",
        "-sn",
        "-dn",
        "-map_metadata",
        "-1",
        "-fflags",
        "+bitexact",
        "-flags:v",
        "+bitexact",
        "-c:v",
        "libx264",
        "-preset",
        v.preset,
        "-threads",
        str(v.threads),
        "-profile:v",
        v.profile,
        "-level:v",
        v.level,
        "-pix_fmt",
        "yuv420p",
        "-crf",
        str(v.crf),
        "-maxrate",
        v.maxrate,
        "-bufsize",
        v.bufsize,
        "-movflags",
        "+faststart",
        dst,
    ]


def reencode_videos(
    work: str,
    videos: Sequence[VideoReencode],
    tools: dict,
    log,
    check_only: bool = False,
) -> dict:
    """Deterministic H.264 re-encode of every `videos` entry, in place (§A5.13).

    The source must pass `video_problems(output=False)`; the output must pass
    `video_problems(output=True)`, keep `moov` before `mdat`, and be strictly
    smaller than the source. Any failure raises VerifyError and leaves the source
    untouched. Returns {v.id: 1} so the counts join `PackConfig.expect`. With
    `check_only` the source is still probed and counted but nothing is transcoded.
    """
    ids = [v.id for v in videos]
    paths = [v.path for v in videos]
    if len(set(ids)) != len(ids) or len(set(paths)) != len(paths):
        raise ValueError("reencode: duplicate video id or path")
    for v in videos:
        # A lower level mislabels the stream; a higher one asks more of the decoder.
        needed = min_h264_level(v.width, v.height, v.fps)
        if v.level != needed:
            raise ValueError(f"reencode {v.id}: level {v.level}, stream needs {needed}")
    counts: dict = {}
    for v in videos:
        src = os.path.join(work, v.path)
        problems = video_problems(v, probe_video(tools["ffprobe"], src, log), output=False)
        if problems:
            raise VerifyError(VIDEO_STEP, v.id, "source " + "; ".join(problems))
        counts[v.id] = 1
        if check_only:
            log(f"reencode {v.id}: check-only, {v.frames} frames")
            continue

        src_size = os.path.getsize(src)
        tmp = src + ".reencode.mp4"
        try:
            run_tool(ffmpeg_argv(tools["ffmpeg"], v, src, tmp), log, what="ffmpeg reencode")
            problems = video_problems(v, probe_video(tools["ffprobe"], tmp, log), output=True)
            if not moov_first(tmp):
                problems.append("moov not before mdat")
            new_size = os.path.getsize(tmp)
            if new_size >= src_size:
                problems.append(f"no smaller: {new_size} >= {src_size}")
            if problems:
                raise VerifyError(VIDEO_STEP, v.id, "; ".join(problems))
            os.replace(tmp, src)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
        log(
            f"reencode {v.id}: {src_size} -> {new_size} bytes, {v.frames} frames, "
            f"sha256={file_sha256(src)[:12]}"
        )
    return counts


def zip_entry_digests(work: str, paths: Sequence[str]) -> dict:
    """{path: (size, crc32)} of work-tree files, to match against APK zip entries."""
    out = {}
    for rel in paths:
        crc = 0
        with open(os.path.join(work, rel), "rb") as fh:
            for block in iter(lambda: fh.read(1024 * 1024), b""):
                crc = zlib.crc32(block, crc)
        out[rel] = (os.path.getsize(os.path.join(work, rel)), crc & 0xFFFFFFFF)
    return out


def build(apktool: str, work: str, out_apk: str, log) -> None:
    parent = os.path.dirname(out_apk)
    if parent:
        os.makedirs(parent, exist_ok=True)
    if os.path.exists(out_apk):
        os.remove(out_apk)
    run_tool(
        [apktool, "b", "-f", "-o", out_apk, work],
        log,
        env=tool_env(),
        what="apktool b",
    )
    if not os.path.isfile(out_apk):
        raise ToolError("apktool b", 0, "no output APK")


def strip_meta_inf(apk: str, log) -> int:
    with zipfile.ZipFile(apk) as zf:
        infos = zf.infolist()
        meta = [info for info in infos if info.filename.startswith("META-INF/")]
        if not meta:
            log("strip META-INF: none present")
            return 0
        tmp = apk + ".strip"
        with zipfile.ZipFile(tmp, "w") as dst:
            for info in infos:
                if info.filename.startswith("META-INF/"):
                    continue
                dst.writestr(info, zf.read(info.filename))
    os.replace(tmp, apk)
    log(f"strip META-INF: removed {len(meta)} entries")
    return len(meta)


def align(zipalign: str, unsigned: str, aligned: str, log) -> None:
    if os.path.exists(aligned):
        os.remove(aligned)
    run_tool(
        [zipalign, "-P", "16", "-f", "-v", "4", unsigned, aligned],
        log,
        what="zipalign",
    )


def load_keystore_env(path: str) -> dict:
    if not os.path.isfile(path):
        raise FileNotFoundError(f"keystore env not found: {path}")
    env = {}
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, sep, value = line.partition("=")
            if not sep:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
                value = value[1:-1]
            env[key.strip()] = value
    for required in ("KEYSTORE_PATH", "KEYSTORE_ALIAS", "KEYSTORE_PASS", "KEY_PASS"):
        if required not in env:
            raise KeyError(f"keystore env missing {required}")
    return env


def sign(apksigner: str, aligned: str, out_apk: str, ks_env: dict, log) -> None:
    parent = os.path.dirname(out_apk)
    if parent:
        os.makedirs(parent, exist_ok=True)
    for stale in (out_apk, out_apk + ".idsig"):
        if os.path.exists(stale):
            os.remove(stale)
    cmd = [
        apksigner,
        "sign",
        "--ks",
        ks_env["KEYSTORE_PATH"],
        "--ks-key-alias",
        ks_env["KEYSTORE_ALIAS"],
        "--ks-pass",
        "env:KEYSTORE_PASS",
        "--key-pass",
        "env:KEY_PASS",
        "--v1-signing-enabled",
        "true",
        "--v2-signing-enabled",
        "true",
        "--v3-signing-enabled",
        "true",
        "--out",
        out_apk,
        aligned,
    ]
    run_tool(cmd, log, env=tool_env(extra=ks_env), what="apksigner sign")
    idsig = out_apk + ".idsig"
    if os.path.exists(idsig):
        os.remove(idsig)
    if not os.path.isfile(out_apk):
        raise ToolError("apksigner sign", 0, "no output APK")


# --------------------------------------------------------------------------------------
# Verification (§A2 steps 1-9)
# --------------------------------------------------------------------------------------


def _parse_badging(text: str) -> dict:
    info = {}
    match = re.search(
        r"package: name='([^']+)' versionCode='([0-9]+)'(?: versionName='([^']*)')?",
        text,
    )
    if match:
        info["package"] = match.group(1)
        info["versionCode"] = int(match.group(2))
        info["versionName"] = match.group(3)
    match = re.search(r"^(?:min)?[sS]dkVersion:'([0-9]+)'", text, re.M)
    if match:
        info["minSdk"] = int(match.group(1))
    match = re.search(r"^targetSdkVersion:'([0-9]+)'", text, re.M)
    if match:
        info["targetSdk"] = int(match.group(1))
    info["permissions"] = re.findall(r"^uses-permission: name='([^']+)'", text, re.M)
    return info


def _parse_xmltree(text: str) -> dict:
    root = {"name": "", "attrs": {}, "children": [], "depth": -1}
    stack = [root]
    for line in text.splitlines():
        elem = re.match(r"^(\s*)E: (\S+)", line)
        if elem:
            depth = len(elem.group(1)) // 2
            node = {
                "name": elem.group(2),
                "attrs": {},
                "children": [],
                "depth": depth,
            }
            while stack and stack[-1]["depth"] >= depth:
                stack.pop()
            stack[-1]["children"].append(node)
            stack.append(node)
            continue
        attr = re.match(r"^(\s*)A: (.+)$", line)
        if not attr:
            continue
        depth = len(attr.group(1)) // 2
        body = attr.group(2)
        match = re.match(r"^(?:.*:)?([A-Za-z0-9_]+)(?:\(0x[0-9a-fA-F]+\))?=(.*)$", body)
        if not match:
            continue
        name, value = match.group(1), match.group(2)
        value = re.sub(r"\s*\(Raw:.*\)$", "", value)
        if len(value) >= 2 and value[0] == '"' and value[-1] == '"':
            value = value[1:-1]
        while stack and stack[-1]["depth"] >= depth:
            stack.pop()
        if stack:
            stack[-1]["attrs"][name] = value
    return root


def _walk(node: dict):
    yield node
    for child in node["children"]:
        yield from _walk(child)


def _zip_names(apk: str) -> list:
    with zipfile.ZipFile(apk) as zf:
        return zf.namelist()


def verify(
    *,
    pack: str,
    apk: str,
    tools: dict,
    cfg: PackConfig,
    expected_min_sdk,
    has_native_libs: bool,
    removed_permissions: Sequence[str],
    require_coarse: bool,
    log,
    ks_env: dict | None,
    signed: bool,
    video_entries: dict | None = None,
) -> dict:
    """Run PORTING_SPEC.md §A2 verification steps 1-9. Raises VerifyError.

    `video_entries` is {path: (size, crc32)} of each re-encoded work-tree video
    (`zip_entry_digests`); step 9 requires one for every `cfg.videos` entry. The
    returned badging dict carries `signer_sha256` when `signed`.
    """
    # 1. zipalign -c
    stdout, _ = run_tool(
        [tools["zipalign"], "-c", "-P", "16", "-v", "4", apk],
        log,
        what="zipalign -c",
    )
    if "Verification successful" not in stdout:
        raise VerifyError("1 zipalign -c", pack, "no 'Verification successful'")

    # 2-4. signature schemes, v1 entry, signer certificate
    if signed:
        if ks_env is None:
            raise VerifyError("2 apksigner", pack, "keystore env not loaded")
        stdout, _ = run_tool(
            [tools["apksigner"], "verify", "--min-sdk-version", "24", "-v", apk],
            log,
            what="apksigner verify",
        )
        for scheme in ("v2", "v3"):
            if not re.search(
                r"Verified using %s scheme[^\n]*: true" % scheme, stdout
            ):
                raise VerifyError(f"2 apksigner {scheme}", pack)
        if not any(
            re.fullmatch(r"META-INF/[^/]+\.SF", name) for name in _zip_names(apk)
        ):
            raise VerifyError("3 v1 .SF", pack, "no META-INF/*.SF entry")
        certs, _ = run_tool(
            [tools["apksigner"], "verify", "--print-certs", apk],
            log,
            what="apksigner print-certs",
        )
        signed_digest = _first_sha256(certs, r"certificate SHA-256 digest:\s*([0-9A-Fa-f:]+)")
        keytool = os.path.join(JAVA_HOME_17, "bin", "keytool")
        if not os.path.isfile(keytool):
            keytool = shutil.which("keytool") or "keytool"
        keystore_out, _ = run_tool(
            [
                keytool,
                "-list",
                "-v",
                "-keystore",
                ks_env["KEYSTORE_PATH"],
                "-alias",
                ks_env["KEYSTORE_ALIAS"],
                "-storepass:env",
                "KEYSTORE_PASS",
            ],
            log,
            env=tool_env(extra=ks_env),
            what="keytool -list",
        )
        keystore_digest = _first_sha256(keystore_out, r"SHA256:\s*([0-9A-Fa-f:]+)")
        if not signed_digest or signed_digest != keystore_digest:
            raise VerifyError("4 signer certificate", pack, "SHA-256 mismatch")
    else:
        signed_digest = None

    # 5. badging
    badging, _ = run_tool(
        [tools["aapt2"], "dump", "badging", apk], log, what="aapt2 dump badging"
    )
    info = _parse_badging(badging)
    if info.get("package") != cfg.package:
        raise VerifyError("5 package", pack, f"{info.get('package')!r} != {cfg.package!r}")
    if info.get("versionCode") != cfg.version_code:
        raise VerifyError(
            "5 versionCode", pack, f"{info.get('versionCode')} != {cfg.version_code}"
        )
    if info.get("targetSdk") != TARGET_SDK:
        raise VerifyError("5 targetSdk", pack, str(info.get("targetSdk")))
    if cfg.min_sdk is not None and info.get("minSdk") != int(cfg.min_sdk):
        raise VerifyError("5 minSdk", pack, str(info.get("minSdk")))
    if expected_min_sdk is not None and info.get("minSdk") != int(expected_min_sdk):
        raise VerifyError(
            "5 minSdk", pack, f"{info.get('minSdk')} != {expected_min_sdk}"
        )
    for permission in removed_permissions:
        if permission in info.get("permissions", []):
            raise VerifyError("5 removed permission", pack, permission)
    if require_coarse and "android.permission.ACCESS_COARSE_LOCATION" not in info.get(
        "permissions", []
    ):
        raise VerifyError("5 coarse permission", pack, "missing")

    # 6. manifest attributes via aapt2 xmltree
    tree_text, _ = run_tool(
        [
            tools["aapt2"],
            "dump",
            "xmltree",
            "--file",
            "AndroidManifest.xml",
            apk,
        ],
        log,
        what="aapt2 dump xmltree",
    )
    tree = _parse_xmltree(tree_text)
    nodes = list(_walk(tree))
    for node in nodes:
        if node["name"] not in ("service", "activity", "activity-alias", "receiver"):
            continue
        if any(child["name"] == "intent-filter" for child in node["children"]):
            if "exported" not in node["attrs"]:
                raise VerifyError(
                    "6 exported", pack, node["attrs"].get("name", "?")
                )
    app = next((node for node in nodes if node["name"] == "application"), None)
    if app is None:
        raise VerifyError("6 application", pack, "missing")
    if app["attrs"].get("enableOnBackInvokedCallback") != "false":
        raise VerifyError("6 predictive back", pack)
    if has_native_libs and app["attrs"].get("extractNativeLibs") != "true":
        raise VerifyError("6 extractNativeLibs", pack)

    # 7. helper class in the dex exactly when the pack injects it (PFOLD: never)
    in_dex = False
    with zipfile.ZipFile(apk) as zf:
        for name in zf.namelist():
            if re.fullmatch(r"classes[0-9]*\.dex", name) and HELPER_CLASS.encode() in zf.read(name):
                in_dex = True
                break
    if in_dex != bool(cfg.inject_helper):
        raise VerifyError(
            "7 helper dex", pack, "WallmanCompat " + ("missing" if cfg.inject_helper else "present")
        )

    # 8. deleted paths absent
    names = _zip_names(apk)
    for rel in cfg.delete_paths:
        prefix = rel.rstrip("/") + "/"
        if rel in names or any(name.startswith(prefix) for name in names):
            raise VerifyError("8 deleted path", pack, rel)

    # 9. every re-encoded video is in the APK byte-for-byte and stored, not deflated:
    # PFOLD opens it with AssetManager.openFd, which refuses a compressed asset (§A5.13)
    if cfg.videos:
        entries = video_entries or {}
        with zipfile.ZipFile(apk) as zf:
            for video in cfg.videos:
                try:
                    zinfo = zf.getinfo(video.path)
                except KeyError:
                    raise VerifyError("9 stored video", pack, f"{video.path} missing") from None
                if zinfo.compress_type != zipfile.ZIP_STORED:
                    raise VerifyError("9 stored video", pack, f"{video.path} compressed")
                if video.path not in entries:
                    raise VerifyError("9 stored video", pack, f"{video.path} no reference digest")
                if (zinfo.file_size, zinfo.CRC) != entries[video.path]:
                    raise VerifyError("9 stored video", pack, f"{video.path} not the re-encode")

    if signed_digest is not None:
        info["signer_sha256"] = signed_digest
    return info


def _first_sha256(text: str, pattern: str):
    match = re.search(pattern, text)
    if not match:
        return None
    return re.sub(r"[^0-9a-fA-F]", "", match.group(1)).lower()


# --------------------------------------------------------------------------------------
# hashing / manifest.json
# --------------------------------------------------------------------------------------


def file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_manifest_json(path: str, payload: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2, sort_keys=True)
        fh.write("\n")


def is_full_run(built_names: Sequence[str]) -> bool:
    """True only when this run rebuilt every pack in CATALOGUE_PACKS."""
    return set(CATALOGUE_PACKS) <= set(built_names)


def merge_manifest_json(path: str, entry: dict, meta: dict, full_run: bool) -> dict:
    if not full_run and os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as fh:
            payload = json.load(fh)
        payload.setdefault("packs", {})
    else:
        payload = {"packs": {}}
    payload.update(meta)
    payload["packs"].update(entry)
    write_manifest_json(path, payload)
    return payload


# --------------------------------------------------------------------------------------
# CLI plumbing shared by port_all.py and the group scripts
# --------------------------------------------------------------------------------------


@dataclass
class Options:
    apks_root: str = DEFAULT_APKS_ROOT
    keystore_env: str = DEFAULT_KEYSTORE_ENV
    build_tools: str = DEFAULT_BUILD_TOOLS
    apktool: str = DEFAULT_APKTOOL
    ffmpeg: str = DEFAULT_FFMPEG  # ffprobe is taken from the same directory
    keep_work: bool = False
    no_sign: bool = False
    check_only: bool = False


def resolve_build_tools(spec: str) -> str:
    if os.path.isabs(spec) or os.sep in spec:
        return spec
    sdk = os.environ.get("ANDROID_HOME") or os.path.expanduser(
        "~/Library/Android/sdk"
    )
    return os.path.join(sdk, "build-tools", spec)


def resolve_tools(opts: Options, need_ffmpeg: bool = False) -> dict:
    bt = opts.build_tools
    tools = {
        "zipalign": os.path.join(bt, "zipalign"),
        "apksigner": os.path.join(bt, "apksigner"),
        "aapt2": os.path.join(bt, "aapt2"),
    }
    for name, path in tools.items():
        if not os.path.isfile(path):
            raise FileNotFoundError(f"build tool not found: {name} at {path}")
    apktool = opts.apktool
    if not os.path.isfile(apktool):
        apktool = shutil.which("apktool") or apktool
    if not os.path.isfile(apktool):
        raise FileNotFoundError(f"apktool not found: {apktool}")
    tools["apktool"] = apktool
    if need_ffmpeg:
        # ffprobe must come from the same install as ffmpeg: a pair from two
        # installs could disagree on the very fields §A5.13 asserts.
        ffmpeg = opts.ffmpeg
        if not os.path.isfile(ffmpeg):
            ffmpeg = shutil.which("ffmpeg") or ffmpeg
        if not os.path.isfile(ffmpeg):
            raise FileNotFoundError(f"ffmpeg not found: {ffmpeg}")
        probe = os.path.join(os.path.dirname(ffmpeg), "ffprobe")
        if not os.path.isfile(probe):
            raise FileNotFoundError(f"ffprobe not found next to ffmpeg: {probe}")
        tools["ffmpeg"] = ffmpeg
        tools["ffprobe"] = probe
    return tools


def apktool_version(apktool: str) -> str:
    proc = subprocess.run(
        [apktool, "--version"], capture_output=True, text=True, env=tool_env()
    )
    if proc.returncode != 0:
        return "unknown"
    return proc.stdout.strip().splitlines()[-1].strip()


def make_logger(path: str):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fh = open(path, "w", encoding="utf-8")

    def log(message: str) -> None:
        fh.write("%s %s\n" % (datetime.now(timezone.utc).isoformat(), message))
        fh.flush()

    log.close = fh.close  # type: ignore[attr-defined]
    return log


def staging_dir(apks_root: str) -> str:
    """Verified APKs wait here until every selected pack has passed (run_cli)."""
    return os.path.join(apks_root, "work", ".staged")


def output_dir(apks_root: str, no_sign: bool) -> str:
    """ported/ for signed builds; ported-unsigned/ for --no-sign, never ported/ (§A8.1)."""
    return os.path.join(apks_root, "ported-unsigned" if no_sign else "ported")


def process_pack(cfg: PackConfig, opts: Options, tools: dict, ks_env) -> dict:
    """Decode, patch, build, sign (unless --no-sign) and verify one pack.

    The verified APK is left at result["staged"] inside staging_dir(); this
    function never writes ported/ or ported-unsigned/. run_cli publishes the
    staged files only once every selected pack has passed.
    """
    log_path = os.path.join(opts.apks_root, "logs", "port", cfg.name + ".log")
    log = make_logger(log_path)
    scratch = os.path.join(opts.apks_root, "work")
    work = os.path.join(scratch, cfg.name)
    base_apk = cfg.base_apk
    if not os.path.isabs(base_apk):
        base_apk = os.path.join(opts.apks_root, base_apk)
    if not os.path.isfile(base_apk):
        raise FileNotFoundError(f"{cfg.name}: base APK missing: {base_apk}")

    started = time.monotonic()
    log(f"{cfg.name}: start")
    result = {
        "name": cfg.name,
        "file": cfg.out_name,
        "package": cfg.package,
        "versionCode": cfg.version_code,
        "targetSdk": TARGET_SDK,
        "metrics": {},
    }
    try:
        decode(tools["apktool"], base_apk, work, log)
        if cfg.delete_paths:
            delete_paths(work, cfg.delete_paths)
            log(f"deleted paths: {len(cfg.delete_paths)}")

        metrics = {}
        _merge(metrics, apply_manifest(work, cfg.manifest))
        _merge(metrics, apply_smali(work, cfg.smali))
        _merge(metrics, apply_res(work, cfg.res, cfg.res_write))
        if cfg.videos:
            # Before build, so the smaller H.264 lands inside the APK. Under
            # --check-only this still probes the sources and counts them.
            _merge(
                metrics,
                reencode_videos(work, cfg.videos, tools, log, check_only=opts.check_only),
            )
        if cfg.inject_helper:
            inject_helper(work)
            log("injected WallmanCompat")
        if cfg.extra_smali:
            _merge(metrics, inject_extra_smali(work, cfg.extra_smali))
            log(f"injected extra classes: {len(cfg.extra_smali)}")
        min_sdk, new_name = set_sdk_and_version(work, cfg.min_sdk, cfg.version_code)
        result["minSdk"] = min_sdk
        result["versionName"] = new_name
        log(f"sdk/version: minSdk={min_sdk} targetSdk={TARGET_SDK} versionCode={cfg.version_code}")

        # Post-patch invariants (§A8.2 step 12)
        assert_pending_intents_clean(work)
        assert_sysprop_clean(work)
        assert_netinfo_guarded(work, cfg.expect.get("netinfo", 0))
        if cfg.name in LIBGDX_PACKS:
            assert_kill_removed(work)
            assert_pedantic_off(work)
            _merge(metrics, assert_egl_preserved(work))
        if cfg.name == "PFOLD":
            assert_pfold_advance(work)
        if cfg.inject_helper:
            assert_frame_rate_capped(work, cfg.expect.get("framerate", 0))
        else:
            assert_no_helper_refs(work)
        for check in cfg.checks:
            _merge(metrics, check(work))

        # Every metric is declared, and every declared metric matches.
        undeclared = sorted(set(metrics) - set(cfg.expect))
        if undeclared:
            raise PatchCountError("expect:undeclared:" + ",".join(undeclared), 0, len(undeclared))
        for key, expected in cfg.expect.items():
            actual = metrics.get(key, 0)
            if actual != expected:
                raise PatchCountError("expect:" + key, expected, actual)
        result["metrics"] = dict(metrics)
        log("counts: " + " ".join(f"{k}={v}" for k, v in metrics.items()))

        if opts.check_only:
            log("check-only: assertions passed")
            return result

        video_entries = zip_entry_digests(work, [v.path for v in cfg.videos])
        unsigned = os.path.join(scratch, cfg.name + ".unsigned.apk")
        aligned = os.path.join(scratch, cfg.name + ".aligned.apk")
        staged = os.path.join(staging_dir(opts.apks_root), cfg.out_name)
        os.makedirs(os.path.dirname(staged), exist_ok=True)
        build(tools["apktool"], work, unsigned, log)
        strip_meta_inf(unsigned, log)
        align(tools["zipalign"], unsigned, aligned, log)
        if opts.no_sign:
            os.replace(aligned, staged)
        else:
            sign(tools["apksigner"], aligned, staged, ks_env, log)

        removed_permissions = [op.arg for op in cfg.manifest if op.kind == "remove_permission"]
        require_coarse = any(
            op.kind == "add_permission_after"
            and op.arg[1] == "android.permission.ACCESS_COARSE_LOCATION"
            for op in cfg.manifest
        )
        info = verify(
            pack=cfg.name,
            apk=staged,
            tools=tools,
            cfg=cfg,
            expected_min_sdk=result.get("minSdk"),
            has_native_libs=os.path.isdir(os.path.join(work, "lib")),
            removed_permissions=removed_permissions,
            require_coarse=require_coarse,
            log=log,
            ks_env=ks_env,
            signed=not opts.no_sign,
            video_entries=video_entries,
        )
        result["minSdk"] = info.get("minSdk", result.get("minSdk"))
        result["targetSdk"] = info.get("targetSdk", TARGET_SDK)
        result["versionCode"] = info.get("versionCode", cfg.version_code)
        if "signer_sha256" in info:
            result["signer_sha256"] = info["signer_sha256"]
        result["staged"] = staged
        result["size"] = os.path.getsize(staged)
        result["sha256"] = file_sha256(staged)
        log(
            f"verified: size={result['size']} sha256={result['sha256'][:12]} "
            f"elapsed={time.monotonic() - started:.1f}s"
        )
        return result
    finally:
        if not opts.keep_work:
            if os.path.isdir(work):
                shutil.rmtree(work, ignore_errors=True)
            for suffix in (".unsigned.apk", ".unsigned.apk.strip", ".aligned.apk"):
                stale = os.path.join(scratch, cfg.name + suffix)
                if os.path.exists(stale):
                    try:
                        os.remove(stale)
                    except OSError:
                        pass
        log("end")
        log.close()  # type: ignore[attr-defined]


def publish(results: Sequence[dict], out_dir: str) -> None:
    """Move every staged APK into `out_dir`, then re-check its size and SHA-256."""
    os.makedirs(out_dir, exist_ok=True)
    for result in results:
        final = os.path.join(out_dir, result["file"])
        os.replace(result["staged"], final)
        if os.path.exists(final + ".idsig"):
            os.remove(final + ".idsig")
        if os.path.getsize(final) != result["size"] or file_sha256(final) != result["sha256"]:
            raise VerifyError("publish", result["name"], "size or SHA-256 changed on move")
        result["path"] = final


def format_summary(result: dict) -> str:
    metrics = " ".join(f"{k}={v}" for k, v in result.get("metrics", {}).items())
    parts = [result["name"]]
    if metrics:
        parts.append(metrics)
    if "size" in result:
        parts.append(f"{result['size']} B")
        parts.append(f"sha256={result['sha256'][:12]}")
    else:
        parts.append("check-only")
    parts.append(
        "targetSdk=%s minSdk=%s versionCode=%s"
        % (
            result.get("targetSdk", TARGET_SDK),
            result.get("minSdk", "keep"),
            result.get("versionCode", "?"),
        )
    )
    return "  ".join(parts)


def run_cli(packs: Sequence[PackConfig], argv: Sequence[str], prog: str) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument(
        "--packs",
        help="comma-separated pack names to run (default: every pack of this script)",
    )
    parser.add_argument("--apks-root", default=DEFAULT_APKS_ROOT)
    parser.add_argument("--keystore-env", default=DEFAULT_KEYSTORE_ENV)
    parser.add_argument(
        "--build-tools",
        default=DEFAULT_BUILD_TOOLS,
        help="build-tools version (36.0.0) or an absolute build-tools directory",
    )
    parser.add_argument("--apktool", default=DEFAULT_APKTOOL)
    parser.add_argument(
        "--ffmpeg",
        default=DEFAULT_FFMPEG,
        help="ffmpeg for the §A5.13 re-encode; ffprobe must sit in the same directory",
    )
    parser.add_argument("--keep-work", action="store_true")
    parser.add_argument(
        "--no-sign",
        action="store_true",
        help="write aligned unsigned APKs to <apks-root>/ported-unsigned/; "
        "never touches ported/ or ported/manifest.json",
    )
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(list(argv))

    opts = Options(
        apks_root=os.path.abspath(args.apks_root),
        keystore_env=args.keystore_env,
        build_tools=resolve_build_tools(args.build_tools),
        apktool=args.apktool,
        ffmpeg=args.ffmpeg,
        keep_work=args.keep_work,
        no_sign=args.no_sign,
        check_only=args.check_only,
    )

    by_name = {cfg.name: cfg for cfg in packs}
    if args.packs:
        selected_names = [name.strip() for name in args.packs.split(",") if name.strip()]
        unknown = [name for name in selected_names if name not in by_name]
        if unknown:
            parser.error("unknown pack(s): " + ", ".join(unknown))
        if len(set(selected_names)) != len(selected_names):
            parser.error("a pack is listed twice")
        selected = [by_name[name] for name in selected_names]
    else:
        selected = list(packs)

    try:
        tools = resolve_tools(opts, need_ffmpeg=any(cfg.videos for cfg in selected))
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    ks_env = None
    if not opts.no_sign and not opts.check_only:
        try:
            ks_env = load_keystore_env(opts.keystore_env)
        except (FileNotFoundError, KeyError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    version = apktool_version(tools["apktool"])
    scratch = os.path.join(opts.apks_root, "work")
    shutil.rmtree(staging_dir(opts.apks_root), ignore_errors=True)

    results = []
    failed = False
    try:
        for cfg in selected:
            try:
                result = process_pack(cfg, opts, tools, ks_env)
            except (PatchCountError, VerifyError, ToolError, OSError, ValueError) as exc:
                failed = True
                print(f"FAIL {cfg.name}: {exc}", file=sys.stderr)
                break
            results.append(result)
            print("OK  " + format_summary(result), flush=True)

        if failed:
            print("nothing published: ported/ and its manifest.json are unchanged", file=sys.stderr)
            return 1
        if opts.check_only:
            return 0

        # Every selected pack passed: only now do the outputs change (§A8.1).
        out_dir = output_dir(opts.apks_root, opts.no_sign)
        try:
            publish(results, out_dir)
        except (VerifyError, OSError) as exc:
            print(f"FAIL publish: {exc}", file=sys.stderr)
            return 1
        if opts.no_sign:
            # §A8.1: --no-sign never creates or modifies ported/manifest.json.
            print(f"unsigned: {out_dir}")
            return 0

        signers = {result["signer_sha256"] for result in results}
        if len(signers) != 1:
            print("FAIL manifest: packs signed by different certificates", file=sys.stderr)
            return 1
        entries = {
            result["name"]: {
                "file": result["file"],
                "package": result["package"],
                "versionCode": result["versionCode"],
                "minSdk": result["minSdk"],
                "targetSdk": result["targetSdk"],
                "size": result["size"],
                "sha256": result["sha256"],
            }
            for result in results
        }
        meta = {
            "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "build_tools": os.path.basename(args.build_tools.rstrip(os.sep)),
            "apktool": version,
            "release_tag": RELEASE_TAG,
            "signer_cert_sha256": signers.pop(),
        }
        # Only a run that rebuilt every catalogue pack may drop entries; a group
        # script or --packs run updates its own entries and keeps the rest.
        full_run = is_full_run([result["name"] for result in results])
        manifest_path = os.path.join(out_dir, "manifest.json")
        merge_manifest_json(manifest_path, entries, meta, full_run)
        print(f"manifest: {manifest_path}")
        return 0
    finally:
        if not opts.keep_work:
            shutil.rmtree(scratch, ignore_errors=True)
        else:
            shutil.rmtree(staging_dir(opts.apks_root), ignore_errors=True)


# --------------------------------------------------------------------------------------
# Patch factories (PORTING_SPEC.md §A8.2 table)
# --------------------------------------------------------------------------------------

PI_PATTERN = (
    r"invoke-static \{([^}]*)\}, Landroid/app/PendingIntent;->"
    r"(getActivity|getBroadcast|getActivities)\("
    r"(Landroid/content/Context;I(?:Landroid/content/Intent;|\[Landroid/content/Intent;)I"
    r"(?:Landroid/os/Bundle;)?)\)Landroid/app/PendingIntent;"
)
PI_REPL = (
    r"invoke-static {\1}, Lwallman/compat/WallmanCompat;->\2(\3)"
    r"Landroid/app/PendingIntent;"
)

RR5_PATTERN = (
    r"invoke-virtual \{([vp]\d+), ([vp]\d+), ([vp]\d+), ([vp]\d+), ([vp]\d+)\}, "
    r"Landroid/content/Context;->registerReceiver\("
    r"Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;"
    r"Ljava/lang/String;Landroid/os/Handler;\)Landroid/content/Intent;"
)
RR5_REPL = (
    r"invoke-static {\1, \2, \3, \4, \5}, Lwallman/compat/WallmanCompat;->"
    r"registerReceiverNotExported(Landroid/content/Context;"
    r"Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;"
    r"Ljava/lang/String;Landroid/os/Handler;)Landroid/content/Intent;"
)

SYSPROP_PATTERN = (
    r"invoke-static \{([^}]*)\}, Landroid/os/SystemProperties;->get\("
    r"(Ljava/lang/String;(?:Ljava/lang/String;)?)\)Ljava/lang/String;"
)
SYSPROP_REPL = (
    r"invoke-static {\1}, Lwallman/compat/WallmanCompat;->"
    r"getSystemProperty(\2)Ljava/lang/String;"
)

NETINFO_PATTERN = (
    r"(invoke-virtual \{[vp]\d+, [vp]\d+\}, Landroid/net/ConnectivityManager;->"
    r"getNetworkInfo\(Landroid/net/Network;\)Landroid/net/NetworkInfo;\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*move-result-object (?P<a>[vp]\d+)\n)"
    r"(?P<mid>(?:[ \t]*(?:\.line[^\n]*|\.local[^\n]*)?\n)*?[ \t]*"
    r"invoke-virtual \{(?P=a)\}, Landroid/net/NetworkInfo;->isConnected\(\)Z\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*move-result (?P<b>[vp]\d+)\n"
    r"(?:[ \t]*(?:\.line[^\n]*)?\n)*?[ \t]*if-eqz (?P=b), (?P<lbl>:\w+))"
)
NETINFO_REPL = r"\g<1>    if-eqz \g<a>, \g<lbl>\n\g<mid>"

KILL_PATTERN = r"\n[ \t]*invoke-static \{[vp]\d+\}, Landroid/os/Process;->killProcess\(I\)V\n"

LOC_PATTERN = (
    r'(const-string (v\d+), "android\.permission\.ACCESS_FINE_LOCATION"\n'
    r"(?:\s*\n|\s*\.line \d+\n)*\s*)filled-new-array \{\2\}, \[Ljava/lang/String;"
)
LOC_REPL = (
    r"\1invoke-static {\2}, Lwallman/compat/WallmanCompat;->"
    r"locationPermissions(Ljava/lang/String;)[Ljava/lang/String;"
)

REDRAW_PATTERN = (
    r"\.method public surfaceRedrawNeeded\(Landroid/view/SurfaceHolder;\)V\n"
    r".*?\n\.end method"
)


def pi_patches(expect: int, mutable_sites: Sequence[ExactLine] = ()) -> list:
    patches = list(mutable_sites)
    patches.append(
        RegexPatch("pi", "smali*/**/*.smali", PI_PATTERN, PI_REPL, expect=expect)
    )
    return patches


def rr5_patch(expect: int) -> RegexPatch:
    return RegexPatch("rr5", "smali*/**/*.smali", RR5_PATTERN, RR5_REPL, expect=expect)


def rr2_site(file: str, regs: str, variant: str) -> ExactLine:
    old = (
        "invoke-virtual {%s}, Landroid/content/Context;->registerReceiver("
        "Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;)"
        "Landroid/content/Intent;" % regs
    )
    new = (
        "invoke-static {%s}, Lwallman/compat/WallmanCompat;->registerReceiver%s("
        "Landroid/content/Context;Landroid/content/BroadcastReceiver;"
        "Landroid/content/IntentFilter;)Landroid/content/Intent;" % (regs, variant)
    )
    return ExactLine("rr2", file, old, new)


def sysprop_patch(expect: int) -> RegexPatch:
    return RegexPatch(
        "sysprop", "smali*/**/*.smali", SYSPROP_PATTERN, SYSPROP_REPL, expect=expect
    )


def netinfo_patch(expect: int) -> RegexPatch:
    return RegexPatch(
        "netinfo", "smali*/**/*.smali", NETINFO_PATTERN, NETINFO_REPL, expect=expect
    )


def kill_patch(expect: int) -> AnchoredRegexPatch:
    return AnchoredRegexPatch(
        "kill",
        "smali*/**/*.smali",
        KILL_PATTERN,
        "\n",
        expect=expect,
        anchor=KILL_ANCHOR,
    )


def loc_patch(file: str) -> RegexPatch:
    return RegexPatch("loc", file, LOC_PATTERN, LOC_REPL, expect=1)


def redraw_patch(file: str, outer: str) -> MethodReplace:
    body = read_text(REDRAW_TEMPLATE).replace("{O}", outer)
    prefix = os.path.dirname(file)
    basename = outer.rsplit("/", 1)[-1]
    outer_file = os.path.join(prefix, basename + ".smali")
    engine_file = os.path.join(prefix, basename + "$UserAwareEngine.smali")
    preconditions = (
        (outer_file, ".field protected engine:L%s$UserAwareEngine;" % outer),
        (engine_file, ".method public abstract isLoaded()Z"),
        (
            outer_file,
            ".method static synthetic access$000(L%s;)"
            "Lcom/badlogic/gdx/backends/android/AndroidLiveWallpaper;" % outer,
        ),
    )
    return MethodReplace(
        "redraw",
        file,
        "public surfaceRedrawNeeded(Landroid/view/SurfaceHolder;)V",
        body,
        preconditions,
    )


def exported_op(expect: int) -> ManifestOp:
    return ManifestOp("add_exported", None, expect)


def extract_libs_op(expect: int) -> ManifestOp:
    return ManifestOp("add_application_attr", ("extractNativeLibs", "true"), expect)


def back_op() -> ManifestOp:
    return ManifestOp("add_application_attr", ("enableOnBackInvokedCallback", "false"), 1)


def coarse_op(expect: int) -> ManifestOp:
    return ManifestOp(
        "add_permission_after",
        (
            "android.permission.ACCESS_FINE_LOCATION",
            "android.permission.ACCESS_COARSE_LOCATION",
        ),
        expect,
    )


def remove_element(name: str) -> ManifestOp:
    return ManifestOp("remove_element", name, 1)


def remove_meta(name: str) -> ManifestOp:
    return ManifestOp("remove_meta", name, 1)


def remove_permission(name: str) -> ManifestOp:
    return ManifestOp("remove_permission", name, 1)


def rename_component(old: str, new: str) -> ManifestOp:
    return ManifestOp("rename_component", (old, new), 1)


def set_attr_on_element(name: str, attr: str, value: str) -> ManifestOp:
    return ManifestOp("set_attr_on_element", (name, attr, value), 1)


# Adreno 830 dead-uniform crash (README "ShaderProgram.pedantic"). Two decoded forms:
# P1-P5 keep libGDX names and set the flag in <clinit> from a register that <clinit>
# reuses afterwards (v0 == 1 sizes intbuf), so the store gets its own 0 and the register
# is put back to 1; P's R8 copy (smali/vy.smali) carries an encoded `= true` initialiser.
PEDANTIC_CLINIT_PATTERN = (
    r"^(?P<i>[ \t]*)const/4 (?P<r>v\d+), 0x1\n"
    r"(?P<gap>(?:[ \t]*(?:\.line \d+)?\n)*)"
    r"(?P=i)sput-boolean (?P=r), Lcom/badlogic/gdx/graphics/glutils/ShaderProgram;->pedantic:Z\n"
)
PEDANTIC_CLINIT_REPL = (
    r"\g<i>const/4 \g<r>, 0x0\n\g<gap>"
    r"\g<i>sput-boolean \g<r>, Lcom/badlogic/gdx/graphics/glutils/ShaderProgram;->pedantic:Z\n"
    r"\n\g<i>const/4 \g<r>, 0x1\n"
)
PEDANTIC_FIELD_PATTERN = r"^(\.field public static \w+:Z = )true[ \t]*$"


def pedantic_patch(clinit: int = 1, field_init: int = 0) -> list:
    """ShaderProgram.pedantic = false; each form asserts its own exact count."""
    return [
        RegexPatch(
            "pedantic",
            "smali*/**/*.smali",
            PEDANTIC_CLINIT_PATTERN,
            PEDANTIC_CLINIT_REPL,
            flags=re.M,
            expect=clinit,
        ),
        AnchoredRegexPatch(
            "pedantic",
            "smali*/**/*.smali",
            PEDANTIC_FIELD_PATTERN,
            r"\1false",
            flags=re.M,
            expect=field_init,
            anchor=PEDANTIC_ANCHOR,
        ),
    ]


CMQ_PATTERN = (
    r"(\.method protected a\(Landroid/content/Context;"
    r"Landroid/content/BroadcastReceiver;Landroid/content/IntentFilter;\)V\n"
    r"\s*\.locals 0\n\s*)const/4 p0, 0x2"
)


def cmq_flag_patch() -> RegexPatch:
    return RegexPatch(
        "rr_flag", "smali/cmq.smali", CMQ_PATTERN, r"\1const/4 p0, 0x4", expect=1
    )
