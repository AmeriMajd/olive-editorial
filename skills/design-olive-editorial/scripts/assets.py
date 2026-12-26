"""Compile static editorial HTML without fetching assets or executing authored code.

Only files under the source directory, bundled assets, or explicit --asset-root
directories may be embedded.  CSS is parsed rather than rewritten with regexes.
"""
from __future__ import annotations

import base64
import hashlib
import html
import io
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from typing import Any
from urllib.parse import unquote, unquote_to_bytes, urlsplit
from xml.etree import ElementTree as ET

import tinycss2
from fontTools.ttLib import TTFont


SKILL_ROOT = Path(__file__).resolve().parents[1]
ASSET_ROOT = SKILL_ROOT / "assets"
STYLE_MARKER = "<!-- EDITORIAL_STYLE -->"
ALLOWED_FONTS = {
    "OE Newsreader Display": {
        400: "newsreader-display-regular.woff2",
        600: "newsreader-display-semibold.woff2",
    },
    "OE Newsreader Text": {
        400: "newsreader-text-regular.woff2",
        600: "newsreader-text-semibold.woff2",
    },
    "OE Instrument Sans": {
        400: "instrument-sans-regular.woff2",
        500: "instrument-sans-medium.woff2",
        600: "instrument-sans-semibold.woff2",
    },
}
MIMES = {
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".webp": "image/webp", ".svg": "image/svg+xml",
    ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf",
    ".otf": "font/otf", ".css": "text/css",
}
IMAGE_MIMES = {v for v in MIMES.values() if v.startswith("image/")}
FONT_MIMES = {v for v in MIMES.values() if v.startswith("font/")}
MAX_ASSET_BYTES = 64 * 1024 * 1024
FORBIDDEN_TAGS = {
    "script", "iframe", "frame", "frameset", "object", "embed", "audio",
    "video", "canvas", "base", "foreignobject", "animate", "animatemotion",
    "animatetransform", "set", "discard",
}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
CSP = "default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"


class CompileError(ValueError):
    """An input cannot be made safely self-contained."""


