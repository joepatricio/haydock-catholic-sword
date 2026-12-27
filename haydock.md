Agent Handoff: Compile Haydock Catholic Bible Commentary to Native AndBible SWORD Module

1. Objective & Deliverable

Convert the attached Internet Archive EPUB of Haydock's Catholic Bible Commentary (haydock-catholic-bible-comment-haydock-george-leo-3948 or similarly named .epub in the working directory) into a native, verse-indexed SWORD commentary module packaged as a single .zip file ready for import into AndBible (Menu -> Choose documents -> Install from file).

Primary Deliverable: Haydock_Catholic.zip in the project root.

Secondary Deliverable: build_report.txt (or stdout summary) showing total verse entries extracted and per-book counts, explicitly confirming non-zero coverage across all Deuterocanonical books.

Critical Requirement: Do not compile with default KJV versification. Standard KJV versification drops the Deuterocanon (the exact defect in third-party builds like SermonIndex). Compile with -v Catholic (or -v KJVA if requested later).

2. Environment & Constraints

Host: Linux VM (Ubuntu/Debian assumed; verify package manager if otherwise).

Python Isolation: Run Python inside an isolated .venv in the working directory.

System Dependencies:sudo apt-get update && sudo apt-get install -y libsword-utils python3-venv Verify osis2mod is on PATH.

Python Dependencies (inside .venv):python3 -m venv .venv source .venv/bin/activate pip install ebooklib beautifulsoup4 lxml 

No External Cloud Dependencies: Everything runs locally on the VM using the attached .epub.

3. Target Archive Structure

AndBible expects the .zip archive to contain mods.d/ and modules/ at the root level of the zip (no extra outer wrapper directory):

Haydock_Catholic.zip ├── mods.d/ │ └── haydock.conf └── modules/ └── comments/ └── zcom/ └── haydock/ ├── ot.bzv ├── ot.bzs ├── ot.bzz ├── nt.bzv ├── nt.bzs └── nt.bzz 

mods.d/haydock.conf

[Haydock] DataPath=./modules/comments/zcom/haydock/ ModDrv=zCom SourceType=OSIS Encoding=UTF-8 CompressType=ZIP BlockType=BOOK Versification=Catholic Lang=en Description=Haydock's Catholic Bible Commentary (Complete Deuterocanon) About=Compiled from Internet Archive EPUB (haydock-catholic-bible-comment-haydock-george-leo-3948) with full 73-book Catholic versification. 

4. Parsing & Conversion Requirements

Step 1: Inspect the Attached EPUB First

Before writing the final parser, run a quick inspection script against the attached .epub to print:

Total document items (ITEM_DOCUMENT).

Sample headings/HTML tags (<h1>–<h4>, <p>, <div>) from an Old Testament book, a Deuterocanonical book (e.g., Tobias, Ecclesiasticus, 1 Machabees), and a New Testament book.

Exact heading/verse marker format used by this specific Internet Archive OCR/EPUB conversion (e.g., Ver. 1., Verse 1:, 1., CHAP. II., CHAPTER 2, OCR quirks).

Adjust the parser regexes based on what the actual HTML looks like rather than assuming a generic layout.

Step 2: Douay-Rheims / Vulgate → OSIS Book ID Mapping

Internet Archive scans of Haydock use Douay-Rheims spellings. Map all spellings cleanly to OSIS IDs, paying special attention to the Deuterocanon and shifted book names:

Haydock / Douay-Rheims Name(s)OSIS IDNote1 Kings, I Kings1SamVulgate numbering2 Kings, II Kings2SamVulgate numbering3 Kings, III Kings1KgsVulgate numbering4 Kings, IV Kings2KgsVulgate numbering1 Paralipomenon1ChrDouay-Rheims2 Paralipomenon2ChrDouay-Rheims1 EsdrasEzraDouay-Rheims2 Esdras, NehemiasNehDouay-RheimsTobias, TobitTobDeuterocanonJudithJdtDeuterocanonAdditions to EstherAddEsthDeuterocanonWisdomWisDeuterocanonEcclesiasticus, Sirach, EcclusSirDeuterocanonBaruchBarDeuterocanonLetter of Jeremiah, Epistle of JeremiasEpJerDeuterocanon1 Machabees, 1 Maccabees1MaccDeuterocanon2 Machabees, 2 Maccabees2MaccDeuterocanonCanticle of CanticlesSongDouay-RheimsIsaias / Jeremias / EzechielIsa / Jer / EzekDouay-RheimsOsee / Abdias / Jonas / MicheasHos / Obad / Jonah / MicDouay-RheimsHabacuc / Sophonias / AggeusHab / Zeph / HagDouay-RheimsZacharias / MalachiasZech / MalDouay-RheimsApocalypseRevDouay-Rheims 

(Map remaining standard OT/NT books normally.)

Step 3: Emit Valid OSIS XML

Root: <osis xmlns="[http://www.bibletechnologies.net/2003/OSIS/namespace](http://www.bibletechnologies.net/2003/OSIS/namespace)">

<osisText osisIDWork="Haydock" xml:lang="en">

Escape XML special characters (&, <, >) inside commentary text.

Emit commentary sections as:<div type="section" annotateRef="Tob.1.1" annotateType="commentary"> <p>Commentary text...</p> </div> 

If multiple notes map to the same (book, chapter, verse), concatenate them cleanly in order inside the same entry rather than overwriting earlier text.

Do not drop verses that appear in the Deuterocanonical sections or the additions to Daniel/Esther.

Step 4: Compile & Package

mkdir -p build_sword/modules/comments/zcom/haydock build_sword/mods.d osis2mod build_sword/modules/comments/zcom/haydock haydock.osis.xml -v Catholic -z # Write build_sword/mods.d/haydock.conf (cd build_sword && zip -r ../Haydock_Catholic.zip mods.d modules) 

5. Verification & Acceptance Criteria

Before declaring the task complete, verify all of the following:

osis2mod exits cleanly with status 0 and no fatal XML errors.

Print a per-book entry count from the parsed OSIS XML and confirm non-zero entries for: Tob, Jdt, Wis, Sir, Bar, 1Macc, 2Macc (and report counts for AddEsth, EpJer, Dan ch. 13–14 / Sus / Bel / PrAzar depending on how the EPUB places them).

If diatheke is available (libsword-utils), test-query at least one verse from a Deuterocanonical book and one from the OT/NT using a temporary SWORD_PATH:SWORD_PATH=./build_sword diatheke -b Haydock -k "Tob 1:1" SWORD_PATH=./build_sword diatheke -b Haydock -k "Sir 1:1" SWORD_PATH=./build_sword diatheke -b Haydock -k "1Macc 1:1" 

Confirm unzip -l Haydock_Catholic.zip shows mods.d/haydock.conf and modules/comments/zcom/haydock/... directly at the zip root.

Report any malformed OCR headings, unmapped books, or dropped osis2mod keys so they can be inspected if needed.