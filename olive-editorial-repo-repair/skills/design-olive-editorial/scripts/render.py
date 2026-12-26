#!/usr/bin/env python3
"""Render static, self-contained editorial pages and write conservative QA evidence.

Success means awaiting_visual_review, never visual approval.  The same print-media
layout supplies measurements, PDF pages, and PNGs.  Network access and authored
scripts are disabled.  No remote assets are fetched.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import math
import os
import re
import sys
import tempfile
import unicodedata
from pathlib import Path
from typing import Any

from pypdf import PdfReader, PdfWriter
from pypdf.generic import ArrayObject, ByteStringObject
import tinycss2
from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True

from assets import ALLOWED_FONTS, SKILL_ROOT, AssetCompiler, CompileError
from integrity import SCHEMA, file_record, write_json


GEOMETRY_SCRIPT = Path(__file__).with_name("geometry.js")
EXPORT_NAMES = re.compile(r"page-[0-9]{2,}\.png\Z")
NO_MOTION = """
*,*::before,*::after{animation:none!important;transition:none!important;caret-color:transparent!important}
html{scroll-behavior:auto!important}body{font-synthesis:none}
"""
SCOPES = [
    "Geometry is measured in Chromium print media, with 1 CSS px tolerance for axis-aligned element and text Range rectangles.",
    "Text is checked against page border boxes and explicit data-qa-boundary border boxes; numerical text checks do not measure exact glyph-ink shapes.",
    "Frame checks respect clipping inside a page for non-text element boxes; text extending into any explicit boundary or outside its page still fails.",
    "Footer protection checks positive horizontal and vertical intersections with text, images, SVG viewports and measurable generated-content boxes; it excludes each footer's own content and ancestor layout boxes.",
    "Used text is checked against approved family/weight declarations, font cmap coverage, font loading, and Chromium CDP evidence of actual rendered fonts, including generated text when available.",
    "These checks do not establish visual hierarchy, readable contrast, exact ink clearance, balanced density, semantic correctness, or all possible content-to-content collisions. Every actual PNG requires visual inspection.",
    "Reproducibility is scoped to the recorded browser, operating environment and library versions. Font bytes are embedded; motion is disabled; PDF dates and document IDs are normalized.",
]


def error(code: str, message: str, **details: Any) -> dict[str, Any]:
    return {"code": code, "message": message, **details}


def launch_browser(playwright: Any, explicit: str | None) -> tuple[Any, str]:
    """Try the explicit choice, otherwise the Playwright executable, then /tmp."""
    configured = explicit or os.environ.get("EDITORIAL_BROWSER") or os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH")
    candidates = [configured] if configured else [playwright.chromium.executable_path, "/tmp/chromium"]
    attempts = []
    for candidate in dict.fromkeys(candidates):
        if not candidate:
            continue
        path = Path(candidate).expanduser()
        if not path.is_file() or not os.access(path, os.X_OK):
            attempts.append(f"{path}: absent or not executable")
            continue
        try:
            browser = playwright.chromium.launch(
                executable_path=str(path), headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage"],
                timeout=30000,
            )
            return browser, str(path.resolve())
        except BrowserError as exc:
            attempts.append(f"{path}: {str(exc).splitlines()[0]}")
    raise RuntimeError("Unable to launch Chromium. Supply --browser or EDITORIAL_BROWSER, or install Playwright's Chromium. Attempts: " + "; ".join(attempts))


def wait_for_assets(page: Any, compiler: AssetCompiler) -> dict[str, Any]:
    return page.evaluate("""async (images) => {
      const wait = async () => {
        await document.fonts.ready;
        const fonts = [];
        const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
        while(walker.nextNode()) {
          const node=walker.currentNode, el=node.parentElement;
          if(!node.textContent.trim() || el.closest('style,script,defs,head')) continue;
          const s=getComputedStyle(el);
          if(s.display==='none' || s.visibility==='hidden') continue;
          try {await document.fonts.load(s.fontStyle+' '+s.fontWeight+' '+s.fontSize+' '+s.fontFamily,node.textContent);}
          catch(e) {fonts.push(String(e));}
        }
        await document.fonts.ready;
        const decoded = await Promise.all(images.map(async (src) => {
          const image=new Image(); image.src=src;
          try {await image.decode();return {loaded:image.naturalWidth>0,width:image.naturalWidth,height:image.naturalHeight};}
          catch(e) {return {loaded:false,error:String(e)};}
        }));
        const html = await Promise.all([...document.images].map(async image => {
          try {await image.decode();return {loaded:image.complete && image.naturalWidth>0};}
          catch(e) {return {loaded:false,error:String(e)};}
        }));
        await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
        return {font_load_errors:fonts,decoded_assets:decoded,html_images:html};
      };
      return Promise.race([wait(),new Promise((_,reject)=>setTimeout(()=>reject(Error('Font/image loading exceeded 30 seconds.')),30000))]);
    }""", list(compiler.images.values()))


def font_family(value: str) -> str:
    # Computed families have no CSS escapes in our prescribed ASCII aliases.
    return value.split(",", 1)[0].strip().strip("\"'")


def glyph_is_required(character: str) -> bool:
    cp = ord(character)
    return not (unicodedata.category(character) in {"Cc", "Cf"} or 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF)


def _font_key(run: dict[str, Any]) -> tuple[str, int] | None:
    try:
        return font_family(run["family"]), int(run["weight"])
    except (KeyError, TypeError, ValueError):
        return None


def inspect_fonts(page: Any, observations: dict[str, Any], compiler: AssetCompiler) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    problems: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    pseudo_boxes: list[dict[str, Any]] = []
    cdp = page.context.new_cdp_session(page)
    cdp.send("DOM.enable")
    cdp.send("CSS.enable")
    dom = cdp.send("DOM.getDocument", {"depth": -1, "pierce": True})["root"]
    nodes: dict[int, dict[str, Any]] = {}
    def collect(node: dict[str, Any]) -> None:
        nodes[node["nodeId"]] = node
        for child in node.get("children", []) + node.get("pseudoElements", []):
            collect(child)
    collect(dom)
    selectors: dict[str, int] = {}
    for run in observations["text_runs"] + observations["pseudo_runs"]:
        selector = run["selector"]
        details = {"page": run["page"], "selector": selector}
        key = _font_key(run)
        if not key or key[0] not in ALLOWED_FONTS or key[1] not in ALLOWED_FONTS.get(key[0], {}):
            problems.append(error("unsupported_font", f"Unsupported computed font family or weight: {run['family']} {run['weight']}.", **details))
        if run["style"] != "normal":
            problems.append(error("unsupported_font_style", "No italic/oblique face is bundled; use normal style.", **details))
        face = compiler.faces.get(key) if key else None
        if key and key[0] in ALLOWED_FONTS and key[1] in ALLOWED_FONTS[key[0]] and face is None:
            problems.append(error("missing_font_face", f"No embedded face exists for {key[0]} {key[1]}.", **details))
        text = run.get("text")
        if text is None:
            # Computed content may also contain counters/attr(). CDP inspects
            # their actual font; literal strings additionally get cmap checks.
            text = "".join(token.value for token in tinycss2.parse_component_value_list(run.get("content", "")) if token.type == "string")
        if text and face:
            missing = sorted({ord(ch) for ch in text if glyph_is_required(ch) and ord(ch) not in face.cmap})
            if missing:
                problems.append(error("unsupported_glyph", "The requested embedded font has no cmap entry for visible text characters.", **details,
                    family=face.family, weight=face.weight, codepoints=[f"U+{cp:04X}" for cp in missing], characters="".join(chr(cp) for cp in missing)))
        if selector not in selectors:
            selectors[selector] = cdp.send("DOM.querySelector", {"nodeId": dom["nodeId"], "selector": selector})["nodeId"]
        parent = nodes.get(selectors[selector])
        target = None
        if parent:
            if "pseudo" in run:
                target = next((n for n in parent.get("pseudoElements", []) if n.get("pseudoType") == run["pseudo"]), None)
            else:
                children = parent.get("children", [])
                index = run["node_index"]
                if index < len(children) and children[index].get("nodeType") == 3:
                    target = children[index]
        if not target:
            if "pseudo" in run:
                # A computed empty generated style may have no painted pseudo node.
                continue
            problems.append(error("font_inspection_failed", "Chromium could not map a visible text node for actual-font inspection.", **details))
            continue
        try:
            actual = cdp.send("CSS.getPlatformFontsForNode", {"nodeId": target["nodeId"]})["fonts"]
        except BrowserError as exc:
            problems.append(error("font_inspection_failed", str(exc).splitlines()[0], **details))
            continue
        actual = [x for x in actual if x.get("glyphCount", 0) > 0]
        if "text" in run and not actual:
            problems.append(error("font_inspection_failed", "No actual font was reported for a visible text node.", **details))
        for font in actual:
            if not font.get("isCustomFont") or face is None or font.get("postScriptName") not in face.postscript_names:
                problems.append(error("actual_font_mismatch", "Chromium rendered a fallback or a different face from the requested approved font.", **details,
                    requested={"family": run["family"], "weight": run["weight"]}, actual=font))
        evidence.append({**details, "kind": run.get("pseudo", "text"), "requested_family": run["family"], "requested_weight": run["weight"], "actual_fonts": actual})
        if "pseudo" in run:
            try:
                model = cdp.send("DOM.getBoxModel", {"nodeId": target["nodeId"]})["model"]
                quad = model["border"]
                pseudo_boxes.append({**run, "rect": {"left": min(quad[0::2]), "right": max(quad[0::2]), "top": min(quad[1::2]), "bottom": max(quad[1::2])}})
            except BrowserError:
                # Some marker inline boxes have no independent CDP box model.
                pass
    cdp.detach()
    return problems, evidence, pseudo_boxes


def inspect_pseudo_geometry(boxes: list[dict[str, Any]], observations: dict[str, Any]) -> list[dict[str, Any]]:
    problems = []
    tolerance = observations["tolerance_css_px"]
    def outside(a: dict[str, float], b: dict[str, float]) -> bool:
        return a["left"] < b["left"]-tolerance or a["right"] > b["right"]+tolerance or a["top"] < b["top"]-tolerance or a["bottom"] > b["bottom"]+tolerance
    def intersects(a: dict[str, float], b: dict[str, float]) -> bool:
        return min(a["right"],b["right"])-max(a["left"],b["left"]) > tolerance and min(a["bottom"],b["bottom"])-max(a["top"],b["top"]) > tolerance
    for item in boxes:
        page = observations["pages"][item["page"]-1]
        details = {"page": item["page"], "selector": item["selector"] + "::" + item["pseudo"], "bounds": item["rect"]}
        if outside(item["rect"], page["rect"]):
            problems.append(error("generated_frame_overflow", "A measurable generated-content box extends beyond its page.", **details))
        for boundary in item["boundaries"]:
            if outside(item["rect"], boundary["rect"]):
                problems.append(error("generated_boundary_overflow", "Generated content extends beyond an explicit text boundary.", **details, boundary=boundary["selector"]))
        if not item["footer_member"] and not item["footer_ancestor"]:
            for footer in page["footer_rects"]:
                if intersects(item["rect"], footer["rect"]):
                    problems.append(error("generated_footer_intersection", "Generated content intersects a protected footer.", **details, footer=footer["selector"]))
    return problems


def export_css(width: float, height: float, count: int) -> str:
    return NO_MOTION + f"""
