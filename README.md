# PDF E-Sign & Seal — Agent Skill

A local, offline agent skill for applying seals and signatures to PDFs: seal library with automatic scan cleanup, single/batch stamping, cross-page riding seals, handwritten signature placement, and a built-in official-seal generator.

## Install (free, open source)

```bash
npx skills add mskillforge/pdf-e-sign-seal
```

Or drop the `SKILL.md` and `scripts/` folder into your agent's skills directory. Works with Claude Code, Codex, OpenCode, Gemini CLI or any SKILL.md-compatible agent.

## What it does

- **Register once, stamp by name** — add a seal image / scan / signature photo to `~/.lingluan_pdf_seal/`; white background is auto-removed to transparent, content auto-cropped.
- **Stamping** — page selection (last / all / ranges), position presets, size, opacity, rotation; never overwrites the source.
- **Riding seal** — splits the seal into strips along every page's right edge for contracts.
- **Official seal generator** — draws circular/oval red seals with PIL (arc company name, star, serial number).
- **Fully offline** — no uploads, no API keys, no data leaves the machine.

## Requirements

Python 3.8+. `pymupdf` for stamping, `pillow` for seal creation / background removal. Scripts print exact install commands when a dependency is missing. Windows / macOS / Linux.

## Legal notice

Image-based seals/signatures are for document marking, internal circulation and mockups only — they are **not** reliable electronic signatures under e-signature law. Assess compliance requirements for formal signing.

## Support

The repo is free and public. If this saved you time, grab the paid edition on Ko-fi — same skill, and it funds ongoing maintenance: **[PDF E-Sign & Seal — $9](https://ko-fi.com/s/da24374a03)**. Paid buyers get priority help via GitHub issues.

## License

MIT — see LICENSE.
