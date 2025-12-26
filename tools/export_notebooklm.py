#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import html as html_lib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from bs4 import BeautifulSoup


@dataclass(frozen=True)
class Extracted:
    title: str
    source: str
    text: str


def cleanup_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def pick_content(soup: BeautifulSoup):
    for sel in ["#content-article", "article", "main", "body"]:
        el = soup.select_one(sel)
        if el:
            return el
    return soup


def extract_text(html_path: Path, max_bytes: int) -> Extracted:
    raw = html_path.read_bytes()[:max_bytes]
    text = raw.decode("utf-8", errors="ignore")
    soup = BeautifulSoup(text, "html.parser")

    title = ""
    if soup.title and soup.title.string:
        title = soup.title.string.strip()
    if not title:
        title = html_path.name

    content = pick_content(soup)

    for tag in content.find_all(["script", "style", "noscript"]):
        tag.decompose()

    extracted = cleanup_text(content.get_text("\n", strip=True))
    return Extracted(title=title, source=html_path.name, text=extracted)


def write_html(out_path: Path, items: list[Extracted]) -> None:
    parts: list[str] = []
    parts.append("<!doctype html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8" />')
    parts.append('<meta name="viewport" content="width=device-width,initial-scale=1" />')
    parts.append("<title>EKLRefMap - NotebookLM Source</title>")
    parts.append(
        "<style>"
        "body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,'PingFang SC','Microsoft YaHei',sans-serif;"
        "margin:24px;line-height:1.5;color:#111}"
        "h1{margin:0 0 8px 0}"
        ".meta{color:#555;margin:0 0 18px 0}"
        "section{border-top:1px solid #ddd;padding-top:14px;margin-top:14px}"
        ".src{font-size:12px;color:#666;margin:6px 0 10px 0}"
        "pre{white-space:pre-wrap;word-break:break-word;background:#fafafa;border:1px solid #eee;"
        "border-radius:10px;padding:12px;margin:0}"
        "a{color:#0b57d0;text-decoration:none}"
        "a:hover{text-decoration:underline}"
        "</style>"
    )
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<h1>EKLRefMap 文档汇总（NotebookLM 用）</h1>")
    parts.append(
        '<p class="meta">单页汇总，适合 NotebookLM 作为一个网站来源直接抓取文本；每节对应一个原始 HTML 页面。</p>'
    )

    for item in items:
        parts.append("<section>")
        parts.append(f"<h2>{html_lib.escape(item.title)}</h2>")
        parts.append(
            f'<div class="src">源文件：<a href="{html_lib.escape(item.source)}">{html_lib.escape(item.source)}</a></div>'
        )
        parts.append(f"<pre>{html_lib.escape(item.text)}</pre>")
        parts.append("</section>")

    parts.append("</body></html>")
    out_path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def write_links_html(out_path: Path, manifest: list[dict]) -> None:
    parts: list[str] = []
    parts.append("<!doctype html>")
    parts.append('<html lang="zh-CN">')
    parts.append("<head>")
    parts.append('<meta charset="utf-8" />')
    parts.append('<meta name="viewport" content="width=device-width,initial-scale=1" />')
    parts.append("<title>EKLRefMap - All Links</title>")
    parts.append(
        "<style>"
        "body{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,'PingFang SC','Microsoft YaHei',sans-serif;"
        "margin:24px;line-height:1.5;color:#111}"
        "h1{margin:0 0 12px 0}"
        "input{width:min(900px,100%);padding:10px 12px;border:1px solid #ddd;border-radius:10px}"
        "ul{padding-left:18px}"
        "li{margin:4px 0}"
        ".meta{color:#555;margin:8px 0 14px 0}"
        "a{color:#0b57d0;text-decoration:none}"
        "a:hover{text-decoration:underline}"
        "</style>"
    )
    parts.append("</head>")
    parts.append("<body>")
    parts.append("<h1>EKLRefMap 页面链接列表（无 JS 生成）</h1>")
    parts.append('<div class="meta">用于不执行 JS 的抓取器/索引器（例如 NotebookLM）发现页面。</div>')
    parts.append('<input id="q" type="search" placeholder="过滤：标题/文件名/模块" />')
    parts.append("<ul id=\"list\">")
    for p in manifest:
        title = p.get("title") or p["path"]
        hay = f"{title} {p['path']} {p.get('module','')}".lower()
        parts.append(
            f'<li data-hay="{html_lib.escape(hay)}">'
            f'<a href="{html_lib.escape(p["path"])}">{html_lib.escape(title)}</a>'
            f' <small style="color:#666">({html_lib.escape(p.get("module", "misc"))})</small>'
            "</li>"
        )
    parts.append("</ul>")
    parts.append(
        "<script>"
        "const q=document.getElementById('q');"
        "const items=[...document.querySelectorAll('#list li')];"
        "q.addEventListener('input',()=>{"
        "const s=(q.value||'').trim().toLowerCase();"
        "for(const li of items){"
        "li.style.display=!s||li.dataset.hay.includes(s)?'':'none';"
        "}"
        "});"
        "</script>"
    )
    parts.append("</body></html>")
    out_path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export a NotebookLM-friendly single HTML page from the local HTML docs."
    )
    parser.add_argument("--dir", default=".", help="Directory containing the HTML pages.")
    parser.add_argument(
        "--manifest",
        default="manifest.json",
        help="manifest.json produced by tools/build_manifest.py",
    )
    parser.add_argument("--out", default="notebooklm.html", help="Output HTML file.")
    parser.add_argument(
        "--links-out",
        default="notebooklm-links.html",
        help="Output HTML file containing only static links.",
    )
    parser.add_argument(
        "--max-bytes",
        type=int,
        default=400_000,
        help="Max bytes read per HTML page for text extraction.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=0,
        help="For debugging: limit number of pages (0 = no limit).",
    )
    args = parser.parse_args()

    root = Path(args.dir).resolve()
    manifest_path = root / args.manifest
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if args.limit and args.limit > 0:
        manifest = manifest[: args.limit]

    items: list[Extracted] = []
    for p in manifest:
        html_path = root / p["path"]
        items.append(extract_text(html_path, max_bytes=args.max_bytes))

    write_html(root / args.out, items)
    write_links_html(root / args.links_out, manifest)
    print(f"Wrote {len(items)} pages -> {args.out}")
    print(f"Wrote links page -> {args.links_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
