#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import html as html_lib
import json
import os
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Optional


TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


@dataclass(frozen=True)
class Page:
    path: str
    title: str
    module: str
    kind: str
    slug: str


def iter_html_files(root: Path) -> Iterable[Path]:
    for path in sorted(root.iterdir()):
        if not path.is_file():
            continue
        if path.suffix.lower() != ".html":
            continue
        if path.name in {"index.html"}:
            continue
        yield path


def read_title(path: Path, max_bytes: int) -> Optional[str]:
    raw = path.read_bytes()[:max_bytes]
    text = raw.decode("utf-8", errors="ignore")
    match = TITLE_RE.search(text)
    if not match:
        return None
    title = match.group(1)
    title = re.sub(r"\s+", " ", title).strip()
    title = html_lib.unescape(title)
    return title or None


def split_name(stem: str) -> tuple[str, str, str]:
    parts = stem.split("-")
    kinds = {"r", "m", "c", "t"}
    for i, part in enumerate(parts):
        if len(part) == 1 and part.lower() in kinds:
            module = "-".join(parts[:i]) or "misc"
            kind = part.lower()
            slug = "-".join(parts[i + 1 :]) or stem
            return module, kind, slug
    return "misc", "misc", stem


def build_manifest(root: Path, max_bytes: int) -> list[Page]:
    pages: list[Page] = []
    for path in iter_html_files(root):
        module, kind, slug = split_name(path.stem)
        title = read_title(path, max_bytes=max_bytes) or path.name
        pages.append(
            Page(
                path=path.name,
                title=title,
                module=module,
                kind=kind,
                slug=slug,
            )
        )

    pages.sort(key=lambda p: (p.module.lower(), p.kind, p.title.lower(), p.path.lower()))
    return pages


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build manifest.json for the local HTML docs in this folder."
    )
    parser.add_argument("--dir", default=".", help="Directory containing .html pages.")
    parser.add_argument("--out", default="manifest.json", help="Output JSON file path.")
    parser.add_argument(
        "--pretty",
        action="store_true",
        help="Pretty-print JSON (larger file, easier to inspect).",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=200_000,
        help="Max bytes read from each HTML to extract <title>.",
    )
    args = parser.parse_args()

    root = Path(args.dir).resolve()
    pages = build_manifest(root, max_bytes=args.max_bytes)

    out_path = Path(args.out)
    indent = 2 if args.pretty else None
    out_path.write_text(
        json.dumps([asdict(p) for p in pages], ensure_ascii=False, indent=indent) + "\n",
        encoding="utf-8",
    )

    print(f"Wrote {len(pages)} pages -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
