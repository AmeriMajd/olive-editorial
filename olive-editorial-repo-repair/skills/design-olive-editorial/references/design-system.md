# Validated design system

Use `assets/tokens.json` and `assets/editorial.css` as the executable definitions. Use the portrait-free images listed in `references/approved-examples.md` as the visual reference. The user approved this font pairing and restrained hierarchy; do not revert to the earlier heavier font trial. The approved font choices are not an identification of the original screenshot's exact fonts.

## Identity and freedom

| Preserve | Adapt to the content |
| --- | --- |
| Newsreader for display and important headings; Instrument Sans for reading text, labels, and data | Page orientation, column count, heading depth, and medium-appropriate sizes |
| Regular reading text with selective semibold emphasis | Which short phrase earns emphasis; whether an opening needs emphasis at all |
| Warm ivory surface, olive anchor, dark readable text | Olive field placement and area; a large banner is optional |
| Continuous surfaces organized by space and thin rules | Number of sections, rows, pages, and diagrams |
| Pale annotations fitted to actual text lines | Annotation placement, frequency, and chosen accent hues |
| Restrained conceptual illustration when it helps meaning | Relevant subjects and symbols; omit imagery when it adds nothing |
| Deliberate alignment and flat surface treatment | The composition and its density |

Do not treat six steps, a 4:5 canvas, two text columns, or an icon rail as identity requirements. Exclude the reference person's image, its recreation, its backing component, the full screenshot containing it, and any hidden embedded copies.

## Typography

| Role | Bundled CSS family | Weight | Canonical size / leading |
| --- | --- | ---: | ---: |
| Display title | `OE Newsreader Display` | 400 | 55 / 52 |
| Selected display phrase | `OE Newsreader Display` | 600 | Inherit title size |
| Compact section heading | `OE Newsreader Text` | 600 | 22 / 23 |
| Reading explanation | `OE Instrument Sans` | 400 | 17 / 20 |
| Highlighted example | `OE Instrument Sans` | 400 | 17 / 24.5 |
| Small label | `OE Instrument Sans` | 500 | 14 / 18 |
| Footer | `OE Instrument Sans` | 400 | 14.5 / 18 |

These values are canonical CSS-pixel starting points for an 800 × 1000 artboard. Keep them when reproducing that scale; establish an appropriate physical or screen scale for other formats. The landscape and multipage examples show approved adjustments to the composition, not a second font personality.

Use the actual bundled font faces. Preserve `font-synthesis: none`. Do not accept a fallback font as a completed result. Check coverage for the requested language; do not infer that every script is supported by the selected Latin fonts.

Keep ordinary sentences, examples, quotations, and statistical values at 400. Use 600 for headings and short meaningful emphasis. Do not increase body weight because the text has a colored highlight, and do not make a full paragraph semibold. Use sentence case unless the content requires another capitalization. Let size, position, spacing, and reading order do most of the hierarchy work.

Use compact leading for short headings and more open leading for sustained prose. Resolve awkward wrapping by adjusting available measure, grouping, or pagination before reducing type sizes. Do not horizontally scale letters or copy English line breaks into a translation.

## Color roles

| Role | Value | Use |
| --- | --- | --- |
| Paper | `#FAF9F5` | Main reading surface |
| Olive | `#798C5E` | Primary identity field or accent |
| Deep olive | `#66764F` | Small inverse text on an olive field; stronger olive text |
| Ink | `#1F1E1A` | Headings, examples, essential text |
| Body | `#5D5C58` | Explanatory text |
| Muted | `#706F69` | Secondary metadata and footer text |
| Rule | `#E7E6E1` | Decorative separators |
| Sage / blue / peach | `#E2E6D8` / `#DEE3E8` / `#EFDFD4` | Text annotations and matched illustration details |
| Lavender / mint / rose | `#E0DFE3` / `#D9E2DD` / `#EDE0E5` | Text annotations and matched illustration details |

Use dark text on pale annotations. Reuse an accent consistently for a concept; do not use all six colors unless the content calls for six distinctions. Keep editorial accents separate from application success, warning, and error semantics.

For new outputs, place small inverse text on deep olive or move it to paper. Paper on the lighter olive is approximately 3.48:1, while paper on deep olive is approximately 4.67:1. Assess contrast at the intended delivery size, not at a zoomed preview. The [W3C contrast criterion](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html) defines the ordinary- and large-text thresholds; palette checks alone do not establish full accessibility compliance.

## Spacing and components

Start with a spacing utility set of 4, 8, 12, 16, 24, 32, 48, and 64. Treat this as an authoring aid rather than a recovered source grid. The canonical outer margin is 42; its two main text gutters are 22. Adapt margins to the medium while maintaining coherent anchors.

- **Introduction:** one dominant title, optional label and short supporting statement. Compose a complete text-led opening; reserve no empty portrait slot.
- **Concept block:** heading, explanation, and an optional associated example or illustration. Grow the block with its content.
- **Annotation:** regular dark text, approximately 5 px horizontal inset, 2 px corners, no border or shadow. Fragment the background with each wrapped line and preserve a visible gap between strips. Align nearby labels with the text start, not the outer background edge. Use quotation marks only for actual quotations or example wording.
- **Ruled region:** one shared paper surface with approximately 1 px decorative separators. Strengthen a boundary only when it carries essential information.
- **Table:** clear labels, aligned columns, explicit units, restrained rules, and no unnecessary cell fills. Give numbers appropriate alignment and preserve all facts.
- **Scope note:** small readable sans text aligned with the content it qualifies. Give it space; never compress it into the footer to make a page fit.

## Prohibited defaults

Avoid all-sans heading substitution, medium-weight body text, indiscriminate bold, exaggerated headline scale, decorative all caps, gradients, glass, shadows, texture, pill labels, rounded-card grids, oversized colored icon fills, and full-column pastel panels substituted for text-fitted highlights. Do not preserve compression blur or screenshot borders. Do not force the reference's topic, person, numbering, or exact layout into unrelated work.
