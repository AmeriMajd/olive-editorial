---
name: design-olive-editorial
description: Create, redesign, render, and visually review editorial guides, briefs, reports, infographics, PDFs, PNGs, and static HTML in the Olive Editorial visual language. Use when the user names this skill or requests its olive-and-ivory style with Newsreader headings, Instrument Sans body text, restrained emphasis, and fitted pastel annotations. Preserve the system across new content and structures; honor a different explicitly requested brand or style.
---

# Olive Editorial

Compose for the user's content using the bundled fonts, tokens, and components. The reference examples establish visual quality and relationships; choose each new structure from the information it needs to communicate.

## Preserve the identity

- Use **Newsreader Regular 400** for display text and **Semibold 600** for section headings and meaningful short emphasis.
- Use **Instrument Sans Regular 400** for reading copy, highlighted examples, and statistical values; use **Medium 500** for small labels. Avoid global medium or bold treatments.
- Keep the warm ivory reading surface, olive anchor, dark readable ink, thin rules, and flat treatment. Use deep olive for ordinary light text on an olive field.
- Fit pastel annotations to actual text lines, with narrow interline gaps. Align nearby labels to the text, allowing the highlight to extend beyond it.
- Preserve deliberate alignment, content-appropriate density, and useful negative space. Add conceptual illustrations only when they help explain the subject.
- Do not add portraits by default. Omit portrait-backing components and empty portrait slots; keep unrequested portrait assets out of sources and exports, including hidden or embedded copies.

Keep a bundled example's dimensions and role sizes when making a limited revision to it. For new media, adapt sizes and composition to actual reading conditions while maintaining the type roles and restrained weight hierarchy. Do not shrink a whole poster into a mobile interface or presentation slide.

## 1. Establish the content and output

Read the supplied material. Determine the audience, purpose, required content, format, dimensions or paper size, language, and editability needs from the request and context. Ask only for missing information that materially changes the result; make reversible layout decisions autonomously.

Preserve facts, qualifications, labels, quantities, and attribution. Do not import fictional sample content into a real project, invent data to populate a component, or impose a numbered sequence on unordered material.

Retain an existing project's toolchain and delivery workflow. For native documents or interactive interfaces, also read [output-formats.md](references/output-formats.md) and use the appropriate format tools.

## 2. Inspect the references and choose a structure

Read [design-system.md](references/design-system.md) and inspect the [project brief](references/approved-visuals/01-project-brief.png). Consult [approved-examples.md](references/approved-examples.md) and inspect all pages of the closest additional example when working on a comparison, process, or substantial multipage composition.

Read [layout-selection.md](references/layout-selection.md). Organize the information by its relationships: paired guidance, narrative, comparison, process, responsibilities, or a combination. Choose columns, orientation, page count, and olive-field placement accordingly.

Use the canonical headline, heading, and body scale as a starting relationship. Expand, reflow, or paginate dense content before reducing reading text. Keep examples with their explanations.

## 3. Compose with reusable resources

For static HTML/PDF/PNG, copy `assets/starter.html` into the project's working directory and replace its placeholders. Keep the literal `<!-- EDITORIAL_STYLE -->` marker. Use [components.md](references/components.md), add necessary composition-specific CSS, and use one `data-page` artboard per page. Mark real footers with `data-footer`; use `data-qa-boundary` for containers whose text must fit within their bounds.

`assets/tokens.json` defines colors, type roles, spacing, and shape values. `assets/editorial.css` is generated from those tokens and `assets/components.css`; do not maintain a separate palette or font declaration set. Check consistency from the skill directory:

```bash
python scripts/compile_styles.py --check
```

Keep text live and selectable. Use the actual font faces; do not simulate bold, stretch glyphs, or silently accept system-font fallback. Verify glyph coverage for the requested language and resolve missing coverage explicitly.

Follow [illustration.md](references/illustration.md) for imagery. Use accurate SVG or plotting tools for precise diagrams and data. Use an available image-generation tool for new conceptual imagery when needed; keep document text live. Retain an explicitly requested illustration workflow.

## 4. Render the actual output

Resolve the skill directory and run its render helper using absolute input/output paths. Keep generated artifacts outside the installed skill. Use one page size per HTML source; render mixed-size sections separately.

```bash
python scripts/render.py /absolute/path/source.html --out /absolute/path/rendered
```

Use `--browser /absolute/path/to/chromium` for an existing compatible browser and `--scale` for a required raster resolution. Consult `requirements.txt` for runtime dependencies. Keep the bundled fonts when resolving setup problems.

Read the emitted `qa.json`. Resolve reported asset, font, glyph, page-count, overflow, and footer problems. A successful render is **awaiting visual review**.

## 5. Inspect, correct, and record the review

Follow [visual-qa.md](references/visual-qa.md). Open **every actual rendered page image** with a visual inspection tool. Compare typography, weight balance, color roles, alignment, wrapping, annotations, density, and reading flow with the relevant reference. Inspect dense regions at readable scale. Also review the actual PDF or native export when that is the requested format.

Correct the authored source, rerender, and inspect the affected result after each correction. Diagnostics alone cannot establish visual quality. After viewing all final pages and correcting identified issues, record the real page numbers and concise observable findings:

```bash
python scripts/review.py --report /absolute/path/rendered/qa.json --pages 1,2 --note 'Both final pages inspected; type hierarchy, annotation wrapping, table alignment, and footer clearance are clean.'
python scripts/review.py --check --report /absolute/path/rendered/qa.json
```

Replace the sample page list and note with the actual review. File hashes tie review to the rendered HTML, PDF, and PNGs. Later changes require rerendering and renewed inspection. Never use this command to bypass failed diagnostics or substitute for viewing the output.

For native files and responsive interfaces, also complete format-specific export and interaction checks. The static helper does not certify native export, accessibility, or application behavior.

## 6. Deliver the reviewed artifact

Deliver the reviewed final result in the requested format, with editable source when useful. Follow the host environment's file-storage and delivery workflow. Keep reviewed working artifacts intact; use delivery copies if a saving process rewrites files. Briefly explain the composition, material changes, and any real limitation. Do not claim automatic visual approval or invent a fidelity score.

## Resource map

| Resource | Read or use it for |
| --- | --- |
| [Design system](references/design-system.md) | Identity, measurable values, variation, and anti-patterns |
| [Layout selection](references/layout-selection.md) | Content-driven composition and adaptation |
| [Components](references/components.md) | Reusable HTML/CSS structures and page hooks |
| [Illustration](references/illustration.md) | Optional symbols, precise diagrams, and imagery |
| [Output formats](references/output-formats.md) | HTML, PDF, raster, native files, and interfaces |
| [Visual QA](references/visual-qa.md) | Inspection, correction, and release workflow |
| [Reference examples](references/approved-examples.md) | Three editable compositions and five reference pages |
| `assets/tokens.json`, `assets/editorial.css` | Encoded visual properties and shared implementation |
| `assets/starter.html`, `assets/examples/` | Blank starting document and editable examples |
| `assets/fonts/`, `assets/icons/` | Real font faces, font licenses, and optional concept symbols |
