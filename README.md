# Haydock Catholic Bible Commentary — AndBible SWORD Module

Compiled native, verse-indexed SWORD commentary module (`zCom`, `Versification=Catholic`) of George Leo Haydock's *Catholic Bible Commentary* with complete 73-book Catholic canon and Deuterocanonical coverage. Existing SWORD modules online are often compiled without Deuterocanonical coverage, which has motivated the development of this project.

## Deliverables

- **`Haydock_Catholic.zip`** — Ready-to-import SWORD module archive (`mods.d/haydock.conf` and `modules/comments/zcom/haydock/{ot,nt}.{bzs,bzv,bzz}` at the archive root).
- **`build_report.txt`** — Full per-book entry counts across all 73 books, `diatheke` verification outputs, `unzip -l` archive listing, and `osis2mod` diagnostics.
- **`build_haydock.py`** — Reproducible EPUB-to-OSIS XML converter (`ebooklib`, `beautifulsoup4`, `lxml`).
- **`inspect_epub.py`** — EPUB structure inspection script.
- **`haydock.md`** — Project specification.

## Installing in AndBible

1. Download **`Haydock_Catholic.zip`** to your device.
2. Open **AndBible** → **Menu** → **Choose documents** → **Install from file**.
3. Select `Haydock_Catholic.zip`.
4. Open the **Haydock** commentary alongside any Catholic Bible translation.

## Rebuilding from the EPUB

On a Linux/WSL environment, run:

```bash
sudo apt-get update && sudo apt-get install -y libsword-utils diatheke python3-venv zip
python3 -m venv .venv
source .venv/bin/activate
pip install ebooklib beautifulsoup4 lxml

python build_haydock.py
mkdir -p build_sword/modules/comments/zcom/haydock build_sword/mods.d
osis2mod build_sword/modules/comments/zcom/haydock haydock.osis.xml -v Catholic -z
```

Then write `build_sword/mods.d/haydock.conf` and zip `mods.d` and `modules` from inside `build_sword/`.

### Source

Haydock's Catholic Bible Commentary
Rev. George Leo Haydock
Edward Dunigan and Brother, 1859

Public domain.
Digitized source: Internet Archive
https://archive.org/details/haydock-catholic-bible-comment-haydock-george-leo-3948
