# Olive Editorial

An Agent Skill for clear, considered briefs, reports, and guides. Newsreader headings, Instrument Sans body text, warm ivory surfaces, olive anchors, and a restrained hierarchy carry the design across different subjects and page structures.

![A landscape comparison report using serif headings, regular body text, olive accents, and thin table rules.](skills/design-olive-editorial/references/approved-visuals/02-comparison-page-01.png)

**[Install](#install-the-skill) · [Try it](#use-it-with-an-agent) · [Render an example](#render-an-example) · [Contribute](CONTRIBUTING.md)**

## What the Skill does

Olive Editorial gives an agent a reusable design system and a complete render-and-review workflow. It chooses a structure for the content: a brief, a comparison, a process, or a combination. New documents can change their layout while keeping the same visual identity.

- **Typography with clear roles:** Newsreader Regular for display text, selective Semibold for headings and emphasis, and Instrument Sans Regular for reading copy. Small labels can use Medium.
- **A consistent visual language:** ivory, olive, dark ink, thin rules, fitted pastel annotations, and deliberate spacing.
- **Editable resources:** a starter document, shared CSS, design tokens, components, local font files, and three original example compositions.
- **Practical export tools:** a Python/Playwright renderer produces HTML, PDF, PNG pages, and diagnostics for assets, fonts, glyphs, geometry, and pagination.
- **A required visual review:** every final page must be viewed, corrected when needed, and reviewed again. Passing automated checks does not complete this step.

Read the [Skill instructions](skills/design-olive-editorial/SKILL.md) for the full workflow.

## Examples

The examples use fictional content. They demonstrate different compositions rather than prescribing a single page template.

| Project brief | Comparison report | Process guide |
| --- | --- | --- |
| [![Project brief preview](skills/design-olive-editorial/references/approved-visuals/01-project-brief.png)](skills/design-olive-editorial/references/approved-visuals/01-project-brief.png) | [![Comparison report preview](skills/design-olive-editorial/references/approved-visuals/02-comparison-page-02.png)](skills/design-olive-editorial/references/approved-visuals/02-comparison-page-02.png) | [![Process guide preview](skills/design-olive-editorial/references/approved-visuals/03-process-page-01.png)](skills/design-olive-editorial/references/approved-visuals/03-process-page-01.png) |
| One portrait page: purpose, deliverables, scope, schedule, and a decision. | Two landscape pages: comparison, assumptions, costs, and editorial consequences. | Two portrait pages: a branching workflow, responsibilities, and release checks. |
| [HTML source](skills/design-olive-editorial/assets/examples/01-project-brief.html) | [HTML source](skills/design-olive-editorial/assets/examples/02-comparison-report.html) · [Page 1](skills/design-olive-editorial/references/approved-visuals/02-comparison-page-01.png) | [HTML source](skills/design-olive-editorial/assets/examples/03-process-guide.html) · [Page 2](skills/design-olive-editorial/references/approved-visuals/03-process-page-02.png) |

## Install the Skill

Clone the repository:

```bash
git clone https://github.com/AmeriMajd/olive-editorial.git
cd olive-editorial
```

Download or clone this repository, then copy the complete `skills/design-olive-editorial` directory into a skills location supported by your agent. Keep its scripts, references, assets, fonts, and license files together. The installed path must end in `design-olive-editorial/SKILL.md`.

The following locations are documented by the respective platforms:

| Agent | For one project | For your local user |
| --- | --- | --- |
| [Codex](https://learn.chatgpt.com/docs/build-skills#where-codex-loads-local-skills) | `.agents/skills/design-olive-editorial/` | `~/.agents/skills/design-olive-editorial/` |
| [Claude Code](https://code.claude.com/docs/en/skills#choose-where-skills-load) | `.claude/skills/design-olive-editorial/` | `~/.claude/skills/design-olive-editorial/` |

For example, a first personal installation for Codex in a POSIX shell, run from this repository's root:

```bash
mkdir -p ~/.agents/skills
cp -R skills/design-olive-editorial ~/.agents/skills/
```

On Windows, copy the same complete directory into the corresponding location under your user profile, or into your project's skills directory. For an update, replace the existing Skill directory rather than nesting a second copy inside it.

The package follows the [Agent Skills directory format](https://agentskills.io/specification). Other agents need to support that format and provide a way to run Python, launch Chromium, and inspect local page images. Platform discovery paths are documented here; end-to-end behavior in every agent client has not been tested.

## Use it with an agent

Supply the content, audience, output format, and any page or size constraints. For example:

> Use design-olive-editorial to turn the attached notes into a two-page project brief for a volunteer team. Preserve the facts and qualifications. Deliver an editable HTML file, a PDF, and PNG previews. Render the result, inspect every page, and correct any visual issues before delivery.

In Codex, explicitly invoke `$design-olive-editorial`. In Claude Code, use `/design-olive-editorial`. You can also ask your agent to use the Skill by name.

The Skill preserves the content's meaning and chooses a fitting composition. Its example quantities, names, and scenarios are demonstration material; replace them with the facts of your project.

## Set up the renderer

Use **Python 3.10 or newer**, a virtual environment, and Playwright's Chromium. These commands use a POSIX shell and run from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r skills/design-olive-editorial/requirements.txt
python -m playwright install chromium
```

For Windows PowerShell, create the environment with `py -3 -m venv .venv` and activate it with `.venv\Scripts\Activate.ps1`; the remaining `python -m` commands are the same. Rendering in this repository has been validated on Linux with Python 3.12.16; Windows and macOS remain unverified.

The requirements include Playwright, pypdf, fontTools with WOFF support, and tinycss2. If Chromium reports missing system libraries, follow the [Playwright browser setup instructions](https://playwright.dev/python/docs/browsers#install-system-dependencies). On supported Linux systems, Playwright provides `python -m playwright install --with-deps chromium`; current Playwright releases may also require the system library described in the [installation guide](https://playwright.dev/python/docs/library#installation).

Once dependencies are installed, the bundled fonts are available locally. You can select an existing compatible Chromium with `--browser /path/to/chromium`. Explicit browser selection, then `EDITORIAL_BROWSER`, then `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH`, take precedence over Playwright's installed browser.

## Render an example

From the repository root, with the virtual environment active:

```bash
python skills/design-olive-editorial/scripts/compile_styles.py --check

python skills/design-olive-editorial/scripts/render.py \
  "$PWD/skills/design-olive-editorial/assets/examples/01-project-brief.html" \
  --out "$PWD/build/project-brief"
```

Use absolute paths on your platform. Keep output directories outside `skills/design-olive-editorial`; `build/` is ignored by Git. Use `--scale 2` for two PNG pixels per authored CSS pixel, which is the default.

| Output | Purpose |
| --- | --- |
| `artifact.html` | Self-contained rendered HTML with the shared styles and local assets embedded |
| `artifact.pdf` | PDF export with live text |
| `page-01.png`, etc. | One rendered image per page |
| `qa.json` | Automated findings, environment details, file hashes, and review status |

To author a new document, copy `assets/starter.html` from the Skill into your working directory. Keep its `<!-- EDITORIAL_STYLE -->` marker and use one `data-page` element per page. Follow the [components guide](skills/design-olive-editorial/references/components.md) and [layout guidance](skills/design-olive-editorial/references/layout-selection.md).

### Complete the visual review

A successful render leaves the report at **`awaiting_visual_review`**. Read `qa.json`, resolve any diagnostics, and open every final page image at a readable scale. Check the actual PDF when it is part of the delivery. Inspect typography, wrapping, annotation fit, alignment, density, and footer clearance against the included visual references.

After inspection, record the pages you actually viewed and a note describing what you observed. For the one-page brief:

```bash
python skills/design-olive-editorial/scripts/review.py \
  --report "$PWD/build/project-brief/qa.json" \
  --pages 1 \
  --note "<replace with your observations from inspecting the final page>"

python skills/design-olive-editorial/scripts/review.py \
  --check --report "$PWD/build/project-brief/qa.json"
```

Replace the placeholder note before running the command. Use `--pages 1,2` for an inspected two-page output. The script records an attestation and checks that it belongs to the current files; it does not view images or perform visual judgment. Changing the output requires a new render and a new review. See the [visual review guide](skills/design-olive-editorial/references/visual-qa.md).

## Scope and reproducibility

The validated workflow is **static HTML → PDF and PNG**, exercised by the three bundled compositions and five reference pages on Linux. The Skill also describes how to carry the design into other formats, but native DOCX/PPTX exports, responsive applications, and accessibility conformance require their own implementation and validation.

The renderer records package and browser details in `qa.json`. Rendering can vary with Chromium, operating system, or dependency versions. Repeatable output is scoped to a matching environment; the included version ranges are not a locked cross-platform build. File hashes protect the correspondence between a review record and its exports, rather than proving visual quality.

## Repository guide

| Location | Contents |
| --- | --- |
| `skills/design-olive-editorial/SKILL.md` | Agent instructions and workflow |
| `skills/design-olive-editorial/references/` | Design rules, layout guidance, review criteria, and approved previews |
| `skills/design-olive-editorial/assets/` | Tokens, CSS, starter, examples, fonts, and conceptual icons |
| `skills/design-olive-editorial/scripts/` | Style compilation, asset handling, rendering, and review helpers |
| `scripts/` and `.github/workflows/` | Public-package checks and three-example rendering checks; visual approval stays manual |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Expectations for changes and visual evidence |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | Font origins and dependency licensing |

## License and provenance

Original project code, documentation, and example material are released under the [MIT License](LICENSE). Bundled Newsreader and Instrument Sans font files retain the **SIL Open Font License 1.1**. Runtime packages and Chromium retain their own licenses; see [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Olive Editorial is an independent, AI-assisted project. The font pairing is an intentional design choice. The examples and conceptual icon artwork were created for this project. No agent vendor or font author endorses this repository.
