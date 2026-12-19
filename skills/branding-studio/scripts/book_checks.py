#!/usr/bin/env python3
"""
book_checks.py — deterministic checks for a served brand-book package.

Decides only the mechanical part of the package shape: the book is self-contained
(no scripts, no external requests), every relative reference resolves inside the
folder, every image carries alt text, no file in the folder is unreachable from the
book, a print stylesheet exists, and neither the brand contract nor the operator report is served from the folder.
A linked text file named llms*.txt or llms*.md (the assistant instructions of agent-handoff.md) is a projection of
the book. Markdown link targets, addresses with a scheme and comments set aside, every six- or eight-digit hex
colour, every CSS variable (a code span holding only the name, a declaration in a fenced block, or var()) and
every three-part number such as a version x.y.z that it states must also appear in the source of the book or its
stylesheets, and its relative Markdown links must resolve. Other notations (rgb(), three-digit hex, two-part
versions, HTML inside the file) are not compared. A contract path that cannot be read is a failure.
Warnings only, never failures, because presence is decidable and appropriateness is not: a missing <html lang>,
an empty alt, a missing llms.txt, and in instruction text (text outside figure/blockquote/code/pre/samp) flag words, exclamation
marks, sentences over twenty words and markers of data still owed (these also in the assistant file, outside
code); with a contract given, colours it declares that the book never states.
It establishes nothing about what the pages teach or how they look.

Usage:
    python book_checks.py path/to/served-folder [path/to/brand-spec.json]
    python book_checks.py path/to/served-folder --text    # instruction text by section, inline code kept in
                                                          # backticks, for a text judge

Exit 0 = no blocking package failures.
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

CSS_URL = re.compile(r"url\(\s*(['\"]?)([^'\")]+)\1\s*\)", re.IGNORECASE)
CSS_IMPORT = re.compile(r"@import\s+(?:url\()?\s*['\"]?([^'\")\s;]+)", re.IGNORECASE)
SVG_HREF = re.compile(r"""(?:xlink:)?href\s*=\s*(['"])([^'"]+)\1""", re.IGNORECASE)
PRINT_MEDIA = re.compile(r"@media[^{]*\bprint\b", re.IGNORECASE)
REF_ATTRS = {"src", "href", "data", "poster", "xlink:href"}
HOST_FILES = {"_redirects", "_headers", ".htaccess"}
CONTRACT_KEYS = {"creative_direction", "strategy"}

# Instruction text is everything outside these elements; brand copy shown as an example lives inside them
# (brand-book.md, §4), so a flag word there is the brand's voice, not the manual's.
EXAMPLE_TAGS = {"figure", "blockquote", "code", "pre", "samp", "script", "style"}
# Inline code inside an instruction (a file name, a variable) is no instruction text, but a reader of the
# instruction needs it: the text extracted for a judge keeps it, in backticks.
INLINE_CODE_TAGS = {"code", "samp"}

# Words that describe a brand instead of telling a reader what to do. Presence is decidable; whether a given
# use is wrong is not, so these only ever produce warnings. Keyed by the primary subtag of <html lang>.
FLAG_WORDS = {
    "en": ("unique", "innovative", "elegant", "sophisticated", "powerful", "authentic", "premium", "inspiring",
           "timeless", "iconic", "bold", "vibrant", "breathes", "essence", "journey", "dna", "we believe"),
    "pt": ("único", "única", "inovador", "inovadora", "elegante", "sofisticado", "sofisticada", "poderoso", "poderosa",
           "autêntico", "autêntica", "premium", "inspirador", "inspiradora", "atemporal", "icônico", "icônica",
           "vibrante", "respira", "essência", "jornada", "dna", "acreditamos"),
}

# Elements whose boundary ends a run of instruction text; inline markup inside them does not split a sentence.
BLOCK_TAGS = {"title", "p", "li", "td", "th", "dt", "dd", "h1", "h2", "h3", "h4", "h5", "h6", "summary", "caption",
              "label", "div", "section", "article", "header", "footer", "main", "nav", "aside", "tr", "table", "ul",
              "ol", "dl", "details", "body"}
# Phrasing elements that sit inside a word or a sentence; crossing one never implies a space.
TIGHT_TAGS = {"b", "strong", "i", "em", "u", "s", "sub", "sup", "small", "mark", "abbr", "code", "kbd", "samp",
              "var", "wbr", "q", "cite", "ins", "del", "dfn", "bdi", "bdo", "time", "data", "ruby", "rt", "font",
              "tt", "big", "strike", "nobr"}
NO_SPACE_BEFORE = ".,;:!?)]}”’»%"
NO_SPACE_AFTER = "([{“‘«"
HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
TEXT_SUFFIXES = {".txt", ".md"}
ASSISTANT_FILE = "llms.txt"
ASSISTANT_PREFIX = "llms"  # llms.txt and its companions; a licence or a readme is not a projection
MAX_SENTENCE_WORDS = 20  # brand-book.md §4

SENTENCE_END = re.compile(r"(?<=[.!?…])\s+")
# A colour stands alone: "#decadent" is a word and "page.html#facade" is an anchor.
HEX_COLOUR = re.compile(r"(?<![0-9A-Za-z&#])#(?:[0-9A-Fa-f]{8}|[0-9A-Fa-f]{6})(?![0-9A-Za-z])")
CSS_VARIABLE = re.compile(r"(?<![\w-])--[A-Za-z][\w-]*")
CSS_VAR_USE = re.compile(r"var\(\s*(--[A-Za-z][\w-]*)")
CSS_VAR_DECLARED = re.compile(r"(?<![\w-])(--[A-Za-z][\w-]*)\s*:")
CSS_VAR_ALONE = re.compile(r"--[A-Za-z][\w-]*")
# Three dotted groups: a version, and equally a date or a figure; any of them absent from the book is a divergence.
DOTTED_NUMBER = re.compile(r"(?<![\d.,])\d+\.\d+\.\d+(?![.,]?\d)")
MD_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
MD_CODE = re.compile(r"```.*?(?:```|\Z)|`[^`\n]+`", re.DOTALL)
# An inline link target (one level of parentheses allowed) or a reference definition alone on its line.
MD_LINK = re.compile(
    r"\]\(\s*(?:<([^>\n]+)>|([^()\s]*(?:\([^()\s]*\)[^()\s]*)*))[^)\n]*\)"
    r"|^\s{0,3}\[(?!\^)[^\]\n]+\]:\s*(?:<([^>\n]+)>|(\S+))(?:\s+[\"'(][^\n]*)?\s*$", re.MULTILINE)
MD_ADDRESS = re.compile(r"<[A-Za-z][A-Za-z0-9+.-]*:[^>\s]*>|(?:https?:)?//\S+|&#?\w+;")
# Markers of data still owed. The upper-case ones are matched as written ("todo" is a Portuguese word).
# In running text only the unambiguous ones count; "a definir" is ordinary Portuguese unless it is bracketed.
FILLER_EXACT = ("TODO:", "TBD", "FIXME")
FILLER_PHRASES = ("lorem ipsum",)
FILLER_BRACKETED = re.compile(
    r"\[[^\]\n]*\b(a definir|a confirmar|pendente|to be defined|to be confirmed|pending|placeholder)\b[^\]\n]*\]",
    re.IGNORECASE)


def _exact_values(text: str) -> set[str]:
    """Colours, CSS variables and three-part numbers present in the source of the book and its stylesheets."""
    return ({m.upper() for m in HEX_COLOUR.findall(text)} | set(CSS_VARIABLE.findall(text))
            | set(DOTTED_NUMBER.findall(text)))


def _read_projection(text: str) -> tuple[set[str], list[str]]:
    """What a projection states (the same value classes) and the link targets it carries.

    A link target, a bare address and a comment state nothing; a command in a code span is not a variable.
    So links are read outside code, and a variable counts only as a whole code span, a declaration or var()."""
    code = [c.strip("`").strip() for c in MD_CODE.findall(text)]
    outside = MD_COMMENT.sub(" ", MD_CODE.sub(" ", text))
    links = [next((g for g in groups if g), "") for groups in MD_LINK.findall(outside)]
    stated = MD_ADDRESS.sub(" ", MD_LINK.sub("] ", "\n".join([outside] + code)))
    variables = set(CSS_VAR_USE.findall(stated))
    for span in code:
        variables.update(CSS_VAR_DECLARED.findall(span))
        if CSS_VAR_ALONE.fullmatch(span):
            variables.add(span)
    values = {m.upper() for m in HEX_COLOUR.findall(stated)} | variables | set(DOTTED_NUMBER.findall(stated))
    return values, [link for link in links if link]


def _sentences(blocks: list[tuple[str, str, str]]) -> list[str]:
    return [s for kind, text, _ in blocks if kind == "text" for s in SENTENCE_END.split(text) if s]


def _words(sentence: str) -> list[str]:
    return [t for t in sentence.split() if re.search(r"\w", t)]


def _long_sentences(sentences: list[str]) -> list[str]:
    found = []
    for sentence in sentences:
        words = _words(sentence)
        if len(words) > MAX_SENTENCE_WORDS:
            found.append(f"{' '.join(words[:8])}… ({len(words)} words)")
    return found


def _filler_markers(text: str) -> list[str]:
    lowered = text.lower()
    found = []
    for marker in FILLER_EXACT:
        count = len(re.findall(r"(?<!\w)" + re.escape(marker) + r"(?!\w)", text))
        if count:
            found.append(f"{marker}×{count}")
    for marker in FILLER_PHRASES:
        count = len(re.findall(r"(?<!\w)" + re.escape(marker) + r"(?!\w)", lowered))
        if count:
            found.append(f"{marker}×{count}")
    bracketed: dict[str, int] = {}
    for match in FILLER_BRACKETED.finditer(text):
        key = f"[{match.group(1).lower()}]"
        bracketed[key] = bracketed.get(key, 0) + 1
    return found + [f"{key}×{count}" for key, count in bracketed.items()]


def _contract_colours(contract: Path) -> set[str]:
    found: set[str] = set()

    def walk(node) -> None:  # a contract is shallow; a pathological nesting surfaces as "not readable"
        if isinstance(node, dict):
            value = node.get("$value")
            if isinstance(value, str) and HEX_COLOUR.fullmatch(value.strip()):
                found.add(value.strip().upper())
            for child in node.values():
                walk(child)
        elif isinstance(node, list):
            for child in node:
                walk(child)

    walk(json.loads(contract.read_text(encoding="utf-8")))
    return found


def _flag_words(text: str, lang: str) -> list[str]:
    """Flag words present in instruction text, as 'word×count', for the language family of `lang`."""
    family = (lang or "en").split("-")[0].lower()
    words = FLAG_WORDS.get(family, FLAG_WORDS["en"])
    lowered = text.lower()
    found = []
    for word in words:
        count = len(re.findall(r"(?<!\w)" + re.escape(word) + r"(?!\w)", lowered))
        if count:
            found.append(f"{word}×{count}")
    return found


def _classify(ref: str) -> str:
    """fragment | skip | script | external | absolute | relative"""
    ref = ref.strip()
    if not ref or ref.startswith("#"):
        return "fragment"
    lower = ref.lower()
    if lower.startswith(("data:", "mailto:", "tel:", "blob:")):
        return "skip"
    if lower.startswith("javascript:"):
        return "script"
    try:
        scheme = urlsplit(ref).scheme
    except ValueError:  # a template address such as https://[your-domain]/ is not a file in the folder
        return "external"
    if lower.startswith("//") or scheme:
        return "external"
    if ref.startswith("/"):
        return "absolute"
    return "relative"


class _BookParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.refs: list[tuple[str, str, str]] = []  # (attr, value, tag)
        self.css: list[str] = []
        self.scripts = 0
        self.images_missing_alt = 0
        self.images_empty_alt = 0
        self.images = 0
        self.lang = ""
        # One entry per block: "heading" | "text", its instruction text, and the same text with inline code shown.
        self.blocks: list[tuple[str, str, str]] = []
        self._buffer: list[str] = []
        self._shown: list[str] = []
        self._hard_depth = 0  # inside an example element other than inline code
        self._boundary = ""  # since the last text: "loose" (a container was crossed) or "label" (phrasing closed)
        self._in_style = False
        self._skip_depth = 0  # inside figure/blockquote/code/pre/samp/script/style

    def _tag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        if tag == "html" and a.get("lang", "").strip():
            self.lang = a["lang"].strip()
        if tag == "script":
            self.scripts += 1
        if tag == "img":
            self.images += 1
            if "alt" not in a:
                self.images_missing_alt += 1
            elif not a["alt"].strip():
                self.images_empty_alt += 1
        if "style" in a:
            self.css.append(a["style"])
        for key, value in a.items():
            if key in REF_ATTRS and value:
                self.refs.append((key, value, tag))
            elif key == "srcset" and value:
                for candidate in value.split(","):
                    token = candidate.strip().split()
                    if token:
                        self.refs.append(("srcset", token[0], tag))

    def flush_text(self, kind: str = "text") -> None:
        text = " ".join("".join(self._buffer).split())
        shown = " ".join("".join(self._shown).split())
        self._buffer, self._shown = [], []
        if text or shown:
            self.blocks.append((kind, text, shown))

    def _cross(self, tag: str, closing: bool = False) -> None:
        if tag == "br":
            self._buffer.append(" ")
            self._shown.append(" ")
        elif tag not in TIGHT_TAGS:
            self._boundary = "loose"
        elif closing and not self._boundary:
            self._boundary = "label"

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        self._tag(tag, attrs)
        self._cross(tag)
        if tag in BLOCK_TAGS:
            self.flush_text()
        if tag == "style":
            self._in_style = True
        if tag in EXAMPLE_TAGS:
            self._skip_depth += 1
            if tag not in INLINE_CODE_TAGS:
                self._hard_depth += 1
            elif not self._hard_depth:
                self._shown.append("`")

    def handle_startendtag(self, tag, attrs):
        self._tag(tag.lower(), attrs)
        self._cross(tag.lower())
        if tag.lower() in BLOCK_TAGS:
            self.flush_text()

    def handle_endtag(self, tag):
        tag = tag.lower()
        self._cross(tag, closing=True)
        if tag in BLOCK_TAGS:
            self.flush_text("heading" if tag in HEADING_TAGS else "text")
        if tag == "style":
            self._in_style = False
        if tag in EXAMPLE_TAGS and self._skip_depth:
            self._skip_depth -= 1
            if tag not in INLINE_CODE_TAGS:
                self._hard_depth = max(0, self._hard_depth - 1)
            elif not self._hard_depth:
                self._shown.append("`")

    def handle_data(self, data):
        if self._in_style:
            self.css.append(data)
        elif data:
            if not self._skip_depth:
                self._put(self._buffer, data)
            if not self._hard_depth:
                self._put(self._shown, data)
            self._boundary = ""

    def _put(self, buffer: list[str], data: str) -> None:
        # Containers laid out as blocks (a numbered label, a stacked span) carry no whitespace between them;
        # without this, "vez.</span><span>No" reads as one word and two sentences read as one. A phrasing
        # element separates only a closed run-in label from its sentence ("vez.</strong>No"), never
        # "marca.<b>svg" or "logo.<b>SVG".
        last, first = (buffer[-1][-1:] if buffer else ""), data[0]
        if last and not last.isspace() and not first.isspace() and (
                (self._boundary == "loose" and first not in NO_SPACE_BEFORE and last not in NO_SPACE_AFTER)
                or (self._boundary == "label" and last in ".!?…" and first.isupper())):
            buffer.append(" ")
        buffer.append(data)


def _css_refs(text: str) -> list[str]:
    return [m.group(2) for m in CSS_URL.finditer(text)] + CSS_IMPORT.findall(text)


def _root_books(root: Path) -> list[Path]:
    return sorted(p for p in root.iterdir() if p.is_file() and p.suffix.lower() in {".html", ".htm"})


def _blocks(book: Path) -> tuple[_BookParser, list[tuple[str, str, str]]]:
    parser = _BookParser()
    parser.feed(book.read_text(encoding="utf-8", errors="replace"))
    parser.flush_text()
    return parser, parser.blocks


def instruction_text(folder: str | Path) -> str:
    """The book's instruction text, one block per line under its heading: what a text judge reads (judging.md)."""
    lines: list[str] = []
    root = Path(folder).resolve()
    if not root.is_dir():
        raise NotADirectoryError(f"not a directory: {root}")
    for book in _root_books(root):
        for kind, _, shown in _blocks(book)[1]:
            if shown:
                lines.append(f"\n## {shown}\n" if kind == "heading" else shown)
    return "\n".join(lines).strip() + "\n"


def inspect_folder(folder: str | Path, contract: str | Path | None = None) -> dict:
    root = Path(folder).resolve()
    failures: list[str] = []
    warnings: list[str] = []
    passed: list[str] = []

    if not root.is_dir():
        return {"verdict": "PACKAGE_INVALID", "failures": [f"not a directory: {root}"],
                "warnings": [], "passed": [], "counts": {}}

    files = sorted(p for p in root.rglob("*") if p.is_file())
    books = _root_books(root)
    if not books:
        failures.append("no HTML book at the folder root")

    reached: set[Path] = set(books)
    external: list[str] = []
    absolute: list[str] = []
    broken: list[str] = []
    print_css = False
    scripts = 0
    images = missing_alt = empty_alt = 0
    queue: list[Path] = list(books)
    seen: set[Path] = set()

    def resolve(ref: str, source: Path, kind: str) -> None:
        nonlocal scripts
        cls = _classify(ref)
        if cls in {"fragment", "skip"}:
            return
        if cls == "script":
            scripts += 1
            return
        if cls == "external":
            if kind != "link":
                external.append(f"{source.relative_to(root)} -> {ref}")
            return
        if cls == "absolute":
            absolute.append(f"{source.relative_to(root)} -> {ref}")
            return
        path_part = unquote(urlsplit(ref).path)
        try:
            target = (source.parent / path_part).resolve()
            exists = target.is_file()
        except (OSError, ValueError):  # a name no file system accepts
            broken.append(f"{source.relative_to(root)} -> {ref[:80]}")
            return
        if root not in target.parents and target != root:
            broken.append(f"{source.relative_to(root)} -> {ref} (outside folder)")
            return
        if not exists:
            broken.append(f"{source.relative_to(root)} -> {ref}")
            return
        reached.add(target)
        if target not in seen and target.suffix.lower() in {".html", ".htm", ".css", ".svg"} | TEXT_SUFFIXES:
            queue.append(target)

    lang = ""
    blocks: list[tuple[str, str, str]] = []
    stated: list[str] = []                     # source of the book and its stylesheets
    projections: list[tuple[Path, str, set[str]]] = []   # assistant files the book links to, and what they state

    while queue:
        source = queue.pop()
        if source in seen:
            continue
        seen.add(source)
        text = source.read_text(encoding="utf-8", errors="replace")
        suffix = source.suffix.lower()
        if suffix in {".html", ".htm"}:
            stated.append(text)
            parser, source_blocks = _blocks(source)
            scripts += parser.scripts
            images += parser.images
            missing_alt += parser.images_missing_alt
            empty_alt += parser.images_empty_alt
            css_text = "\n".join(parser.css)
            print_css = print_css or bool(PRINT_MEDIA.search(css_text))
            if source in books:
                lang = lang or parser.lang
                blocks.extend(source_blocks)
            for ref in _css_refs(css_text):
                resolve(ref, source, "css")
            for attr, value, tag in parser.refs:
                kind = "link" if tag == "a" and attr == "href" else "asset"
                resolve(value, source, kind)
        elif suffix in TEXT_SUFFIXES and source.name.lower().startswith(ASSISTANT_PREFIX):
            values, links = _read_projection(text)
            projections.append((source, text, values))
            for link in links:
                resolve(link, source, "link")
        elif suffix == ".css":
            stated.append(text)
            print_css = print_css or bool(PRINT_MEDIA.search(text))
            for ref in _css_refs(text):
                resolve(ref, source, "css")
        elif suffix == ".svg":
            for m in SVG_HREF.finditer(text):
                resolve(m.group(2), source, "asset")
            if re.search(r"<script\b", text, re.IGNORECASE):
                scripts += 1

    if scripts:
        failures.append(f"scripts found ({scripts}) — the book must be static")
    else:
        passed.append("no scripts")

    if external:
        failures.append(f"external requests ({len(external)}): {external[:5]}")
    else:
        passed.append("no external requests (hyperlinks excepted)")

    if absolute:
        failures.append(f"absolute paths break relocation ({len(absolute)}): {absolute[:5]}")
    if broken:
        failures.append(f"unresolved references ({len(broken)}): {broken[:5]}")
    if not absolute and not broken:
        passed.append("every reference resolves inside the folder")

    if missing_alt:
        failures.append(f"images without alt attribute: {missing_alt} of {images}")
    else:
        passed.append(f"all {images} images carry alt")
    if empty_alt:
        warnings.append(f"images with empty alt (decorative only): {empty_alt}")

    if books and not print_css:
        failures.append("no print stylesheet (@media print) found")
    elif books:
        passed.append("print stylesheet present")

    contracts = []
    for path in files:
        if path.suffix.lower() != ".json":
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and (
            "schema_version" in (data.get("meta") or {}) or CONTRACT_KEYS & set(data)
        ):
            contracts.append(str(path.relative_to(root)))
    if contracts:
        failures.append(f"brand contract served publicly: {contracts}")
    else:
        passed.append("no contract inside the served folder")

    # The operator report (brand-report.md) carries pending truths and maturities; it is as private as the contract.
    reports = sorted(str(p.relative_to(root)) for p in files if p.name.lower() == "brand-report.md")
    if reports:
        failures.append(f"operator report served publicly: {reports}")
    else:
        passed.append("no operator report inside the served folder")

    if books:
        if lang:
            passed.append(f"book declares lang={lang}")
        else:
            warnings.append("book has no <html lang>; readers and screen readers need it")
        instruction = " ".join(text for _, text, _ in blocks)
        flagged = _flag_words(instruction, lang)
        if flagged:
            warnings.append(
                f"flag words in instruction text (brand-book.md §4; examples belong in figure/blockquote): {flagged}")
        exclamations = instruction.count("!")
        if exclamations:
            warnings.append(f"{exclamations} exclamation mark(s) in instruction text (brand-book.md §4)")
        sentences = _sentences(blocks)
        long_ones = _long_sentences(sentences)
        if long_ones:
            warnings.append(f"{len(long_ones)} instruction sentence(s) over {MAX_SENTENCE_WORDS} words "
                            f"(brand-book.md §4): {long_ones[:5]}")
        filler = _filler_markers(" ".join([instruction] + [MD_CODE.sub(" ", text) for _, text, _ in projections]))
        if filler:
            warnings.append(f"pending or filler markers in instruction text or assistant instructions (resolve "
                            f"them or name them in the report): {filler}")

        book_values = _exact_values("\n".join(stated))
        foreign = []
        for path, _, values in projections:
            missing = sorted(values - book_values)
            if missing:
                foreign.append(f"{path.relative_to(root)}: {missing[:10]}")
        if foreign:
            failures.append(f"assistant instructions state values the book does not state (agent-handoff.md; "
                            f"fix the book first): {foreign}")
        elif projections:
            passed.append("assistant instructions state no colour, variable or three-part number the book lacks")
        if not (root / ASSISTANT_FILE).is_file():
            warnings.append(f"no assistant instructions ({ASSISTANT_FILE}) beside the book (agent-handoff.md)")

    if contract is not None:
        try:
            unstated = sorted(_contract_colours(Path(contract)) - _exact_values("\n".join(stated)))
        except (OSError, ValueError, RecursionError) as error:  # ValueError: invalid JSON or invalid UTF-8
            failures.append(f"contract not readable: {error}")
        else:
            if unstated and books:
                warnings.append(f"contract colours the book never states ({len(unstated)}): {unstated[:10]}")
            elif books:
                passed.append("every contract colour is stated in the book")

    orphans = sorted(
        str(p.relative_to(root)) for p in files
        if p not in reached and not p.name.startswith(".")
        and not p.name.upper().startswith("README") and p.name not in HOST_FILES
    )
    if orphans:
        failures.append(f"files the book never reaches ({len(orphans)}): {orphans[:10]}")
    else:
        passed.append("every file is reachable from the book")

    counts = {
        "files": len(files),
        "books": len(books),
        "images": images,
        "svg": sum(1 for p in files if p.suffix.lower() == ".svg"),
    }
    return {
        "verdict": "PACKAGE_INVALID" if failures else "PACKAGE_VALID",
        "failures": failures,
        "warnings": warnings,
        "passed": passed,
        "counts": counts,
        "scope_note": "Package-shape checks only; they say nothing about what the book teaches or how it looks.",
    }


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3):
        print(__doc__.strip())
        return 2
    if argv[2:] == ["--text"]:
        try:
            print(instruction_text(argv[1]), end="")
        except NotADirectoryError as error:
            print(error, file=sys.stderr)
            return 1
        return 0
    report = inspect_folder(argv[1], *argv[2:])
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["verdict"] == "PACKAGE_VALID" else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
