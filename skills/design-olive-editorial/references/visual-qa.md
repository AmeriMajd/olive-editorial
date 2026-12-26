# Visual quality gate

Every generated deliverable must be rendered, viewed, corrected if necessary, and reviewed again before delivery. Automated diagnostics support this process; they cannot decide whether the typography, balance, or visual identity is convincing.

## Render and inspect

1. Render the actual authored artifact using `scripts/render.py` for HTML-based output or the appropriate native-format export engine.
2. Read `qa.json`. Resolve missing assets, unavailable fonts, unsupported glyphs, content overflow, footer conflicts, and page-count problems before considering the output complete.
3. Open every rendered page or slide image. Inspect at normal reading size, then zoom into dense regions, labels, annotations, and the closest alignments.
4. Compare the output with the approved visual example most relevant to its composition. Compare type roles, weight balance, palette roles, annotation behavior, and alignment discipline; do not require identical placement.
5. Correct the source. Render again after any content, typography, spacing, asset, or layout change, and inspect the resulting pages again.
6. Record review only after the final images have actually been viewed and all identified issues have been corrected.

Do not describe an unrendered source or a placeholder preview as visually reviewed. If rendering or inspection is unavailable, report the limitation and do not claim final quality approval.

## Review checklist

| Check | Look for | Correct by |
| --- | --- | --- |
| Font identity | Expected Newsreader and Instrument Sans faces; no fallback or missing glyph | Load the bundled face, resolve coverage, then rerender |
| Weight hierarchy | Regular body and examples; restrained semibold headings and emphasis | Remove global medium/bold overrides and redundant emphasis |
| Scale | Clear title, heading, body, and metadata relationships at delivery size | Adjust the role or composition rather than shrinking everything |
| Wrapping | Awkward title breaks, isolated words, cramped compact headings | Adjust measure, grouping, or pagination; preserve meaning |
| Alignment | Shared text anchors, stable gutters, consistent table columns | Align optical/text starts; retain intentional annotation overhang |
| Annotation | Background follows each line, regular dark text, visible interline gaps | Fix inline fragmentation, padding, line height, or wrapping |
| Density | Crowded rows, excess empty placeholders, weak reading order | Reallocate space, remove unnecessary decoration, or add a page |
| Edges and flow | Clipping, overflow, footer intrusion, unexpected page breaks | Grow or paginate regions and reserve footer clearance |
| Color and contrast | Correct roles and readable small text | Use deep olive for small inverse text or move reading text to paper |
| Diagrams and data | Correct labels, units, connectors, values, and relationships | Repair the deterministic graphic or table; verify the source facts |
| Illustration | Consistent thin contours, restrained fill, meaningful placement | Scale optically, simplify, replace, or omit an unhelpful symbol |
| Excluded material | Reference portrait, backing, old screenshots, hidden portrait assets | Remove the asset and its embedded bytes from source and package |

Review content as well as geometry. A page can fit perfectly while omitting a qualification, copying fictional sample data into a real report, or presenting an unclear sequence.

## Record the completed review

After viewing every PNG emitted for the final artifact, run:

```bash
python scripts/review.py --report /absolute/path/rendered/qa.json --pages 1,2,3 --note 'All three final pages inspected; headings, table spacing, annotations, and footer clearances are clean.'
python scripts/review.py --check --report /absolute/path/rendered/qa.json
```

List the actual page numbers, not the example list above. Keep the note to observable findings. Never run the approval command as a substitute for viewing the pages or to bypass a failed diagnostic.

The review record is tied to the rendered files. A subsequent edit or export invalidates it; rerender and repeat the review. Keep diagnostics and review evidence with the working output so an old approval cannot be mistaken for the current result.

## Limits of the checks

Passing numerical checks does not establish visual fidelity, full accessibility, native-format correctness, or interactive behavior. The static renderer cannot verify every semantic relationship, optical alignment, illustration choice, or functional state. Use the additional medium-specific review described in `references/output-formats.md` when applicable.

Deliver only the reviewed final artifact. Do not expose incomplete drafts as the finished result or invent a numerical fidelity score.

Keep the reviewed working artifacts intact. For a delivery connector that rewrites local files while saving, submit copies after the release check; keep the original render and its review evidence as the verified working result.
