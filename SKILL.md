---
name: pdf-e-sign-seal
description: "PDF e-signing and seal toolkit. Register a seal or scanned stamp once (auto white-background removal to transparent), then stamp any PDF by name: contract seals, handwritten signature placement, cross-page riding seals (split across every page edge), and a built-in generator for circular/oval official stamps. Fully offline, no data leaves the machine. Use when the user asks to stamp/sign a PDF, add an official seal, add a riding seal across page edges, place a handwritten signature, build an electronic seal, or manage a seal library."
license: MIT
version: 1.0.0
agent_created: true
metadata:
  category: documents
  language: en
---

# PDF E-Sign & Seal

A complete local toolkit for applying seals and signatures to PDFs, in `scripts/`. Core workflow: **register a seal/signature once → stamp any PDF by name.**

> **Legal notice**: An image-based seal or signature pasted onto a PDF does **not** qualify as a reliable electronic signature under e-signature law. It is for document marking, internal circulation and mockups only. Always tell the user to assess compliance requirements for formal signing.

## What's inside

- **Seal library** (`seal_lib.py`) — register seal images, scanned stamps and handwritten signature photos into `~/.lingluan_pdf_seal/`. On import it auto-detects scans, removes the white background to transparent, and crops to the content area.
- **Stamp & sign** (`pdf_seal.py stamp`) — reference a seal by library name or path. Supports page selection (last / all / ranges), position presets (four corners / center / exact coordinates), size as % of page width, opacity and rotation. Never overwrites the source (saves to a new file by default).
- **Riding seal** (`pdf_seal.py qfz`) — splits the seal into strips distributed along the right edge of every page; when printed and assembled it forms one complete seal. A common requirement for contracts.
- **Official seal generator** (`seal_maker.py`) — draws circular/oval red seals with PIL (company name in an arc, star, serial number), transparent PNG, ready to register or use directly.

## Tool routing

| Need | Script | Notes |
|---|---|---|
| Register a seal / signature image | `seal_lib.py add <name> <image>` | Scans auto white-removed; `--type sign` marks a signature |
| List library | `seal_lib.py list` | Name / type / size / background-removed |
| Remove a seal | `seal_lib.py remove <name>` | — |
| Stamp / sign | `pdf_seal.py stamp PDF --seal <name>` | `--page all` all pages; `--pos rb` position; `--scale` size; `--opacity` opacity |
| Riding seal | `pdf_seal.py qfz PDF --seal <name>` | Auto-split strips on each page's right edge |
| Generate official seal | `seal_maker.py circle/oval --name <company>` | `--type <kind> --code <serial> --no-star` |

## Typical workflow

When the user wants to stamp/sign a PDF:

1. Not registered yet → ask for the seal/signature image (or a scan photo), run `seal_lib.py add <pick-a-name> <path>`.
2. Already in library → `seal_lib.py list` to confirm the name, then `pdf_seal.py stamp`.
3. No position specified → default bottom-right (signature convention); if unsure, ask which page and position.
4. Batch of contracts → call `stamp` per file (`--page last --pos rb`), or suggest the user write a loop.

## Dependencies

Minimal, on-demand install (use `python -m pip`, not bare `pip`): stamping needs `pymupdf`; seal-making and background removal need `pillow`. Scripts print an install hint when a library is missing.

## Notes

- Riding seals need 2+ pages; for a single page use `stamp`.
- Stamp output is saved separately (`<name>_stamped.pdf` / `<name>_riding.pdf`), source untouched.
- Scan background-removal threshold defaults to 205; tune with `--threshold` (0-255) if a red seal is faint or the background gray.
- Image-based / scanned PDFs can be stamped too (it pastes an image onto the page, no text layer needed).
