#!/usr/bin/env python3
"""
Convert the Haydock Catholic Bible Commentary EPUB into a valid OSIS XML
commentary file ready for compilation with `osis2mod -v Catholic -z`.
"""

import glob
import json
import os
import re
import sys
import warnings
from collections import OrderedDict, defaultdict
from xml.sax.saxutils import escape as xml_escape

import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from lxml import etree

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# Complete Douay-Rheims / Vulgate -> OSIS book ID mapping (73 Catholic books)
BOOK_MAP = {
    "GENESIS": "Gen",
    "EXODUS": "Exod",
    "LEVITICUS": "Lev",
    "NUMBERS": "Num",
    "DEUTERONOMY": "Deut",
    "JOSUE": "Josh",
    "JOSHUA": "Josh",
    "JUDGES": "Judg",
    "RUTH": "Ruth",
    "1 KINGS": "1Sam",
    "I KINGS": "1Sam",
    "2 KINGS": "2Sam",
    "II KINGS": "2Sam",
    "3 KINGS": "1Kgs",
    "III KINGS": "1Kgs",
    "4 KINGS": "2Kgs",
    "IV KINGS": "2Kgs",
    "1 PARALIPOMENON": "1Chr",
    "2 PARALIPOMENON": "2Chr",
    "1 ESDRAS": "Ezra",
    "2 ESDRAS": "Neh",
    "NEHEMIAS": "Neh",
    "TOBIAS": "Tob",
    "TOBIT": "Tob",
    "JUDITH": "Jdt",
    "ESTHER": "Esth",
    "JOB": "Job",
    "PSALM": "Ps",
    "PSALMS": "Ps",
    "PROVERBS": "Prov",
    "ECCLESIASTES": "Eccl",
    "CANTICLE OF CANTICLES": "Song",
    "WISDOM": "Wis",
    "ECCLESIASTICUS": "Sir",
    "SIRACH": "Sir",
    "ECCLUS": "Sir",
    "ISAIAS": "Isa",
    "ISAIAH": "Isa",
    "JEREMIAS": "Jer",
    "JEREMIAH": "Jer",
    "LAMENTATIONS": "Lam",
    "BARUCH": "Bar",
    "EZECHIEL": "Ezek",
    "EZEKIEL": "Ezek",
    "DANIEL": "Dan",
    "OSEE": "Hos",
    "HOSEA": "Hos",
    "JOEL": "Joel",
    "AMOS": "Amos",
    "ABDIAS": "Obad",
    "OBADIAH": "Obad",
    "JONAS": "Jonah",
    "JONAH": "Jonah",
    "MICHEAS": "Mic",
    "MICAH": "Mic",
    "NAHUM": "Nah",
    "HABACUC": "Hab",
    "HABAKKUK": "Hab",
    "SOPHONIAS": "Zeph",
    "ZEPHANIAH": "Zeph",
    "AGGEUS": "Hag",
    "HAGGAI": "Hag",
    "ZACHARIAS": "Zech",
    "ZECHARIAH": "Zech",
    "MALACHIAS": "Mal",
    "MALACHI": "Mal",
    "1 MACHABEES": "1Macc",
    "1 MACCABEES": "1Macc",
    "2 MACHABEES": "2Macc",
    "2 MACCABEES": "2Macc",
    "MATTHEW": "Matt",
    "MARK": "Mark",
    "LUKE": "Luke",
    "JOHN": "John",
    "ACTS": "Acts",
    "ROMANS": "Rom",
    "1 CORINTHIANS": "1Cor",
    "2 CORINTHIANS": "2Cor",
    "GALATIANS": "Gal",
    "EPHESIANS": "Eph",
    "PHILIPPIANS": "Phil",
    "COLOSSIANS": "Col",
    "1 THESSALONIANS": "1Thess",
    "2 THESSALONIANS": "2Thess",
    "1 TIMOTHY": "1Tim",
    "2 TIMOTHY": "2Tim",
    "TITUS": "Titus",
    "PHILEMON": "Phlm",
    "HEBREWS": "Heb",
    "JAMES": "Jas",
    "1 PETER": "1Pet",
    "2 PETER": "2Pet",
    "1 JOHN": "1John",
    "2 JOHN": "2John",
    "3 JOHN": "3John",
    "JUDE": "Jude",
    "APOCALYPSE": "Rev",
    "REVELATION": "Rev",
}

# Canonical Catholic book order (for clean OSIS bookGroup ordering)
CATHOLIC_BOOK_ORDER = [
    "Gen", "Exod", "Lev", "Num", "Deut", "Josh", "Judg", "Ruth",
    "1Sam", "2Sam", "1Kgs", "2Kgs", "1Chr", "2Chr", "Ezra", "Neh",
    "Tob", "Jdt", "Esth", "1Macc", "2Macc",
    "Job", "Ps", "Prov", "Eccl", "Song", "Wis", "Sir",
    "Isa", "Jer", "Lam", "Bar", "Ezek", "Dan",
    "Hos", "Joel", "Amos", "Obad", "Jonah", "Mic", "Nah", "Hab", "Zeph", "Hag", "Zech", "Mal",
    "Matt", "Mark", "Luke", "John", "Acts", "Rom", "1Cor", "2Cor", "Gal", "Eph", "Phil", "Col",
    "1Thess", "2Thess", "1Tim", "2Tim", "Titus", "Phlm", "Heb", "Jas",
    "1Pet", "2Pet", "1John", "2John", "3John", "Jude", "Rev",
]

