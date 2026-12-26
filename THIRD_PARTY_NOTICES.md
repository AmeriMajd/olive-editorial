# Third-party notices

The repository's [MIT License](LICENSE) applies to its original code, documentation, examples, and project artwork. The font files and runtime dependencies below retain their respective licenses. This notice does not relicense them.

## Bundled fonts

The WOFF2 files in `skills/design-olive-editorial/assets/fonts/` are distributed under the **SIL Open Font License, Version 1.1**. Full copyright notices and license text accompany the font files:

| Family and files | Upstream attribution and source | Included license |
| --- | --- | --- |
| Newsreader — `newsreader-*.woff2` | Copyright 2020 The Newsreader Project Authors. [productiontype/Newsreader](https://github.com/productiontype/Newsreader) | [Newsreader_OFL.txt](skills/design-olive-editorial/assets/fonts/Newsreader_OFL.txt) |
| Instrument Sans — `instrument-sans-*.woff2` | Copyright 2022 The Instrument Sans Project Authors. [Instrument/instrument-sans](https://github.com/Instrument/instrument-sans) | [InstrumentSans_OFL.txt](skills/design-olive-editorial/assets/fonts/InstrumentSans_OFL.txt) |

The upstream source links above are recorded in the bundled copyright notices. Keep the font notices with redistributed font files, including fonts embedded in another software package. The OFL's conditions continue to apply to the fonts; using them in a document does not require that document's original content to use the OFL. Consult the included license for the complete terms and any modification or naming requirements.

Newsreader and Instrument Sans are deliberate font choices for this design system. Their inclusion does not establish the font identity of another work. The font authors do not endorse this repository.

## Renderer dependencies

Python packages are installed separately through [requirements.txt](skills/design-olive-editorial/requirements.txt); their source distributions and wheels are not bundled in this repository. The following primary licenses were checked against the installed packages' metadata and included license files, with upstream references linked below.

| Package | Inspected version | License | Role and upstream notice |
| --- | --- | --- | --- |
| Playwright for Python | 1.62.0 | Apache-2.0 | Browser automation. [Upstream LICENSE](https://github.com/microsoft/playwright-python/blob/main/LICENSE) |
| pypdf | 6.21.4 | BSD-3-Clause | PDF reading and normalization. [Upstream LICENSE](https://github.com/py-pdf/pypdf/blob/main/LICENSE) |
| fontTools | 4.61.1 | MIT, with separately licensed included material | Font metadata and glyph coverage. [LICENSE](https://github.com/fonttools/fonttools/blob/main/LICENSE) and [LICENSE.external](https://github.com/fonttools/fonttools/blob/main/LICENSE.external) |
| tinycss2 | 1.5.1 | BSD-3-Clause | CSS parsing. [Upstream LICENSE](https://github.com/Kozea/tinycss2/blob/main/LICENSE) |

fontTools' external notices include BSD-3-Clause material, Apache-2.0 material, and OFL font fixtures, among other attributions. Preserve its `LICENSE.external` alongside its main license if redistributing that package.

The inspected CPython environment also installed these transitive dependencies:

| Package | Inspected version | License | Upstream project |
| --- | --- | --- | --- |
| pyee | 13.0.1 | MIT | [jfhbrook/pyee](https://github.com/jfhbrook/pyee) |
| greenlet | 3.5.5 | MIT and PSF-2.0 | [python-greenlet/greenlet](https://github.com/python-greenlet/greenlet); both `LICENSE` and `LICENSE.PSF` apply |
| typing_extensions | 4.16.0 | PSF-2.0 | [python/typing_extensions](https://github.com/python/typing_extensions) |
| Brotli | 1.2.1 | MIT | [google/brotli](https://github.com/google/brotli) |
| zopfli | 0.4.3 | Apache-2.0 | [fonttools/py-zopfli](https://github.com/fonttools/py-zopfli) |
| webencodings | 0.6.1 | BSD-3-Clause | [CourtBouillon/webencodings](https://github.com/CourtBouillon/webencodings) |

On other Python implementations, the fontTools WOFF extra can select [brotlicffi](https://github.com/python-hyper/brotlicffi) instead of Brotli. Its [license is MIT](https://github.com/python-hyper/brotlicffi/blob/main/LICENSE); that alternative environment and its additional dependencies have not been validated here.

These tables describe the inspected environment, not a dependency lockfile or an exhaustive inventory of a future installation. Requirements use compatible version ranges, so selected versions and their dependencies can change. Consult the actual installed distributions and retain their notices when redistributing a runtime environment.

## Chromium and the Playwright driver

Chromium is downloaded separately by Playwright or supplied by the user. It is not included in this repository. Chromium's own code uses [BSD-style terms](https://chromium.googlesource.com/chromium/src/+/HEAD/LICENSE), and the browser includes [third-party components under their own licenses](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/adding_to_third_party.md).

Playwright's installed driver also contains runtime and third-party components with packaged notices. Retain the notices supplied with the actual Playwright and browser distributions if repackaging them. The MIT license for Olive Editorial does not apply to the entire browser and dependency stack.

## Project material and provenance

The sample compositions and conceptual icon artwork were created for Olive Editorial with AI assistance. Example organizations, schedules, quantities, and costs are fictional demonstration content. The project does not distribute another publisher's source document or claim ownership of an upstream font design.

Product and project names are used to identify software, compatibility paths, and sources. Olive Editorial is independent and is not affiliated with or endorsed by OpenAI, Anthropic, Microsoft, the Chromium project, or the font authors.
