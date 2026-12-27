#!/usr/bin/env python3
"""Inspect the structure of the Haydock Catholic Bible Commentary EPUB."""

import glob
import os
import re
from collections import Counter
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup

epub_files = glob.glob("*.epub")
if not epub_files:
    raise FileNotFoundError("No .epub file found in working directory")

epub_path = epub_files[0]
print(f"Inspecting: {epub_path} ({os.path.getsize(epub_path):,} bytes)")

book = epub.read_epub(epub_path)

print("\n=== METADATA ===")
for k, v in book.metadata.items():
    print(f"  {k}: {v}")

doc_items = list(book.get_items_of_type(ebooklib.ITEM_DOCUMENT))
print(f"\n=== TOTAL ITEM_DOCUMENT: {len(doc_items)} ===")

spine_ids = [item_id for item_id, _ in book.spine]
print(f"Spine length: {len(spine_ids)}")

print("\n=== FIRST 30 DOCUMENT ITEMS ===")
for i, item in enumerate(doc_items[:30]):
    content = item.get_content()
    print(f"  [{i:3d}] id={item.get_id()!r} name={item.get_name()!r} bytes={len(content)}")

if len(doc_items) > 30:
    print(f"  ... ({len(doc_items) - 40} more) ...")
    for i, item in enumerate(doc_items[-10:], start=len(doc_items) - 10):
        content = item.get_content()
        print(f"  [{i:3d}] id={item.get_id()!r} name={item.get_name()!r} bytes={len(content)}")

print("\n=== TOC STRUCTURE (first 40 entries) ===")
def print_toc(toc, depth=0, count=[0]):
    for entry in toc:
        if count[0] >= 40:
            return
        if isinstance(entry, tuple):
            section, children = entry
            print("  " * depth + f"[Section] {getattr(section, 'title', section)} -> {getattr(section, 'href', '')}")
            count[0] += 1
            print_toc(children, depth + 1, count)
        else:
            print("  " * depth + f"- {getattr(entry, 'title', entry)} -> {getattr(entry, 'href', '')}")
            count[0] += 1

print_toc(book.toc)

# Scan all documents for headings and book mentions
tag_counts = Counter()
heading_samples = []
target_keywords = ["Genesis", "Tobias", "Tobit", "Judith", "Wisdom", "Ecclesiasticus", "Baruch", "Machabees", "Esther", "Daniel", "Matthew", "Apocalypse"]
keyword_hits = {kw: [] for kw in target_keywords}

for idx, item in enumerate(doc_items):
    soup = BeautifulSoup(item.get_content(), "lxml")
    for tag in soup.find_all(["h1", "h2", "h3", "h4", "h5", "h6"]):
        tag_counts[tag.name] += 1
        txt = " ".join(tag.get_text().split())
        if txt and len(heading_samples) < 80:
            heading_samples.append((idx, item.get_name(), tag.name, txt[:120]))
    full_text = soup.get_text()
    for kw in target_keywords:
        if len(keyword_hits[kw]) < 3 and re.search(rf"\b{kw}\b", full_text, re.IGNORECASE):
            keyword_hits[kw].append((idx, item.get_name(), len(full_text)))

print("\n=== HEADING TAG COUNTS ===")
for k, v in sorted(tag_counts.items()):
    print(f"  {k}: {v}")

print("\n=== SAMPLE HEADINGS ===")
for idx, name, tag, txt in heading_samples[:50]:
    print(f"  [{idx:3d}] {name} <{tag}>: {txt}")

print("\n=== KEYWORD HITS (first 3 docs each) ===")
for kw, hits in keyword_hits.items():
    print(f"  {kw}: {hits}")

# Print raw HTML snippet from a few representative docs (Genesis, Tobias/Ecclesiasticus/1 Machabees, Matthew)
sample_indices = set()
for kw in ["Genesis", "Tobias", "Ecclesiasticus", "Machabees", "Matthew"]:
    if keyword_hits[kw]:
        # Pick the second hit if available (first might be TOC)
        hit = keyword_hits[kw][1] if len(keyword_hits[kw]) > 1 else keyword_hits[kw][0]
        sample_indices.add((kw, hit[0]))

print("\n=== SAMPLE HTML SNIPPETS ===")
for kw, idx in sorted(sample_indices, key=lambda x: x[1]):
    item = doc_items[idx]
    soup = BeautifulSoup(item.get_content(), "lxml")
    body = soup.body or soup
    print(f"\n--- Sample for {kw} (doc [{idx}] {item.get_name()}) ---")
    elements = [el for el in body.find_all(["h1", "h2", "h3", "h4", "p", "div"], recursive=True) if el.get_text(strip=True)]
    shown = 0
    for el in elements:
        # Skip wrapper divs that contain many p tags
        if el.name == "div" and el.find("p"):
            continue
        html_str = str(el)
        if len(html_str) > 350:
            html_str = html_str[:350] + "..."
        print(f"  {html_str}")
        shown += 1
        if shown >= 15:
            break
