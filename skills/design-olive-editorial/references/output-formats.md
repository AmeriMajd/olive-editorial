# Output-specific generation

The approved examples validate static editorial HTML, PDF, and PNG. Other formats can carry the same visual system, but their actual export and interaction behavior require their own checks. Deliver the user's requested format; do not substitute a screenshot for editable content without agreement.

## HTML artboards

Start from `assets/starter.html`. Keep `<!-- EDITORIAL_STYLE -->` for the renderer to inject the shared stylesheet and font assets. Put each exported page inside an element with `data-page`. Use `data-footer` for the protected footer area and `data-qa-boundary` where a local block must contain its text.

Author complete content and format-specific layout rules around the shared components. Keep text as live HTML and precise graphics as SVG. Do not turn a complete approved screenshot into the new page's background.

Use one page size per source document. For a deliverable requiring different page sizes, render the sections separately and combine only the reviewed outputs with appropriate document tooling. Use fixed artboards for a fixed editorial deliverable; do not describe them as a responsive application.

Run from the Skill directory, using absolute paths for the source and output directory:

```bash
python scripts/render.py /absolute/path/source.html --out /absolute/path/rendered
```

The helper produces self-contained `artifact.html`, `artifact.pdf`, page PNGs, and `qa.json`. Keep source content, custom styles, and required assets local and resolvable. Do not leave dependencies on temporary signed URLs or unavailable network fonts.

## PDF

Choose the intended paper or artboard dimensions first. Use the browser render for the supported HTML workflow; retain live selectable text and vector diagrams wherever possible. Inspect the PDF's actual page count, reading order, page breaks, margins, and footer separation.

Review the exported PDF pages, not only the source HTML. Check that the chosen fonts survived export and that a nominal page size did not create an extra blank page. If combining reviewed sections, inspect the combined result for order, orientation, and missing pages.

For a print-oriented document, assess physical text size on the intended page. Increasing raster resolution does not increase the physical readability of a tiny type size.

## PNG and other raster delivery

Use rendered output at the required pixel dimensions. The default 2× rendering scale provides a higher-resolution raster while preserving the authored composition. Select another scale only to meet the actual delivery requirements.

Inspect the image at its likely display size as well as at a closer view. Confirm the crop, thin rules, small text, antialiasing, and separation between annotation strips. Do not add artificial grain, blur, compression, or texture to imitate screenshot quality.

## Native presentation or word-processing files

Use the relevant format's creation workflow and tools when the user requests editable PPTX or DOCX. Apply named text styles, palette roles, spacing, and real font weights from this system. Preserve live text, tables, and diagrams where the format supports them.

For slides, give each slide a clear communication purpose and use a readable presentation-scale hierarchy; a poster shrunk to a slide is not a validated adaptation. For word-processing files, use paragraph styles and intentional pagination rather than positioning every paragraph as an image.

Render the actual native file through a compatible application or export engine and inspect every resulting page or slide. Check font availability and embedding support. Resolve substitution before claiming visual fidelity; disclose any unavoidable format limitation. The approved static prototypes do not establish that a native-format export already works.

## Responsive sites and application interfaces

Use the existing project workflow when the user asks for an interface. Carry the font roles, warm surface, olive anchor, restrained rules, and annotation behavior into the actual components. Give controls clear affordances, visible focus, and legible states; reserve serif typography for the editorial hierarchy.

Reflow content at widths where its columns stop being readable. Review at relevant narrow, medium, and wide viewports with real content. Test required keyboard behavior, forms, state changes, and navigation in the actual application. Treat functional colors and boundaries separately from the decorative pastel palette.

Do not claim that the static HTML renderer certifies responsive behavior, accessibility, or production interaction quality. Use the interface's own build and testing tools as well as visual review.

## Delivery

Complete the review gate in `references/visual-qa.md` after the final render. Save finished user deliverables through the available file-storage workflow. Keep the editable source when useful, and provide the requested final artifact with a short explanation of its structure and any material limitation.
