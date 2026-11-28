"""Two-pass Table of Contents resolution:
1. Build the report once (TOC page numbers blank) and render it to PDF.
2. Search each PDF page's text for each heading, record its first page.
3. Cache the result in toc_page_map.json, then rebuild the report so the
   static TOC in build_report.py is filled in with real page numbers.

Run with:  python3 resolve_toc_pages.py
"""
import json
import os
import subprocess
import sys

import fitz  # pymupdf

HERE = os.path.dirname(os.path.abspath(__file__))
DOCX = os.path.join(HERE, "Fake_News_Detection_Project_Report.docx")
PDF = os.path.join(HERE, "Fake_News_Detection_Project_Report.pdf")
PAGE_MAP_PATH = os.path.join(HERE, "toc_page_map.json")


def build_docx():
    subprocess.run([sys.executable, "build_report.py"], cwd=HERE, check=True)


def convert_to_pdf():
    subprocess.run(
        ["soffice", "--headless", "--convert-to", "pdf", DOCX],
        cwd=HERE, check=True, capture_output=True,
    )


def extract_page_map(entries):
    doc = fitz.open(PDF)
    # Normalise whitespace: long headings wrap across lines in the PDF, which
    # would otherwise break an exact substring match against the one-line
    # heading text.
    page_texts = [" ".join(page.get_text().split()) for page in doc]

    # The Table of Contents page itself lists every heading's text as plain
    # TOC entries, so it must be excluded from the search -- otherwise every
    # heading "matches" on the TOC page instead of its real location.
    toc_page_index = next(
        (i for i, t in enumerate(page_texts) if "TABLE OF CONTENTS" in t), None
    )

    page_map = {}
    search_from = 0
    for level, text in entries:
        needle = " ".join(text.split())
        found_page = None
        for i in range(search_from, len(page_texts)):
            if i == toc_page_index:
                continue
            if needle in page_texts[i]:
                found_page = i + 1  # 1-indexed page number
                search_from = i
                break
        if found_page is None:
            print(f"WARNING: heading not found in PDF text: {text!r}")
            continue
        page_map[text] = found_page
    doc.close()
    return page_map


def read_toc_entries():
    """Extracts the TOC_ENTRIES list literal from build_report.py's source
    text (via bracket matching + eval of just that literal) instead of
    importing the module, which would re-run the whole doc-building script
    as a side effect."""
    src = open(os.path.join(HERE, "build_report.py")).read()
    start = src.index("TOC_ENTRIES = [")
    open_at = src.index("[", start)
    depth = 0
    for i in range(open_at, len(src)):
        if src[i] == "[":
            depth += 1
        elif src[i] == "]":
            depth -= 1
            if depth == 0:
                return eval(src[open_at:i + 1])
    raise ValueError("Could not find end of TOC_ENTRIES list")


def main():
    print("Pass 1: building draft (blank page numbers)...")
    if os.path.exists(PAGE_MAP_PATH):
        os.remove(PAGE_MAP_PATH)
    build_docx()
    convert_to_pdf()

    entries = read_toc_entries()

    print("Resolving page numbers from the rendered PDF...")
    page_map = extract_page_map(entries)
    with open(PAGE_MAP_PATH, "w") as f:
        json.dump(page_map, f, indent=2)
    print(f"Resolved {len(page_map)} / {len(entries)} headings. Saved to {PAGE_MAP_PATH}")

    print("Pass 2: rebuilding with page numbers filled in...")
    build_docx()
    convert_to_pdf()
    print("Done. Final PDF and DOCX regenerated with a populated Table of Contents.")


if __name__ == "__main__":
    main()
