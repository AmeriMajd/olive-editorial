# Component contract

Load `assets/editorial.css` through `<!-- EDITORIAL_STYLE -->`. Treat the following structures as composable parts, not mandatory sections. Replace every bracketed placeholder and omit irrelevant components.

## Page and typography

Use one `data-page` element per fixed artboard. Give all pages in one render the same computed dimensions. `.oe-page` defaults to 800 × 1000; `.oe-page--landscape`, `--a4`, and `--wide` offer other starting dimensions. Override `--oe-page-width`, `--oe-page-height`, and `--oe-margin` in authored CSS when the medium requires it. Leave overflow visible so checks can detect excess content. Use `data-footer` on the actual footer and `data-qa-boundary` only on containers whose text must fit inside their bounds.

Use `.oe-display`, `.oe-section-title`, `.oe-compact-title`, and `.oe-subheading` for their semantic hierarchy. Standard headings already receive these roles. Keep `.oe-stat-grid` values regular. Use `.oe-label` for short labels, `.oe-caption` for secondary notes, and `.oe-prose` for longer reading. Change medium-specific sizes in local CSS; keep the font pairing and weight roles.

## Paired explanation and example

```html
<article class="oe-pair-row oe-pair-row--without-icon" data-qa-boundary>
  <div><h3>[A short instruction]</h3><p class="oe-compact-copy">[Explanation]</p></div>
  <p class="oe-example"><span class="oe-mark oe-mark--blue">[Associated example]</span></p>
</article>
```

For a meaningful icon, remove `oe-pair-row--without-icon` and add a 56 px `.oe-icon` cell before the instruction. Do not leave an empty icon rail. Grow rows with content; do not constrain an adapted guide to six rows or 111 px heights. Highlight only an actual quotation, example, principle, or useful annotation. The label aligns with text; the pale strip extends beyond it.

## Columns and statistics

Use `.oe-columns-2` or `.oe-columns-3` for parallel content. Override column proportions when roles differ. Use a `dl.oe-stat-grid` with grouped `dt` values and `dd` explanations for genuine numbers supplied by the user. Set `--oe-stat-columns` to the required count. Do not invent numbers to populate a row.

## Comparison and records

Use `table.oe-table` with a real `thead`, scoped `th`, and `tbody`. Define `colgroup` widths from the actual content. Use `.oe-numeric` for comparable numeric columns. Repeat headers when splitting a table across pages; do not clip rows or convert essential labels into decorative microtext.

## Workflow and checklist

Use an `ol.oe-flow` with `--oe-steps` for a short ordered flow; each item can contain a heading and explanatory paragraph. Add precise SVG connectors when they clarify the relationship. Longer or branching flows require a separately composed diagram, not a compressed row.

Use `ul.oe-checklist` with `<li><span class="oe-check-box" aria-hidden="true"></span><span>[Check]</span></li>` for a static checklist. A real interactive checkbox needs a native input and interaction/accessibility review.

## Olive fields and footer

`.oe-hero` uses deep olive so ordinary light text can remain legible. `.oe-olive-field` uses sampled olive; reserve it for qualifying large light display text or nontext decoration. Do not apply pale annotations as full-column panel backgrounds. `.oe-footer[data-footer]` has a fixed bottom anchor; maintain clearance above it or add a page.

## Icons

The optional original SVG symbols in `assets/icons/` illustrate a book, comparison, and branching flow. Use a relevant symbol at a small optical size and preserve its aspect ratio. New symbols follow `references/illustration.md`. Do not force icons into unrelated content.