@page{{size:{width:.6f}px {height:.6f}px;margin:0}}
html,body{{margin:0!important;padding:0!important;width:{width:.6f}px!important;min-height:0!important;height:auto!important}}
[data-page]{{margin:0!important;break-before:auto!important;break-after:page!important;break-inside:avoid!important}}
[data-editorial-page-index="{count}"]{{break-after:auto!important}}
"""


def normalize_pdf(raw: Path, final: Path, html_digest: str, title: str) -> list[dict[str, Any]]:
    reader = PdfReader(str(raw))
    writer = PdfWriter(clone_from=reader)
    writer.metadata = None
    writer.add_metadata({"/Title": title, "/Creator": "Olive Editorial renderer", "/Producer": "Chromium / pypdf"})
    writer._ID = ArrayObject([ByteStringObject(bytes.fromhex(html_digest[:32])), ByteStringObject(bytes.fromhex(html_digest[32:]))])
    pages = [{"number": i+1, "width_pt": float(p.mediabox.width), "height_pt": float(p.mediabox.height), "text_characters": len(p.extract_text() or "")} for i, p in enumerate(reader.pages)]
    with final.open("wb") as stream:
        writer.write(stream)
    raw.unlink()
    return pages


def render(compiled: str, compiler: AssetCompiler, args: argparse.Namespace, stage: Path, report: dict[str, Any]) -> None:
    errors = report["automatic_checks"]["errors"]
    requests: list[str] = []
    console_errors: list[str] = []
    with sync_playwright() as playwright:
        browser, browser_path = launch_browser(playwright, args.browser)
        report["engine"] = {"browser": browser.version, "executable": browser_path, "scale": args.scale,
            "packages": {name: importlib.metadata.version(name) for name in ["playwright", "pypdf", "fonttools", "tinycss2"]}}
        try:
            context = browser.new_context(
                viewport={"width": 1280, "height": 1000}, device_scale_factor=args.scale,
                # Author scripts/handlers are rejected at compile time and CSP
                # forbids script execution. Keep the engine enabled so our CDP
                # diagnostics, animation-frame barrier, and timeouts can run.
                java_script_enabled=True, offline=True, service_workers="block",
                locale="en-US", timezone_id="UTC", color_scheme="light", reduced_motion="reduce",
            )
            def block(route: Any) -> None:
                requests.append(route.request.url[:300])
                route.abort("blockedbyclient")
            context.route("**/*", block)
            page = context.new_page()
            page.set_default_timeout(30000)
            page.on("pageerror", lambda exc: console_errors.append(str(exc)))
            page.on("console", lambda message: console_errors.append(message.text) if message.type == "error" else None)
            page.emulate_media(media="print")
            page.set_content(compiled, wait_until="load", timeout=30000)
            page.add_style_tag(content=NO_MOTION)
            wait_for_assets(page, compiler)
            dimensions = page.locator("[data-page]").evaluate_all("els => els.map(e => {const r=e.getBoundingClientRect();return {width:r.width,height:r.height}})")
            count = len(dimensions)
            report["page_count"] = count
            if count != compiler_page_count(compiled):
                errors.append(error("page_structure_changed", "Browser parsing changed the number of data-page elements; correct the HTML structure."))
            if not count or any(d["width"] <= 0 or d["height"] <= 0 for d in dimensions):
                raise RuntimeError("Every data-page must have positive computed width and height.")
            width, height = dimensions[0]["width"], dimensions[0]["height"]
            if not math.isfinite(width+height) or width > 20000 or height > 20000 or width*height*args.scale**2 > 100_000_000:
                raise RuntimeError("Page dimensions exceed the renderer limit (20,000 CSS px per edge; 100 megapixels per PNG).")
            if any(abs(d["width"]-width) > .25 or abs(d["height"]-height) > .25 for d in dimensions):
                errors.append(error("page_dimensions_mismatch", "All data-page elements in one HTML must have the same computed dimensions.", dimensions=dimensions))
            page.set_viewport_size({"width": math.ceil(width), "height": math.ceil(height)})
            page.locator("[data-page]").evaluate_all("els => els.forEach((e,i)=>e.setAttribute('data-editorial-page-index',String(i+1)))")
            page.add_style_tag(content=export_css(width,height,count))
            readiness = wait_for_assets(page, compiler)
            report["asset_loading"] = readiness
            for index, asset in enumerate(readiness["decoded_assets"]):
                if not asset["loaded"]:
                    errors.append(error("image_decode_failed", "An embedded image failed to decode.", asset=list(compiler.images)[index], details=asset))
            if any(not image["loaded"] for image in readiness["html_images"]):
                errors.append(error("image_decode_failed", "At least one HTML image did not finish decoding."))
            if readiness["font_load_errors"]:
                errors.append(error("font_load_failed", "Used font faces failed to load.", details=readiness["font_load_errors"]))
            final_html = page.content()
            (stage / "artifact.html").write_text(final_html + "\n", encoding="utf-8")
            observations = page.evaluate(GEOMETRY_SCRIPT.read_text(encoding="utf-8"))
            errors.extend(observations["errors"])
            final_dimensions = [{"width": p["rect"]["width"], "height": p["rect"]["height"]} for p in observations["pages"]]
            if any(abs(d["width"]-width) > .25 or abs(d["height"]-height) > .25 for d in final_dimensions):
                errors.append(error("unstable_page_dimensions", "Print export or viewport sizing changed page dimensions; use explicit, stable artboard dimensions.", before=dimensions, after=final_dimensions))
            if observations["body"]["weight"] != "400":
                errors.append(error("body_weight", "The body default must be weight 400; apply heavier weights only to selected text.", actual=observations["body"]))
            if any(f["status"] == "error" for f in observations["font_faces"]):
                errors.append(error("font_load_failed", "Chromium reports a failed font-face load.", faces=observations["font_faces"]))
            font_problems, actual_fonts, pseudo_boxes = inspect_fonts(page, observations, compiler)
            errors.extend(font_problems)
            errors.extend(inspect_pseudo_geometry(pseudo_boxes, observations))
            report["layout"] = {
                "tolerance_css_px": observations["tolerance_css_px"], "pages": observations["pages"],
                "text_nodes_checked": len(observations["text_runs"]), "generated_runs_checked": len(observations["pseudo_runs"]),
                "generated_boxes_measured": len(pseudo_boxes), "graphics_checked": len(observations["graphics"]),
            }
            report["fonts"] = {"embedded_faces": [face.summary() for _,face in sorted(compiler.faces.items())], "browser_faces": observations["font_faces"], "actual_runs": actual_fonts}
            raw_pdf = stage / ".artifact-raw.pdf"
            page.pdf(path=str(raw_pdf), width=f"{width}px", height=f"{height}px", prefer_css_page_size=True,
                print_background=True, display_header_footer=False, margin={"top":"0","right":"0","bottom":"0","left":"0"})
            pdf_pages = normalize_pdf(raw_pdf, stage / "artifact.pdf", file_record(stage / "artifact.html")["sha256"], page.title())
            report["pdf"] = {"page_count": len(pdf_pages), "pages": pdf_pages}
            if len(pdf_pages) != count:
                errors.append(error("pdf_page_count", "Exported PDF page count differs from the number of data-page artboards.", expected=count, actual=len(pdf_pages)))
            for pdf_page in pdf_pages:
                if abs(pdf_page["width_pt"]-width*.75) > .8 or abs(pdf_page["height_pt"]-height*.75) > .8:
                    errors.append(error("pdf_page_dimensions", "PDF page dimensions differ from the measured artboard.", page=pdf_page["number"], dimensions=pdf_page))
            report["pages"] = []
            for index in range(count):
                name = f"page-{index+1:02d}.png"
                page.locator("[data-page]").nth(index).screenshot(path=str(stage / name), animations="disabled", caret="hide", timeout=30000)
                report["pages"].append({"number": index+1, "png": name, "width_css_px": final_dimensions[index]["width"], "height_css_px": final_dimensions[index]["height"]})
            if requests:
                errors.append(error("blocked_asset_request", "The browser attempted an unresolved resource request; every asset must be embedded.", urls=sorted(set(requests))))
            if console_errors:
                errors.append(error("browser_error", "Chromium reported an error while rendering.", details=sorted(set(console_errors))))
            context.close()
        finally:
            browser.close()


def compiler_page_count(compiled: str) -> int:
    # Use an HTML parser to avoid counting strings or CSS attribute selectors.
    from html.parser import HTMLParser
    class Counter(HTMLParser):
        def __init__(self) -> None:
            super().__init__(); self.count = 0
        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            self.count += int(any(name == "data-page" for name,_ in attrs))
        handle_startendtag = handle_starttag
    counter=Counter(); counter.feed(compiled)
    return counter.count


def publish(stage: Path, out: Path, report: dict[str, Any]) -> None:
    out.mkdir(parents=True, exist_ok=True)
    names = {"artifact.html", "artifact.pdf", "qa.json"} | {p.name for p in stage.iterdir() if EXPORT_NAMES.fullmatch(p.name)}
    # Clear only managed export names. An unsuccessful attempt cannot leave an
    # earlier successful PDF/page beside its fresh failure report.
    managed = {p.name for p in out.iterdir() if p.name in {"artifact.html", "artifact.pdf", "qa.json"} or EXPORT_NAMES.fullmatch(p.name)}
    for name in sorted(managed | names):
        target = out / name
        if target.is_symlink() or (target.exists() and not target.is_file()):
            raise RuntimeError(f"Refusing to replace a nonregular output: {target}")
    for name in sorted(managed | names):
        target = out / name
        source = stage / name
        if source.is_file():
            os.replace(source,target)
        elif target.exists():
            target.unlink()
    write_json(out / "qa.json", report)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Standalone authored HTML with exactly one EDITORIAL_STYLE marker.")
    parser.add_argument("--out", required=True, type=Path, help="Output directory outside the installed Skill resources.")
    parser.add_argument("--browser", help="Chromium executable; otherwise EDITORIAL_BROWSER, PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH, Playwright, then /tmp/chromium.")
    parser.add_argument("--scale", default=2.0, type=float, help="PNG pixels per CSS pixel; default 2.")
    parser.add_argument("--asset-root", action="append", type=Path, default=[], help="Additional explicitly allowed local asset directory; repeatable.")
    parser.add_argument("--self-contained", action="store_true", help="Audit an existing fully styled HTML instead of injecting common CSS; approved OE fonts and all other checks still apply.")
    args = parser.parse_args(argv)
    if not math.isfinite(args.scale) or args.scale <= 0 or args.scale > 4:
        parser.error("--scale must be greater than zero and at most 4.")
    args.input = args.input.expanduser().resolve()
    args.out = args.out.expanduser().resolve()
    if args.out.is_relative_to(SKILL_ROOT):
        parser.error("Render outputs must be outside the installed Skill directory.")
    if args.input == args.out / "artifact.html":
        parser.error("Choose a different output directory so the source HTML is not overwritten.")
    if not args.input.is_file():
        parser.error("The input HTML does not exist or is not a regular file.")
    report: dict[str, Any] = {
        "schema": SCHEMA, "status": "needs_correction", "source": {"path": str(args.input), **file_record(args.input)},
        "mode": "existing_self_contained" if args.self_contained else "shared_css",
        "automatic_checks": {"passed": False, "errors": [], "warnings": []},
        "page_count": 0, "pages": [], "artifacts": {}, "visual_review": None, "check_scope": SCOPES,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".editorial-render-",dir=args.out.parent) as temporary:
        stage = Path(temporary)
        try:
            compiler = AssetCompiler(args.input,args.asset_root)
            compiled = compiler.compile(self_contained=args.self_contained)
            (stage / "artifact.html").write_text(compiled+"\n",encoding="utf-8")
            report["embedded_assets"] = sorted(compiler.assets.values(),key=lambda asset:(asset["mime"],asset["sha256"]))
            render(compiled,compiler,args,stage,report)
        except (CompileError, BrowserError, OSError, RuntimeError, ValueError) as exc:
            report["automatic_checks"]["errors"].append(error("render_failed",str(exc)))
        for file in sorted(stage.iterdir()):
            if file.name in {"artifact.html","artifact.pdf"} or EXPORT_NAMES.fullmatch(file.name):
                report["artifacts"][file.name]=file_record(file)
        required={"artifact.html","artifact.pdf"} | {f"page-{n:02d}.png" for n in range(1,report["page_count"]+1)}
        if not report["page_count"] or not required.issubset(report["artifacts"]):
            report["automatic_checks"]["errors"].append(error("incomplete_exports","The complete HTML/PDF/PNG export set was not produced."))
        passed=not report["automatic_checks"]["errors"]
        report["automatic_checks"]["passed"]=passed
        report["status"]="awaiting_visual_review" if passed else "needs_correction"
        try:
            publish(stage,args.out,report)
        except (OSError,RuntimeError,ValueError) as exc:
            print(f"Could not publish render results: {exc}",file=sys.stderr)
            return 2
    print(json.dumps({"status":report["status"],"pages":report["page_count"],"errors":len(report["automatic_checks"]["errors"]),"report":str(args.out/"qa.json")},sort_keys=True))
    for problem in report["automatic_checks"]["errors"][:12]:
        print(f"{problem['code']}: {problem['message']}",file=sys.stderr)
    return 0 if report["automatic_checks"]["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