# Classes that mark book boundaries or frontmatter (end any active chapter)
BOUNDARY_CLASSES = {
    "lang-en", "lang-en1", "lang-en2", "lang-en3", "lang-en4", "lang-en5",
    "lang-en6", "lang-en8", "lang-en9", "lang-en10", "lang-en11", "lang-en12",
    "lang-en13", "lang-en14", "lang-en15", "lang-en23",
}

# Section-divider headings (lang-en24) that sit between books, not inside a verse
SECTION_DIVIDERS = {"APOCRYPHA", "ON THE PROPHETS"}

# Regex for chapter headings in lang-en17, e.g. "GENESIS 1", "1 KINGS 26", "CANTICLE OF CANTICLES 8"
CHAPTER_RE = re.compile(r"^(.+?)\s+(\d+)$")

# Regex for verse markers, e.g. "Ver. 1.", "Ver 15.", "Ver. 17–18.", "Ver. 13, 14."
VERSE_RE = re.compile(r"^Ver\.?\s+(\d+)\b")

# Control characters illegal in XML 1.0
ILLEGAL_XML_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_text(text: str) -> str:
    """Normalize whitespace and strip characters illegal in XML 1.0."""
    text = ILLEGAL_XML_RE.sub("", text)
    return " ".join(text.split())


def parse_epub(epub_path: str):
    """Parse EPUB into an ordered mapping of (osis_book, chapter, verse) -> list[str]."""
    book = epub.read_epub(epub_path)
    spine_items = []
    for item_id, _ in book.spine:
        item = book.get_item_with_id(item_id)
        if item and item.get_type() == ebooklib.ITEM_DOCUMENT:
            spine_items.append(item)

    # entries[osis_book][(chapter, verse)] = [para1, para2, ...]
    entries = defaultdict(lambda: OrderedDict())
    stats = {
        "epub_path": epub_path,
        "total_documents": len(spine_items),
        "chapters_parsed": 0,
        "unmapped_books": [],
        "malformed_headings": [],
        "add_esth_entries": 0,
        "dan_13_14_entries": 0,
        "bar_6_entries": 0,
        "remapped_add_esth": [],
    }

    cur_book = None
    cur_chap = None
    cur_verse = None
    seen_add_esth_chap = set()

    for item in spine_items:
        soup = BeautifulSoup(item.get_content(), "lxml")
        for p in soup.find_all("p"):
            cls = " ".join(p.get("class", []))
            txt = clean_text(p.get_text())
            if not txt:
                continue

            if cls in BOUNDARY_CLASSES:
                cur_book = None
                cur_chap = None
                cur_verse = None
                continue

            if cls == "lang-en24" and txt.upper() in SECTION_DIVIDERS:
                cur_book = None
                cur_chap = None
                cur_verse = None
                continue

            if cls == "lang-en17":
                m = CHAPTER_RE.match(txt)
                if not m:
                    stats["malformed_headings"].append(txt)
                    cur_book = None
                    cur_chap = None
                    cur_verse = None
                    continue
                raw_book = m.group(1).strip().upper()
                chap_num = int(m.group(2))
                osis_book = BOOK_MAP.get(raw_book)
                if not osis_book:
                    if raw_book not in stats["unmapped_books"]:
                        stats["unmapped_books"].append(raw_book)
                    cur_book = None
                    cur_chap = None
                    cur_verse = None
                    continue
                cur_book = osis_book
                cur_chap = chap_num
                cur_verse = None
                stats["chapters_parsed"] += 1
                continue

            if cur_book is None or cur_chap is None:
                continue

            # Determine verse number
            vm = VERSE_RE.match(txt)
            if vm:
                cur_verse = int(vm.group(1))
                is_new_verse = True
            else:
                # Chapter intro / note before first Ver. attaches to verse 1;
                # otherwise continuation paragraph appends to current verse.
                if cur_verse is None:
                    cur_verse = 1
                is_new_verse = False

            # Track special Deuterocanonical addition counts
            if cur_book == "Esth" and cur_chap >= 11:
                if is_new_verse or (cur_chap, cur_verse) not in seen_add_esth_chap:
                    if is_new_verse:
                        stats["add_esth_entries"] += 1
                # SWORD Catholic versification ends Esther at Esth.10.3;
                # osis2mod 1.9.0 hangs on Esth.11+. Preserve all Additions to Esther
                # inside Esth.10.3 with clear chapter headings so zero text is lost.
                target_key = (10, 3)
                if target_key not in entries["Esth"]:
                    entries["Esth"][target_key] = []
                if cur_chap not in seen_add_esth_chap:
                    seen_add_esth_chap.add(cur_chap)
                    entries["Esth"][target_key].append(
                        f"[Additions to Esther — Chapter {cur_chap}]"
                    )
                    stats["remapped_add_esth"].append(f"Esth.{cur_chap} -> Esth.10.3")
                entries["Esth"][target_key].append(txt)
                continue

            if cur_book == "Mal" and cur_chap == 4:
                # SWORD Catholic versification combines Malachi 4:1-6 into Malachi 3:19-24
                # (passing Mal.4.x directly hangs osis2mod 1.9.0). Map cleanly to Mal.3.(18 + v).
                mapped_key = (3, 18 + cur_verse)
                if mapped_key not in entries["Mal"]:
                    entries["Mal"][mapped_key] = []
                if is_new_verse:
                    entries["Mal"][mapped_key].append(f"[Malachi 4:{cur_verse}] {txt}")
                else:
                    entries["Mal"][mapped_key].append(txt)
                continue

            if cur_book == "Dan" and cur_chap in (13, 14) and is_new_verse:
                stats["dan_13_14_entries"] += 1
            if cur_book == "Bar" and cur_chap == 6 and is_new_verse:
                stats["bar_6_entries"] += 1

            key = (cur_chap, cur_verse)
            if key not in entries[cur_book]:
                entries[cur_book][key] = []
            entries[cur_book][key].append(txt)

    return entries, stats


