"""Inline SVG assets into site/index.html with unique ids and copy static CSS/JS files."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import re
import shutil
import sys
import xml.etree.ElementTree as ET
import json

import answers

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

SVG_PLACEHOLDER_RE = re.compile(r"\{\{svg:([a-z0-9-]+)\}\}")
SLICE_LAYERS = {"sky", "clouds", "far-shore", "water", "ice", "foreground", "lake-bed"}
MID_SLICE_LAYERS = {"waterline-crest"}
TOP_SLICE_LAYERS = {"ice-ceiling"}


def _wrap_transformed_group(parent: ET.Element, node: ET.Element) -> None:
    """Wrap a group carrying an SVG transform so CSS or JS rotation preserves placement."""
    orig_tf = node.attrib.pop("transform")
    wrapper = ET.Element(f"{{{SVG_NS}}}g", {"transform": orig_tf})
    pos = list(parent).index(node)
    parent.remove(node)
    wrapper.append(node)
    parent.insert(pos, wrapper)


def _rewrite_node(parent: ET.Element, stem: str, in_defs: bool) -> None:
    """Recursively convert non-defs ids to data-part attributes."""
    for node in list(parent):
        tag = node.tag.split("}", 1)[-1] if "}" in node.tag else node.tag
        cur_in_defs = in_defs or tag == "defs"
        if not cur_in_defs and tag == "g" and "id" in node.attrib:
            node.attrib["data-part"] = node.attrib.pop("id")
            if "transform" in node.attrib:
                _wrap_transformed_group(parent, node)
        elif not cur_in_defs and "id" in node.attrib:
            node.attrib["data-part"] = f"{stem}-{node.attrib.pop('id')}"
        _rewrite_node(node, stem, cur_in_defs)


def rewrite_svg_for_inline(svg_text: str, stem: str, instance: int = 1) -> str:
    """Prepare an SVG asset string for inline embedding with unique def ids."""
    if instance > 1:
        prefix = f"{stem}-"
        uniq = f"{stem}-{instance}-"
        svg_text = svg_text.replace(f'id="{prefix}', f'id="{uniq}')
        svg_text = svg_text.replace(f"url(#{prefix}", f"url(#{uniq}")
        svg_text = svg_text.replace(f'href="#{prefix}', f'href="#{uniq}')
    root = ET.fromstring(svg_text)
    _rewrite_node(root, stem, False)
    if "preserveAspectRatio" not in root.attrib:
        if stem in SLICE_LAYERS:
            root.attrib["preserveAspectRatio"] = "xMidYMax slice"
        elif stem in MID_SLICE_LAYERS:
            root.attrib["preserveAspectRatio"] = "xMidYMid slice"
        elif stem in TOP_SLICE_LAYERS:
            root.attrib["preserveAspectRatio"] = "xMidYMin slice"
    root.attrib["aria-hidden"] = "true"
    root.attrib["focusable"] = "false"
    markup = ET.tostring(root, encoding="unicode")
    return markup.replace(f' xmlns="{SVG_NS}"', ' xmlns="http://www.w3.org/2000/svg"', 1)


def find_duplicate_ids(html_text: str) -> list[str]:
    """Return any duplicate id attribute values found inside built HTML."""
    counts = Counter(re.findall(r'\bid="([^"]+)"', html_text))
    return sorted(item for item, total in counts.items() if total > 1)


def _copy_src_assets(src_dir: Path, site_dir: Path) -> int:
    """Copy every CSS and JS module from src/ to site/ and return file count."""
    copied = 0
    for pattern in ("*.css", "*.js"):
        for src_file in sorted(src_dir.glob(pattern)):
            shutil.copy2(src_file, site_dir / src_file.name)
            copied += 1
    return copied


def build_site(root_dir: Path) -> None:
    """Compile src/ and art/ into site/ and confirm zero duplicate ids."""
    src_dir = root_dir / "src"
    art_dir = root_dir / "art"
    site_dir = root_dir / "site"
    site_dir.mkdir(parents=True, exist_ok=True)

    template = (src_dir / "index.html").read_text(encoding="utf-8")
    seen_slots: Counter[str] = Counter()

    def replace_slot(match: re.Match[str]) -> str:
        stem = match.group(1)
        seen_slots[stem] += 1
        svg_path = art_dir / f"{stem}.svg"
        if not svg_path.exists():
            raise FileNotFoundError(f"Missing SVG asset: {svg_path}")
        return rewrite_svg_for_inline(svg_path.read_text(encoding="utf-8"), stem, seen_slots[stem])

    data = json.loads((site_dir / "data.json").read_text(encoding="utf-8"))
    questions = json.loads((src_dir / "questions.json").read_text(encoding="utf-8"))
    built_html = answers.fill(SVG_PLACEHOLDER_RE.sub(replace_slot, template), data, questions)
    dupes = find_duplicate_ids(built_html)
    if dupes:
        raise ValueError(f"Duplicate ids in built HTML: {dupes}")

    (site_dir / "index.html").write_text(built_html, encoding="utf-8")
    copied = _copy_src_assets(src_dir, site_dir)
    if (art_dir / "icon.svg").exists():
        shutil.copy2(art_dir / "icon.svg", site_dir / "icon.svg")
    print(f"Built {site_dir / 'index.html'} ({len(built_html.encode('utf-8')) / 1024.0:.1f} KB, {copied} assets, 0 dup ids)")


def main() -> None:
    """Entry point for building the static site."""
    try:
        build_site(Path(__file__).resolve().parents[1])
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"Build failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
