#!/usr/bin/env python3
"""U markup compiler: indentation-based .u source to a JSON AST."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


class UError(ValueError):
    """A syntax error with source-location context."""


CONTAINERS = {"app", "hero", "section", "grid", "card", "row", "footer"}
LEAVES = {"badge", "button", "heading", "paragraph"}
THEMES = {"dark-glass", "cyber-neon"}
IDENTIFIER = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]*$")
HEADING = re.compile(r"^(#{1,3})\s+(.+)$")
DIRECTIVE = re.compile(r"^@([a-z][a-z0-9-]*)(.*)$")
BUTTON = re.compile(r'^\[(primary|glass)\]\s+("(?:\\.|[^"\\])*")(?:\s*->\s*(\S+))?$')
QUOTED = re.compile(r'^"(?:\\.|[^"\\])*"$')
LINK = re.compile(r"^(?:https?://[^\s]+|mailto:[^\s]+|#[A-Za-z][A-Za-z0-9_-]*|/[^\s]*)$")


def fail(lineno: int, message: str) -> None:
    raise UError(f"line {lineno}: {message}")


def decode_string(source: str, lineno: int) -> str:
    if not QUOTED.fullmatch(source):
        fail(lineno, "expected a double-quoted string")
    try:
        value = json.loads(source)
    except json.JSONDecodeError as exc:
        fail(lineno, f"invalid quoted string: {exc.msg}")
    if not isinstance(value, str):
        fail(lineno, "expected a string")
    return value


def split_attributes(source: str, lineno: int) -> dict[str, Any]:
    """Read comma-delimited key/value pairs, honoring JSON string escapes."""
    if not source.startswith("[") or not source.endswith("]"):
        fail(lineno, "attributes must be enclosed in [ ]")
    body = source[1:-1].strip()
    if not body:
        return {}
    entries: list[str] = []
    current: list[str] = []
    quoted = False
    escaped = False
    for char in body:
        if escaped:
            current.append(char)
            escaped = False
        elif char == "\\" and quoted:
            current.append(char)
            escaped = True
        elif char == '"':
            current.append(char)
            quoted = not quoted
        elif char == "," and not quoted:
            entries.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    if quoted or escaped:
        fail(lineno, "unterminated quoted attribute")
    entries.append("".join(current).strip())
    result: dict[str, Any] = {}
    for entry in entries:
        if ":" not in entry:
            fail(lineno, f"expected attribute key: value, got {entry!r}")
        key, raw = (part.strip() for part in entry.split(":", 1))
        if not IDENTIFIER.fullmatch(key):
            fail(lineno, f"invalid attribute name {key!r}")
        if key in result:
            fail(lineno, f"duplicate attribute {key!r}")
        if raw.startswith('"'):
            result[key] = decode_string(raw, lineno)
        elif re.fullmatch(r"\d+", raw):
            result[key] = int(raw)
        elif IDENTIFIER.fullmatch(raw):
            result[key] = raw
        else:
            fail(lineno, f"invalid value for attribute {key!r}")
    return result


def checked_attrs(name: str, rest: str, lineno: int) -> dict[str, Any]:
    allowed: dict[str, set[str]] = {
        "app": {"title", "theme"},
        "section": {"id"},
        "grid": {"cols"},
    }
    if name not in allowed:
        if rest:
            fail(lineno, f"@{name} does not accept attributes")
        return {}
    attrs = split_attributes(rest, lineno) if rest else {}
    for key in attrs:
        if key not in allowed[name]:
            fail(lineno, f"@{name} does not support attribute {key!r}")
    if name == "app":
        attrs.setdefault("title", "U Application")
        attrs.setdefault("theme", "dark-glass")
        if not isinstance(attrs["title"], str) or not attrs["title"].strip():
            fail(lineno, "app title must be a nonempty string")
        if attrs["theme"] not in THEMES:
            fail(lineno, f"unknown theme {attrs['theme']!r}")
    elif name == "grid":
        if type(attrs.get("cols", 2)) is not int or not 1 <= attrs.get("cols", 2) <= 6:
            fail(lineno, "grid cols must be between 1 and 6")
        attrs.setdefault("cols", 2)
    elif name == "section" and "id" in attrs:
        if not isinstance(attrs["id"], str) or not IDENTIFIER.fullmatch(attrs["id"]):
            fail(lineno, "section id must be a valid identifier string")
    return attrs


def parse_node(content: str, lineno: int) -> dict[str, Any]:
    heading = HEADING.fullmatch(content)
    if heading:
        return {"type": "heading", "level": len(heading.group(1)), "text": heading.group(2), "line": lineno}
    if content.startswith("#"):
        fail(lineno, "heading must use #, ## or ### followed by a space")
    if not content.startswith("@"):
        return {"type": "paragraph", "text": content, "line": lineno}
    match = DIRECTIVE.fullmatch(content)
    if not match:
        fail(lineno, "invalid directive syntax")
    name, rest = match.group(1), match.group(2).strip()
    if name in CONTAINERS:
        return {"type": name, "attrs": checked_attrs(name, rest, lineno), "children": [], "line": lineno}
    if name == "badge":
        return {"type": name, "text": decode_string(rest, lineno), "line": lineno}
    if name == "button":
        button = BUTTON.fullmatch(rest)
        if not button:
            fail(lineno, 'button syntax: @button [primary|glass] "Label" -> URL')
        url = button.group(3)
        if url is not None and not LINK.fullmatch(url):
            fail(lineno, "unsupported button URL; use https://, http://, mailto:, /path or #anchor")
        return {"type": name, "variant": button.group(1), "text": decode_string(button.group(2), lineno), "href": url, "line": lineno}
    fail(lineno, f"unknown directive @{name}")


def compile_u(source: str) -> dict[str, Any]:
    root: dict[str, Any] = {"format": "u-ast", "version": 1, "children": []}
    stack: list[tuple[int, dict[str, Any]]] = [(-1, root)]
    seen_app = False
    ids: set[str] = set()
    for lineno, raw in enumerate(source.splitlines(), 1):
        if not raw.strip():
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip())]:
            fail(lineno, "tabs are forbidden; use two spaces per level")
        spaces = len(raw) - len(raw.lstrip(" "))
        if spaces % 2:
            fail(lineno, "indentation must be a multiple of two spaces")
        depth = spaces // 2
        content = raw[spaces:].rstrip()
        if depth > stack[-1][0] + 1:
            fail(lineno, "indentation jumped more than one level")
        while stack[-1][0] >= depth:
            stack.pop()
        parent = stack[-1][1]
        node = parse_node(content, lineno)
        if node["type"] == "app":
            if seen_app or depth != 0 or root["children"]:
                fail(lineno, "exactly one @app is required at the root")
            seen_app = True
        elif not seen_app:
            fail(lineno, "first element must be @app")
        elif depth == 0:
            fail(lineno, "all content must be indented beneath @app")
        if parent is root and node["type"] != "app":
            fail(lineno, "only @app may appear at the root")
        if node["type"] == "section" and "id" in node["attrs"]:
            section_id = node["attrs"]["id"]
            if section_id in ids:
                fail(lineno, f"duplicate section id {section_id!r}")
            ids.add(section_id)
        parent["children"].append(node)
        if node["type"] in CONTAINERS:
            stack.append((depth, node))
    if not seen_app:
        raise UError("source must contain a root @app directive")
    return root


def main(argv: list[str] | None = None) -> int:
    cli = argparse.ArgumentParser(description="Compile U markup into a JSON AST")
    cli.add_argument("source", type=Path, help="input .u file")
    cli.add_argument("-o", "--output", type=Path, help="output JSON path (default: <stem>.ast.json)")
    args = cli.parse_args(argv)
    if args.source.suffix != ".u":
        cli.error("source filename must end with .u")
    destination = args.output or args.source.with_suffix(".ast.json")
    try:
        ast = compile_u(args.source.read_text(encoding="utf-8-sig"))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(ast, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, UError) as exc:
        print(f"u: {exc}", file=sys.stderr)
        return 1
    print(f"Compiled {args.source} -> {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