def data_uri(payload: bytes, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(payload).decode("ascii")


def unpack_data_uri(value: str) -> tuple[str, bytes]:
    try:
        header, body = value[5:].split(",", 1)
        fields = header.split(";")
        mime = fields[0].lower()
        if not mime:
            raise CompileError("Data assets need an explicit MIME type.")
        if any(x.lower() == "base64" for x in fields[1:]):
            payload = base64.b64decode(re.sub(r"\s", "", body), validate=True)
        else:
            payload = unquote_to_bytes(body)
    except (ValueError, TypeError) as exc:
        raise CompileError("Malformed data URI.") from exc
    if len(payload) > MAX_ASSET_BYTES:
        raise CompileError("An embedded asset exceeds the 64 MiB per-asset limit.")
    return mime, payload


def _font_info(payload: bytes) -> dict[str, Any]:
    try:
        with TTFont(io.BytesIO(payload), lazy=False) as font:
            names: dict[int, set[str]] = {}
            for item in font["name"].names:
                try:
                    names.setdefault(item.nameID, set()).add(item.toUnicode())
                except (UnicodeDecodeError, LookupError):
                    continue
            return {
                "postscript_names": sorted(names.get(6, set())),
                "family_names": sorted(names.get(1, set()) | names.get(16, set())),
                "weight": int(font["OS/2"].usWeightClass),
                "variable": "fvar" in font,
                "cmap": set((font.getBestCmap() or {}).keys()),
            }
    except Exception as exc:
        raise CompileError(f"Invalid or unreadable font: {exc}") from exc


@dataclass
class Face:
    family: str
    weight: int
    style: str
    sha256: str
    postscript_names: list[str]
    family_names: list[str]
    cmap: set[int]

    def summary(self) -> dict[str, Any]:
        return {
            "family": self.family, "weight": self.weight, "style": self.style,
            "sha256": self.sha256, "postscript_names": self.postscript_names,
            "family_names": self.family_names, "mapped_codepoints": len(self.cmap),
        }


class AssetCompiler:
    def __init__(self, source: Path, extra_roots: list[Path] | None = None):
        self.source = source.resolve()
        self.roots = [self.source.parent, ASSET_ROOT.resolve()]
        self.roots += [p.resolve(strict=True) for p in (extra_roots or [])]
        if any(not p.is_dir() for p in self.roots):
            raise CompileError("Every asset root must be an existing directory.")
        self.faces: dict[tuple[str, int], Face] = {}
        self.assets: dict[str, dict[str, Any]] = {}
        self.images: dict[str, str] = {}
        self._active: set[str] = set()
        self._url_cache: dict[tuple[str, str], str] = {}
        self._font_cache: dict[str, dict[str, Any]] = {}
        self._canonical: dict[tuple[str, int], dict[str, Any]] = {}

    def _path(self, value: str, base: Path) -> Path:
        parsed = urlsplit(value)
        if parsed.scheme or parsed.netloc or value.startswith("//"):
            raise CompileError(f"External or absolute asset URL is not allowed: {value[:180]}")
        if parsed.query:
            raise CompileError(f"Use a plain local asset path without a query string: {value[:180]}")
        path_text = unquote(parsed.path)
        if not path_text or "\x00" in path_text or "\\" in path_text or Path(path_text).is_absolute():
            raise CompileError(f"Invalid local asset path: {value[:180]}")
        try:
            path = (base / path_text).resolve(strict=True)
        except (OSError, RuntimeError) as exc:
            raise CompileError(f"Missing local asset: {value[:180]}") from exc
        if not any(path.is_relative_to(root) for root in self.roots):
            raise CompileError(f"Asset is outside allowed local roots: {value[:180]}; copy it beside the source or pass --asset-root.")
        if not path.is_file():
            raise CompileError(f"Asset is not a regular file: {value[:180]}")
        if path.stat().st_size > MAX_ASSET_BYTES:
            raise CompileError(f"Asset exceeds the 64 MiB limit: {value[:180]}")
        return path

    def read_stylesheet(self, value: str, base: Path) -> str:
        if value.lower().startswith("data:"):
            mime, payload = unpack_data_uri(value)
            if mime != "text/css":
                raise CompileError("A stylesheet data URI must have MIME type text/css.")
            origin = base
        else:
            path = self._path(value, base)
            if path.suffix.lower() != ".css":
                raise CompileError("A linked stylesheet must be a .css file.")
            payload, origin = path.read_bytes(), path.parent
        try:
            return self.css(payload.decode("utf-8"), origin)
        except UnicodeError as exc:
            raise CompileError("Stylesheets must use UTF-8.") from exc

    def url(self, value: str, base: Path) -> str:
        value = value.strip()
        if value.startswith("#"):
            if len(value) == 1:
                raise CompileError("An empty SVG fragment reference is unresolved.")
            return value
        cache_key = (str(base), value)
        if cache_key in self._url_cache:
            return self._url_cache[cache_key]
        fragment = ""
        if value.lower().startswith("data:"):
            mime, payload = unpack_data_uri(value)
            origin, label = base, "embedded " + mime
        else:
            path = self._path(value, base)
            mime = MIMES.get(path.suffix.lower(), "")
            payload, origin, label = path.read_bytes(), path.parent, str(path)
            fragment = urlsplit(value).fragment
        if mime not in IMAGE_MIMES | FONT_MIMES:
            raise CompileError(f"Unsupported asset format: {label}; use a static image, SVG, or bundled font.")
        fingerprint = hashlib.sha256(payload).hexdigest()
        active_key = mime + ":" + fingerprint
        if active_key in self._active:
            raise CompileError(f"Recursive asset reference: {label}")
        self._active.add(active_key)
        try:
            if mime == "image/svg+xml":
                payload = self.svg(payload, origin)
            elif mime == "image/png" and b"acTL" in payload:
                raise CompileError("Animated PNG assets are not supported; use a still image.")
            elif mime == "image/webp" and b"ANIM" in payload:
                raise CompileError("Animated WebP assets are not supported; use a still image.")
            if fragment and mime != "image/svg+xml":
                raise CompileError("Asset fragments are supported only for SVG images.")
            uri = data_uri(payload, mime)
            if fragment:
                uri += "#" + fragment
            digest = hashlib.sha256(payload).hexdigest()
            self.assets[digest] = {"source": label, "mime": mime, "bytes": len(payload), "sha256": digest}
            if mime in IMAGE_MIMES:
                self.images[digest] = uri
            self._url_cache[cache_key] = uri
            return uri
        finally:
            self._active.remove(active_key)

    def svg(self, payload: bytes, base: Path) -> bytes:
        if re.search(br"<!\s*(?:DOCTYPE|ENTITY)\b", payload, re.I):
            raise CompileError("SVG document types and entity declarations are not supported.")
        try:
            root = ET.fromstring(payload)
        except ET.ParseError as exc:
            raise CompileError(f"Invalid SVG image: {exc}") from exc
        if root.tag.rsplit("}", 1)[-1].lower() != "svg":
            raise CompileError("An SVG asset must have an svg root element.")
        ids = {node.attrib["id"] for node in root.iter() if "id" in node.attrib}
        for node in root.iter():
            tag = node.tag.rsplit("}", 1)[-1].lower()
            if tag in FORBIDDEN_TAGS:
                raise CompileError(f"Unsupported executable or animated SVG element: {tag}")
            if tag in {"text", "tspan", "textpath"}:
                raise CompileError("SVG image assets with live text cannot be font-audited in isolation; inline the SVG in the HTML or convert its lettering to paths.")
            for key, value in list(node.attrib.items()):
                attr = key.rsplit("}", 1)[-1].lower()
                if attr.startswith("on"):
                    raise CompileError("SVG event handlers are not allowed.")
                if attr == "style" or "url(" in value.lower():
                    node.set(key, self.css(value, base, declarations=True))
                elif attr == "href":
                    if tag in {"image", "feimage"}:
                        node.set(key, self.url(value, base))
                    elif value.startswith("#"):
                        if value[1:] not in ids:
                            raise CompileError(f"Unresolved SVG fragment: {value}")
                    elif tag == "a" and urlsplit(value).scheme in {"https", "http", "mailto"}:
                        continue
                    else:
                        raise CompileError("External SVG use/reference targets are unsupported; inline their definitions.")
            if tag == "style" and node.text:
                node.text = self.css(node.text, base)
        return ET.tostring(root, encoding="utf-8", xml_declaration=False)

    def _tokens(self, tokens: list[Any], base: Path) -> list[Any]:
        result = []
        for token in tokens:
            if token.type == "error":
                raise CompileError(f"Invalid CSS: {token.message}")
            if token.type == "url":
                uri = self.url(token.value, base)
                token = tinycss2.parse_component_value_list(f'url("{uri}")')[0]
            elif token.type == "function":
                if token.lower_name == "url":
                    args = [t for t in token.arguments if t.type not in {"whitespace", "comment"}]
                    if len(args) != 1 or args[0].type not in {"string", "url", "ident"}:
                        raise CompileError("CSS url() must contain one literal asset path.")
                    uri = self.url(args[0].value, base)
                    token = tinycss2.parse_component_value_list(f'url("{uri}")')[0]
                else:
                    if token.lower_name in {"image-set", "-webkit-image-set"}:
                        for index, arg in enumerate(token.arguments):
                            if arg.type == "string":
                                uri = self.url(arg.value, base)
                                token.arguments[index] = tinycss2.parse_component_value_list(f'url("{uri}")')[0]
                    token.arguments = self._tokens(token.arguments, base)
            elif hasattr(token, "content") and token.content is not None:
                token.content = self._tokens(token.content, base)
            result.append(token)
        return result

    def css(self, source: str, base: Path, declarations: bool = False) -> str:
        if declarations:
            tokens = tinycss2.parse_component_value_list(source)
            return tinycss2.serialize(self._tokens(tokens, base))
        rules = tinycss2.parse_stylesheet(source, skip_comments=False, skip_whitespace=False)
        for rule in rules:
            if rule.type == "error":
                raise CompileError(f"Invalid CSS: {rule.message}")
            if rule.type == "at-rule" and rule.lower_at_keyword == "import":
                raise CompileError("CSS @import is unsupported; use an inline style or a local stylesheet link.")
            if hasattr(rule, "prelude"):
                rule.prelude = self._tokens(rule.prelude, base)
            if getattr(rule, "content", None) is not None:
                rule.content = self._tokens(rule.content, base)
        self._find_faces(rules)
        return tinycss2.serialize(rules)

    def _find_faces(self, rules: list[Any]) -> None:
        for rule in rules:
            if rule.type != "at-rule":
                continue
            if rule.lower_at_keyword == "import":
                raise CompileError("Nested CSS @import is unsupported.")
            if rule.lower_at_keyword == "font-face":
                self._face(rule.content or [])
            elif rule.content is not None and rule.lower_at_keyword in {"media", "supports", "layer", "container", "scope"}:
                self._find_faces(tinycss2.parse_rule_list(rule.content, skip_comments=True, skip_whitespace=True))

    def _face(self, content: list[Any]) -> None:
        values: dict[str, list[Any]] = {}
        for declaration in tinycss2.parse_declaration_list(content, skip_comments=True, skip_whitespace=True):
            if declaration.type == "error":
                raise CompileError(f"Invalid font-face declaration: {declaration.message}")
            if declaration.type == "declaration":
                values[declaration.lower_name] = declaration.value
        family_tokens = [x for x in values.get("font-family", []) if x.type not in {"whitespace", "comment"}]
        if len(family_tokens) == 1 and family_tokens[0].type == "string":
            family = family_tokens[0].value
        else:
            family = tinycss2.serialize(values.get("font-family", [])).strip()
        weight_value = tinycss2.serialize(values.get("font-weight", [])).strip() or "400"
        weight_value = {"normal": "400", "bold": "700"}.get(weight_value, weight_value)
        style = tinycss2.serialize(values.get("font-style", [])).strip() or "normal"
        try:
            weight = int(weight_value)
        except ValueError as exc:
            raise CompileError(f"Use one static font weight, not a range: {family} {weight_value}") from exc
        if family not in ALLOWED_FONTS or weight not in ALLOWED_FONTS[family] or style != "normal":
            raise CompileError(f"Unsupported font face: {family!r}, weight {weight}, style {style}.")
        urls = []
        for token in values.get("src", []):
            if token.type == "function" and token.lower_name == "local":
                raise CompileError("Local-system font fallbacks are unsupported; embed the bundled font file.")
            if token.type == "url":
                urls.append(token.value)
            elif token.type == "function" and token.lower_name == "url":
                urls.append(next(x.value for x in token.arguments if x.type == "string"))
        if len(urls) != 1 or not urls[0].startswith("data:"):
            raise CompileError("Each font face must have exactly one embedded font source.")
        mime, payload = unpack_data_uri(urls[0])
        if mime not in FONT_MIMES:
            raise CompileError("A font-face source must be a font asset.")
        digest = hashlib.sha256(payload).hexdigest()
        info = self._font_cache.setdefault(digest, _font_info(payload))
        key = (family, weight)
        if key in self.faces:
            raise CompileError(f"Duplicate font-face declaration for {family} {weight}; keep the common definitions.")
        if key not in self._canonical:
            canonical = ASSET_ROOT / "fonts" / ALLOWED_FONTS[family][weight]
            if not canonical.is_file():
                raise CompileError(f"Missing bundled font: {canonical.name}")
            self._canonical[key] = _font_info(canonical.read_bytes())
        expected = self._canonical[key]
        if info["variable"] or info["weight"] != weight:
            raise CompileError(f"Font asset does not have the declared static weight {weight}: {family}")
        if not info["postscript_names"] or set(info["postscript_names"]) != set(expected["postscript_names"]):
            raise CompileError(f"Font asset is not the bundled {family} {weight} face.")
        self.faces[key] = Face(family, weight, style, digest, info["postscript_names"], info["family_names"], info["cmap"])

    def compile(self, self_contained: bool = False) -> str:
        try:
            source = self.source.read_text(encoding="utf-8")
        except UnicodeError as exc:
            raise CompileError("The authored HTML must use UTF-8.") from exc
        count = source.count(STYLE_MARKER)
        common_css = None
        if self_contained:
            if count:
                raise CompileError("--self-contained expects complete embedded styles and no EDITORIAL_STYLE marker.")
        else:
            if count != 1:
                raise CompileError("Authored HTML must contain exactly one literal <!-- EDITORIAL_STYLE --> marker.")
            shared = ASSET_ROOT / "editorial.css"
            if not shared.is_file():
                raise CompileError("The bundled assets/editorial.css is missing.")
            # Compile separately so relative font paths resolve against assets/.
            css = self.css(shared.read_text(encoding="utf-8"), shared.parent)
            common_css = css
            source = source.replace(STYLE_MARKER, '<style data-editorial-common="true">' + css + "</style>")
        parser = _HTMLCompiler(self, common_css=common_css)
        parser.feed(source)
        parser.close()
        result = "".join(parser.output)
        if parser.style_depth or parser.stack:
            raise CompileError("HTML has unclosed elements; provide well-formed standalone HTML.")
        if not parser.has_html or not parser.has_head or not parser.has_body:
            raise CompileError("Provide a standalone HTML document with html, head, and body elements.")
        if not parser.page_count:
            raise CompileError("No exported pages found; add data-page to every artboard.")
        if re.search(r"\{\{\s*[A-Za-z_]", result):
            raise CompileError("Unresolved template placeholders remain in the HTML.")
        return result


class _HTMLCompiler(HTMLParser):
    def __init__(self, compiler: AssetCompiler, common_css: str | None):
        super().__init__(convert_charrefs=False)
        self.compiler = compiler
        self.output: list[str] = []
        self.stack: list[str] = []
        self.style_depth = 0
        self.style_buffer: list[str] = []
        self.skip_common = False
        self.common_css = common_css
        self.seen_common = False
        self.page_count = 0
        self.has_html = self.has_head = self.has_body = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, True)

    def _start(self, tag: str, attrs: list[tuple[str, str | None]], closed: bool) -> None:
        if tag in FORBIDDEN_TAGS:
            raise CompileError(f"Unsupported executable, document, or animated HTML element: {tag}")
        if len({key for key, _ in attrs}) != len(attrs):
            raise CompileError(f"Duplicate attributes on <{tag}> are ambiguous.")
        values = dict(attrs)
        if tag == "html": self.has_html = True
        if tag == "head": self.has_head = True
        if tag == "body": self.has_body = True
        if "data-page" in values: self.page_count += 1
        if tag == "meta" and values.get("http-equiv", "").lower() == "content-security-policy":
            if values.get("content") == CSP:
                return  # Re-rendering an artifact keeps exactly one owned policy.
            raise CompileError("Author-supplied CSP meta tags are unsupported; the renderer installs its own policy.")
        if tag == "meta" and values.get("http-equiv", "").lower() == "refresh":
            raise CompileError("Refresh meta tags are unsupported.")
        if tag == "link" and "stylesheet" in values.get("rel", "").lower().split():
            if not values.get("href"):
                raise CompileError("A stylesheet link has no href.")
            css = self.compiler.read_stylesheet(values["href"], self.compiler.source.parent)
            media = values.get("media")
            self.output.append("<style" + (f' media="{html.escape(media, quote=True)}"' if media else "") + ">" + css + "</style>")
            return
        processed: list[tuple[str, str | None]] = []
        for key, value in attrs:
            if key.startswith("on") or key in {"srcdoc", "ping"}:
                raise CompileError(f"Executable HTML attribute is not allowed: {key}")
            if value is None:
                processed.append((key, value)); continue
            if key == "style":
                value = self.compiler.css(value, self.compiler.source.parent, declarations=True)
            elif key == "srcset":
                raise CompileError("Responsive srcset is unsupported for fixed artboards; select one local image with src.")
            elif key in {"src", "poster", "background"}:
                if tag != "img" and not (tag == "input" and values.get("type", "").lower() == "image"):
                    raise CompileError(f"Unsupported asset-bearing attribute: <{tag} {key}>.")
                value = self.compiler.url(value, self.compiler.source.parent)
            elif key in {"href", "xlink:href"}:
                if tag in {"image", "feimage"} or (tag == "link" and values.get("rel", "").lower() in {"icon", "shortcut icon"}):
                    value = self.compiler.url(value, self.compiler.source.parent)
                elif tag in {"a", "area"}:
                    if urlsplit(value).scheme.lower() not in {"", "https", "http", "mailto", "tel"}:
                        raise CompileError("Unsupported navigation URL scheme.")
                elif value.startswith("#"):
                    pass
                else:
                    raise CompileError(f"External SVG references and resource links are unsupported: <{tag}>.")
            elif "url(" in value.lower():
                value = self.compiler.css(value, self.compiler.source.parent, declarations=True)
            processed.append((key, value))
        if tag == "img" and not values.get("src"):
            raise CompileError("Every img needs an explicit local or embedded src.")
        if tag == "img":
            processed = [(k, v) for k, v in processed if k not in {"loading", "decoding"}]
            processed += [("loading", "eager"), ("decoding", "sync")]
        serialized = "".join(" " + k if v is None else f' {k}="{html.escape(v, quote=True)}"' for k, v in processed)
        self.output.append("<" + tag + serialized + ("/>" if closed else ">"))
        if tag == "head":
            self.output.append('<meta http-equiv="Content-Security-Policy" content="' + html.escape(CSP, quote=True) + '">')
        if tag == "style":
            self.style_depth = 1
            self.skip_common = self.common_css is not None and values.get("data-editorial-common") == "true"
            if self.skip_common:
                if self.seen_common:
                    raise CompileError("The data-editorial-common marker is reserved for the injected shared stylesheet.")
                self.seen_common = True
        if not closed and tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if tag in VOID_TAGS:
            return
        if not self.stack or self.stack[-1] != tag:
            raise CompileError(f"Mismatched closing HTML tag: </{tag}>; use explicit, properly nested tags.")
        self.stack.pop()
        if tag == "style":
            source = "".join(self.style_buffer)
            if self.skip_common and source != self.common_css:
                raise CompileError("The data-editorial-common marker is reserved for the injected shared stylesheet.")
            self.output.append(source if self.skip_common else self.compiler.css(source, self.compiler.source.parent))
            self.style_buffer = []
            self.style_depth = 0
        self.output.append("</" + tag + ">")

    def handle_data(self, value: str) -> None:
        (self.style_buffer if self.style_depth else self.output).append(value)

    def handle_entityref(self, name: str) -> None:
        self.handle_data("&" + name + ";")

    def handle_charref(self, name: str) -> None:
        self.handle_data("&#" + name + ";")

    def handle_comment(self, value: str) -> None:
        self.handle_data("<!--" + value + "-->")

    def handle_decl(self, value: str) -> None:
        if value.lower() != "doctype html":
            raise CompileError("Only the standard HTML doctype is supported.")
        self.output.append("<!doctype html>")

    def unknown_decl(self, value: str) -> None:
        raise CompileError("Unsupported HTML declaration.")