def write_osis(entries, osis_path: str):
    """Write parsed commentary entries to a valid OSIS XML file."""
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<osis xmlns="http://www.bibletechnologies.net/2003/OSIS/namespace">',
        '<osisText osisIDWork="Haydock" osisRefWork="commentary" xml:lang="en">',
        '<header>',
        '  <work osisWork="Haydock">',
        '    <title>Haydock\'s Catholic Bible Commentary</title>',
        '    <type type="OSIS">Commentary</type>',
        '    <refSystem>Bible.Catholic</refSystem>',
        '  </work>',
        '</header>',
        '<div type="bookGroup">',
    ]

    total_entries = 0
    per_book_counts = OrderedDict()

    # Emit in canonical Catholic order (followed by any unexpected books if any)
    ordered_books = [b for b in CATHOLIC_BOOK_ORDER if b in entries]
    for b in entries:
        if b not in ordered_books:
            ordered_books.append(b)

    for osis_book in ordered_books:
        book_verses = entries[osis_book]
        per_book_counts[osis_book] = len(book_verses)
        lines.append(f'<div type="book" osisID="{osis_book}">')
        for (chap, verse), paras in sorted(book_verses.items()):
            ref = f"{osis_book}.{chap}.{verse}"
            lines.append(
                f'  <div type="section" annotateRef="{ref}" annotateType="commentary">'
            )
            for para in paras:
                lines.append(f"    <p>{xml_escape(para)}</p>")
            lines.append("  </div>")
            total_entries += 1
        lines.append("</div>")

    lines.append("</div>")
    lines.append("</osisText>")
    lines.append("</osis>")

    with open(osis_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    # Validate well-formedness with lxml
    etree.parse(osis_path)
    return total_entries, per_book_counts


def main():
    epub_files = glob.glob("*.epub")
    if not epub_files:
        print("ERROR: No .epub file found in current directory.", file=sys.stderr)
        sys.exit(1)

    epub_path = epub_files[0]
    osis_path = "haydock.osis.xml"
    stats_path = "parse_stats.json"

    print(f"Parsing {epub_path} ...")
    entries, stats = parse_epub(epub_path)

    print(f"Writing {osis_path} ...")
    total_entries, per_book_counts = write_osis(entries, osis_path)

    stats["total_verse_entries"] = total_entries
    stats["total_books"] = len(per_book_counts)
    stats["per_book_counts"] = per_book_counts

    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)

    print(f"\nParsed {stats['total_books']} books, {stats['chapters_parsed']} chapters, "
          f"{total_entries:,} unique verse entries.")
    print(f"XML validation passed: {osis_path} ({os.path.getsize(osis_path):,} bytes)")
    print(f"Unmapped books: {stats['unmapped_books']}")
    print(f"Malformed headings: {stats['malformed_headings']}")
    print("\nDeuterocanonical book counts:")
    for b in ["Tob", "Jdt", "Esth", "Wis", "Sir", "Bar", "Dan", "1Macc", "2Macc"]:
        print(f"  {b:6s}: {per_book_counts.get(b, 0):4d}")
    print(f"  Additions to Esther (Esth ch. 11-16, appended to Esth.10.3): {stats['add_esth_entries']} verse notes")
    print(f"  Daniel ch. 13-14 (Susanna & Bel/Dragon, inside Dan):         {stats['dan_13_14_entries']} verse notes")
    print(f"  Baruch ch. 6 (Epistle of Jeremias, inside Bar):              {stats['bar_6_entries']} verse notes")


if __name__ == "__main__":
    main()
