#!/usr/bin/env python3
"""Native U AST renderer using only Python's standard-library tkinter."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import font as tkfont
from typing import Any


PALETTES = {
    "dark-glass": {"bg": "#090b10", "panel": "#171b27", "text": "#edf2ff", "muted": "#9aa8c2", "accent": "#9580ff", "border": "#303447"},
    "cyber-neon": {"bg": "#080915", "panel": "#21172f", "text": "#f6f1ff", "muted": "#b3abc9", "accent": "#ff58d6", "border": "#483453"},
}


def plain(value: str) -> str:
    return re.sub(r"\*\*([^*]+)\*\*|[\x60]([^\x60]+)[\x60]", lambda m: m.group(1) or m.group(2), value)


class UDesktop:
    def __init__(self, path: Path):
        ast = json.loads(path.read_text(encoding="utf-8"))
        if ast.get("format") != "u-ast" or ast.get("version") != 1:
            raise ValueError("unsupported U AST version")
        apps = ast.get("children", [])
        if len(apps) != 1 or apps[0].get("type") != "app":
            raise ValueError("expected one root @app")
        self.app: dict[str, Any] = apps[0]
        self.theme = self.app.get("attrs", {}).get("theme", "dark-glass")
        self.colors = PALETTES.get(self.theme, PALETTES["dark-glass"])
        self.root = tk.Tk()
        self.root.title(self.app.get("attrs", {}).get("title", "U Application"))
        self.root.geometry("1060x760")
        self.root.minsize(580, 420)
        self.root.configure(bg=self.colors["bg"])
        self.canvas = tk.Canvas(self.root, bg=self.colors["bg"], highlightthickness=0)
        self.scroll = tk.Scrollbar(self.root, command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scroll.set)
        self.scroll.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.main = tk.Frame(self.canvas, bg=self.colors["bg"])
        self.window = self.canvas.create_window((0, 0), window=self.main, anchor="nw")
        self.main.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.canvas.bind_all("<MouseWheel>", self.mousewheel)
        self.canvas.bind_all("<Button-4>", lambda _e: self.canvas.yview_scroll(-2, "units"))
        self.canvas.bind_all("<Button-5>", lambda _e: self.canvas.yview_scroll(2, "units"))
        self.populate()

    def mousewheel(self, event: tk.Event) -> None:
        self.canvas.yview_scroll(-int(event.delta / 120), "units")

    def populate(self) -> None:
        c = self.colors
        self.main.configure(bg=c["bg"])
        self.canvas.configure(bg=c["bg"])
        self.root.configure(bg=c["bg"])
        for child in self.main.winfo_children():
            child.destroy()
        bar = tk.Frame(self.main, bg=c["bg"], pady=24, padx=38)
        bar.pack(fill="x")
        tk.Label(bar, text="U / MARKUP", bg=c["bg"], fg=c["text"], font=("Segoe UI", 17, "bold")).pack(side="left")
        tk.Button(bar, text="◐ Switch theme", command=self.toggle_theme, bg=c["panel"], fg=c["text"],
                  activebackground=c["accent"], relief="flat", padx=14, pady=9, cursor="hand2").pack(side="right")
        content = tk.Frame(self.main, bg=c["bg"], padx=38, pady=10)
        content.pack(fill="both", expand=True)
        for node in self.app.get("children", []):
            self.build(content, node)

    def toggle_theme(self) -> None:
        self.theme = "cyber-neon" if self.theme == "dark-glass" else "dark-glass"
        self.colors = PALETTES[self.theme]
        self.populate()

    def add_text(self, parent: tk.Widget, text: str, size: int = 12, bold: bool = False, muted: bool = False) -> None:
        c = self.colors
        label = tk.Label(parent, text=plain(text), bg=parent.cget("bg"), fg=c["muted"] if muted else c["text"],
                         font=("Segoe UI", size, "bold" if bold else "normal"),
                         justify="left", anchor="w", wraplength=860)
        label.pack(fill="x", pady=(6, 12))
        def resize(event: tk.Event) -> None:
            label.configure(wraplength=max(180, event.width - 14))
        parent.bind("<Configure>", resize, add="+")

    def build(self, parent: tk.Widget, node: dict[str, Any]) -> None:
        c = self.colors
        kind = node.get("type")
        if kind in ("hero", "section", "card", "row", "footer", "grid"):
            padding = 22 if kind == "card" else 8
            bg = c["panel"] if kind == "card" else parent.cget("bg")
            holder = tk.Frame(parent, bg=bg, padx=padding, pady=padding)
            holder.pack(fill="x", pady=12)
            if kind == "grid":
                cols = max(1, min(6, int(node.get("attrs", {}).get("cols", 2))))
                for index in range(cols):
                    holder.grid_columnconfigure(index, weight=1, uniform="u-grid")
                for idx, child in enumerate(node.get("children", [])):
                    cell = tk.Frame(holder, bg=bg, padx=6)
                    cell.grid(row=idx // cols, column=idx % cols, sticky="nsew")
                    self.build(cell, child)
            else:
                for child in node.get("children", []):
                    self.build(holder, child)
        elif kind == "heading":
            self.add_text(parent, node.get("text", ""), {1: 34, 2: 23, 3: 16}.get(node.get("level"), 16), True)
        elif kind == "paragraph":
            self.add_text(parent, node.get("text", ""), 12, muted=True)
        elif kind == "badge":
            label = tk.Label(parent, text=node.get("text", ""), fg=c["accent"], bg=c["panel"],
                             font=("Segoe UI", 10, "bold"), padx=12, pady=7)
            label.pack(anchor="w", pady=8)
        elif kind == "button":
            target = node.get("href")
            def open_link() -> None:
                if isinstance(target, str) and target.startswith(("https://", "http://", "mailto:")):
                    webbrowser.open(target)
                elif isinstance(target, str) and target.startswith("#"):
                    # No browser required; anchors are currently informational in desktop mode.
                    print(f"U desktop anchor: {target}")
            btn = tk.Button(parent, text=node.get("text", ""), command=open_link,
                            bg=c["accent"] if node.get("variant") == "primary" else c["panel"],
                            fg="#ffffff" if node.get("variant") == "primary" else c["text"],
                            activebackground=c["border"], activeforeground="#ffffff",
                            relief="flat", font=("Segoe UI", 11, "bold"),
                            cursor="hand2", padx=21, pady=12)
            btn.pack(anchor="w", pady=7)
        else:
            raise ValueError(f"unknown AST node type {kind!r}")

    def run(self) -> None:
        self.root.mainloop()


def main() -> int:
    cli = argparse.ArgumentParser(description="Render U AST in a native Tk window")
    cli.add_argument("ast", type=Path, nargs="?", default=Path("site.ast.json"))
    args = cli.parse_args()
    try:
        UDesktop(args.ast).run()
        return 0
    except (OSError, ValueError, tk.TclError) as exc:
        print(f"u desktop: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
