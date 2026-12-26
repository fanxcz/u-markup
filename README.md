# U Markup `.u`

[![License: MIT](https://img.shields.io/badge/license-MIT-7c5cff.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776ab.svg)](https://python.org) [![Zero HTML Templates](https://img.shields.io/badge/templates-zero%20HTML-00cfa6.svg)](u_runtime.js) [![Open Source](https://img.shields.io/badge/open-source-ff58d6.svg)](https://github.com/fanxcz/u-markup)

**A tiny, indentation-based markup language for beautifully themed interfaces.**

U uses two spaces per level, expressive directives and a JSON AST to separate content from rendering. There are **no authored HTML tags, no closing tags, and no stylesheet files** in the U authoring workflow. The web renderer uses browser DOM APIs and applies styles programmatically; the desktop renderer uses Python's built-in `tkinter`.

> **Honest scope:** A browser necessarily creates DOM elements (HTML elements). "Zero HTML" here means no HTML source/template generation, not an absence of DOM or replacement of web standards. U is an experimental v0.1 language, not a feature-complete HTML replacement.

## Write U

```u
@app [title: "Hello U", theme: dark-glass]
  @hero
    @badge "NEW WAY TO BUILD"
    # Build with **U**
    Beautiful markup, clear intent, no closing tags.
    @row
      @button [primary] "Explore" -> #features
      @button [glass] "GitHub" -> https://github.com/fanxcz/u-markup
  @section [id: "features"]
    @grid [cols: 2]
      @card
        ## Clean
        Indentation is your structure.
      @card
        ## Fast
        Compile to a portable JSON AST.
```

## Quick start — 30 seconds

Requires Python 3.10+. No `pip install` required.

```bash
python u_parser.py site.u -o site.ast.json
python u_desktop.py site.ast.json
```

### Browser preview, with no HTML file

Run the built-in server and open http://127.0.0.1:8000:

```bash
python u_serve.py
```

The local server emits a tiny bootstrap HTML **response in memory** (browsers require a document entry point). There is **no HTML template file or CSS file** in the project. All actual page UI is created from the AST by `document.createElement` and JavaScript styles. The runtime can also be embedded in an existing host document and used directly through `URuntime.render(ast)` or `URuntime.load(url)`.

## Language reference

| Syntax | Meaning |
| --- | --- |
| `@app [title: "...", theme: dark-glass]` | Root application |
| `@hero` / `@section [id: "..."]` | Page regions |
| `@grid [cols: 3]` / `@row` | Layout primitives |
| `@card` / `@footer` | Surface and page footer |
| `@badge "Text"` | Label / badge |
| `@button [primary] "Text" -> https://example.com` | Link button |
| `@button [glass] "Text" -> #anchor` | Glass button |
| `#`, `##`, `###` | Headings |
| `**bold**` and `` `code` `` | Inline formatting |
| Ordinary text | Paragraph |

Each indentation level is exactly **two spaces**. Tabs, unknown directives, invalid attribute types, missing root app and duplicate section IDs are rejected with source line numbers.

Supported themes: `dark-glass` and `cyber-neon`. The web UI provides a built-in theme switch. `@grid` accepts 1–6 columns. Valid button links: `https://`, `http://`, `mailto:`, absolute paths, and section anchors.

## Comparison

| Capability | U `.u` | HTML | Markdown |
| --- | --- | --- | --- |
| No closing tags in source | Yes | Usually no | Yes |
| Nested layout via indentation | Yes | No | Limited |
| Built-in themed cards and grids | Yes | Needs CSS | Not standard |
| Universal browser support without runtime | No | Yes | No |
| Portable structured AST | Yes | DOM | Parser-dependent |
| Full browser semantics and APIs | Not yet | Yes | Limited |

## Architecture

```text
site.u
   |  Python compiler
   v
site.ast.json
   |-- JavaScript + DOM API (web host)
   `-- Python tkinter (native desktop)
```

No HTML templates stored as files, no CSS files, no third-party packages. The preview server sends a minimal bootstrap document in memory. JavaScript uses `createElement`, `textContent`, and `Object.assign(element.style, ...)`; inline U formatting is rendered with text nodes, never `innerHTML`.

## Repository files

```text
u-markup/
├── u_parser.py       # compiler and validation
├── u_runtime.js      # browser DOM renderer / themes
├── u_desktop.py       # native tkinter renderer
├── u_serve.py         # localhost browser preview launcher
├── test_u.py          # compiler regression tests
├── site.u             # U's own landing page
├── README.md          # documentation
├── .gitignore
└── LICENSE
```

`site.ast.json` is generated, not committed. Commit it explicitly if you deploy a precompiled site.

## Tests

```bash
python -m unittest -v
```

## Roadmap

- Automated compiler tests and cross-platform UI checks.
- Browser starter/preview tooling and language server integration.
- Accessibility, keyboard navigation and improved responsive desktop layouts.
- Broader directives and a stable versioned AST schema.

## License

MIT © 2026 fanxcz. See [LICENSE](LICENSE).

## Fanxcz toolchain integration

U owns declarative UI; [N++](https://github.com/fanxcz/npp) owns application logic; [EasyASM](https://github.com/fanxcz/easyasm) is an optional Linux x86-64 backend for N++; [Pult](https://github.com/fanxcz/pultesp32s3) is the first hardware integration target.

### Proposed integration contract (not implemented)

- Keep the existing u-ast version 1 readable. Introduce a new schema version for incompatible changes.
- A host adapter supplies named state values and explicitly registered actions. Renderers must not execute arbitrary source strings or evaluate expressions as JavaScript.
- Validate action names, payload types and state updates at the host boundary.
- Keep Pult's existing panel JSON and HID protocol intact; translate validated U panels through an adapter. Preview must never send hardware commands.
- Studio should invoke the U compiler and display diagnostics with source line numbers before rendering.
- EasyASM remains optional and is never used to generate Xtensa ESP32-S3 firmware.
- Preserve independent builds and pin tested dependency versions rather than tracking main across repositories.

### Acceptance gates

1. Parser and runtime agree on versioned fixtures and reject malformed input.
2. A counter demo proves state updates and registered actions through an N++ host.
3. Studio opens, checks and previews a .u file.
4. Pult preview maps a U panel to the same packets as its existing panel model; physical hardware testing is reported separately.
5. Existing tests pass on each supported platform before publishing a release.

No integration is claimed complete until its corresponding tests pass.
