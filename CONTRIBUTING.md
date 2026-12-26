# Contributing

Contributions should make Olive Editorial easier to use, more reliable to render, or more adaptable while preserving its visual identity. Useful work includes clearer instructions, rendering fixes, meaningful diagnostics, accessible content structures, and original examples that exercise a new layout.

## Keep the design coherent

Preserve the [design system](skills/design-olive-editorial/references/design-system.md): Newsreader headings, Instrument Sans reading text, ivory and olive color roles, thin rules, fitted annotations, and regular body text with selective emphasis. Layouts should respond to the information they contain. A new example should add a useful composition rather than repeat an existing page with different words.

For a substantial change to typography, palette, component behavior, or supported output, describe the problem and show a small proposal before expanding it across the repository.

## Work locally

Follow the renderer setup in [README.md](README.md#set-up-the-renderer). Keep generated working files in `build/` or another directory outside the Skill package. Do not commit virtual environments, browser downloads, local caches, raw working reports, or personal documents.

The canonical style inputs are `assets/tokens.json` and `assets/components.css` inside the Skill. If those change, regenerate the shared stylesheet:

```bash
python skills/design-olive-editorial/scripts/compile_styles.py
python skills/design-olive-editorial/scripts/compile_styles.py --check
```

Avoid hand-editing generated `assets/editorial.css` without changing its source. Keep references relative so the whole Skill directory can be installed elsewhere.

## Verify what you change

Run the repository checks from its root:

```bash
python scripts/check_public_package.py
python scripts/smoke_examples.py --out "$PWD/build/examples"
```

The smoke check renders all three examples and verifies their diagnostics and expected page counts. It also confirms that unreviewed outputs cannot pass the delivery gate. It leaves every output awaiting actual visual review. The GitHub Actions workflow runs these checks and retains the resulting files for inspection; it never records visual approval automatically.

For changes to CSS, components, layout instructions, fonts, or rendering code, render the affected example compositions using the commands in the README. Shared design or renderer changes should be checked against all three examples. Inspect all final page images and the requested PDF export after the last change.

Automated diagnostics and visual review answer different questions:

| Evidence | What it establishes |
| --- | --- |
| Style consistency check | Generated CSS matches the canonical tokens and component source |
| Renderer diagnostics | Reported asset, font, glyph, geometry, and pagination checks pass |
| Actual inspection of rendered pages | The reviewer assessed visible typography, alignment, wrapping, density, and flow |
| `review.py --check` | A saved review record still matches the exported files |

A passing check or a recorded review cannot substitute for looking at the output. Do not mark a render reviewed until every listed page has actually been inspected. After a correction, rerender and inspect the changed result before recording review again.

For a behavior fix, include a focused regression check when it protects against a real failure. Documentation-only edits need valid links and accurate commands; they do not require new render tests unless the edit changes how the workflow is performed.

## Submit a useful pull request

Explain the problem, the change, and the resulting behavior. Include:

- The examples or inputs used to verify it, with Python, dependency, and Chromium versions when rendering is relevant.
- The diagnostics run and their results, separately from observations made during visual inspection.
- Before-and-after page images for visible changes, at a size that allows review.
- Any remaining limitation, platform assumption, or deliberately changed behavior.

Check screenshots and attachments for personal content, local paths, and metadata before posting them. Raw `qa.json` files can contain local paths. Keep working review records locally; share concise results and public-safe visual evidence in the pull request.

## Content and licensing

Use original or appropriately licensed assets. Retain required copyright and license notices, and document a new dependency's license in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Bundled fonts remain under OFL 1.1; preserve their licenses and review the applicable terms before changing font files.

Sample facts, budgets, schedules, and organizations must be clearly fictional unless supported by sources and permission for publication. Preserve qualifications and units. Never present fabricated sample values as measured findings.

State material AI assistance where it helps reviewers understand an asset's origin. Contributors remain responsible for checking content, code, rights, and the final rendered result.

Unless a contribution explicitly carries another compatible license, original contributions are submitted under the repository's [MIT License](LICENSE). Contributions must not imply affiliation with or endorsement by an agent vendor, a font project, or another third party.

## Report an issue

Provide the smallest public-safe source that reproduces the problem, the exact command, expected and observed behavior, and relevant versions. For a visual issue, include the affected page and describe the visible defect. Remove private content and machine-specific paths before sharing.
