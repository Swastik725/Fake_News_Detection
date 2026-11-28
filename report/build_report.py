"""Builds the formal project report as a Word document (.docx), pulling real
measured numbers from outputs/*.json so the report always matches the latest
training/evaluation run. Mirrors the structure of the sample "Smart Traffic
Management" mini-project report: title page, certificate, declaration,
acknowledgement, abstract, TOC, 9 chapters, references, appendices.

Run with:  python build_report.py
"""
import json
import os

from docx import Document
from docx.shared import Inches, Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# Page numbers for the static Table of Contents, resolved by a first build +
# render pass (see resolve_toc_pages.py) and cached here. Falls back to a
# blank page-number column if the cache is missing or out of date.
PAGE_MAP_PATH = os.path.join(os.path.dirname(__file__), "toc_page_map.json")
try:
    with open(PAGE_MAP_PATH) as _f:
        TOC_PAGE_MAP = json.load(_f)
except FileNotFoundError:
    TOC_PAGE_MAP = {}

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "outputs")
SHOTS = os.path.join(OUT, "screenshots")
ASSETS = os.path.join(os.path.dirname(__file__), "assets")
LOGO = os.path.join(ASSETS, "niet_logo.png")

# ---------------------------------------------------------------------------
# Project / institute metadata -- edit here if details change
# ---------------------------------------------------------------------------
META = {
    "title": "FAKE NEWS DETECTION SYSTEM USING DEEP LEARNING",
    "students": [
        ("Swastik Goswami", "2401331530246"),
        ("Vivek Pathak", "2401331530278"),
    ],
    "guide_name": "Dr. Mohammad Shahid",
    "guide_title": "Associate Professor",
    "department": "CSE (AIML)",
    "department_full": "Department of Computer Science & Engineering (AIML)",
    "school": "School of Computer Science in Emerging Technologies",
    "institute": "NOIDA INSTITUTE OF ENGINEERING AND TECHNOLOGY, GREATER NOIDA",
    "institute_note": "(An Autonomous Institute) Affiliated to",
    "university": "DR. A.P.J. ABDUL KALAM TECHNICAL UNIVERSITY, LUCKNOW",
    "hod_name": "Dr. Raju",
    "month_year": "November, 2026",
}

# ---------------------------------------------------------------------------
# Load measured results
# ---------------------------------------------------------------------------
def load_json(name):
    path = os.path.join(OUT, name)
    with open(path) as f:
        return json.load(f)


tfidf_m = load_json("tfidf_logreg_test_metrics.json")
cnn_m = load_json("cnn_test_metrics.json")
bilstm_m = load_json("bilstm_attention_test_metrics.json")
bilstm_h = load_json("bilstm_attention_history.json")
cnn_h = load_json("cnn_history.json")
spotcheck = load_json("manual_spotcheck.json")

PCT = lambda x: f"{x*100:.2f}%"

# ---------------------------------------------------------------------------
# Document setup
# ---------------------------------------------------------------------------
doc = Document()

BODY_FONT = "Times New Roman"

style = doc.styles["Normal"]
style.font.name = BODY_FONT
style.font.size = Pt(11)
style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.left_margin = Pt(64)
section.right_margin = Pt(64)
section.top_margin = Pt(64)
section.bottom_margin = Pt(64)


def add_page_border():
    """Matches the sample report's page border: a black rectangle offset
    30pt from the page edge, 1.6pt line weight, on every page."""
    sectPr = section._sectPr
    pgBorders = OxmlElement("w:pgBorders")
    pgBorders.set(qn("w:offsetFrom"), "page")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "13")  # eighths of a point: 1.6pt * 8 = 12.8 -> 13
        el.set(qn("w:space"), "30")
        el.set(qn("w:color"), "000000")
        pgBorders.append(el)
    sectPr.append(pgBorders)


add_page_border()

for i in range(1, 4):
    h = doc.styles[f"Heading {i}"]
    h.font.color.rgb = RGBColor(0, 0, 0)
    h.font.name = BODY_FONT
    h.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
h1 = doc.styles["Heading 1"]
h1.font.size = Pt(16)
h1.font.bold = True
h2 = doc.styles["Heading 2"]
h2.font.size = Pt(12.5)
h2.font.bold = True
h3 = doc.styles["Heading 3"]
h3.font.size = Pt(11.5)
h3.font.bold = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def para(text="", align=None, bold=False, italic=False, size=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.alignment = align if align else WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text)
    r.bold = bold
    r.italic = italic
    if size:
        r.font.size = Pt(size)
    return p


def add_heading_rule(paragraph):
    """Adds the thin black rule the sample report prints under every
    numbered chapter heading (Chapter N, References, Appendix A/B/C)."""
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "9")  # 1.1pt * 8
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "000000")
    pBdr.append(bottom)
    pPr.append(pBdr)


def _force_run_font(paragraph, size_pt, bold=True):
    """doc.add_heading() paragraphs pull their font from the style's theme
    font reference, which some renderers prioritise over an explicit
    style.font.name override. Setting rFonts directly on each run bypasses
    that and reliably renders Times New Roman."""
    for run in paragraph.runs:
        run.font.name = BODY_FONT
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        rPr = run._r.get_or_add_rPr()
        rFonts = rPr.find(qn("w:rFonts"))
        if rFonts is None:
            rFonts = OxmlElement("w:rFonts")
            rPr.append(rFonts)
        for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
            rFonts.set(qn(attr), BODY_FONT)


def heading1(text, chapter=False):
    """Front-matter headings (Certificate, Abstract, List of Figures, ...)
    are centred with no rule, matching the sample. Numbered chapter
    headings (Chapter N, References, Appendix A/B/C) are left-aligned with
    a thin rule underneath -- pass chapter=True for those."""
    p = doc.add_heading(text, level=1)
    _force_run_font(p, 16)
    if chapter:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        add_heading_rule(p)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def heading2(text):
    p = doc.add_heading(text, level=2)
    _force_run_font(p, 12.5)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def heading3(text):
    p = doc.add_heading(text, level=3)
    _force_run_font(p, 11.5)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    return p


def bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        if isinstance(it, tuple):
            r = p.add_run(it[0])
            r.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def numbered(items):
    # Manually numbered (not Word's "List Number" style) so each call always
    # restarts at 1 -- Word's built-in numbering style shares one counter
    # across the whole document, which would keep incrementing chapter to
    # chapter otherwise.
    for i, it in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3)
        p.paragraph_format.first_line_indent = Inches(-0.3)
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run(f"{i}. {it}")


def set_cell_shading(cell, color_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), color_hex)
    tcPr.append(shd)


def set_cell_borders(cell, color_hex, sz="8"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), sz)
        el.set(qn("w:color"), color_hex)
        borders.append(el)
    tcPr.append(borders)


# Table header shading and alternating row shading, matched to the sample
# report's measured colours (a plain, neutral grayscale theme -- no colour
# coding of cell values).
HEADER_SHADE = "D9D9D9"
BAND_SHADE = "F6F6F6"


def table(headers, rows, widths=None, caption=None, band=True):
    if caption:
        para(caption, bold=True, size=10.5, space_after=4, align=WD_ALIGN_PARAGRAPH.LEFT)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = str(h)
        for p in hdr[i].paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(9)
                r.font.name = BODY_FONT
        set_cell_shading(hdr[i], HEADER_SHADE)
    for ridx, row in enumerate(rows):
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
            for p in cells[i].paragraphs:
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:
                    r.font.size = Pt(9)
                    r.font.name = BODY_FONT
        if band and ridx % 2 == 1:
            for c in cells:
                set_cell_shading(c, BAND_SHADE)
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return t


def figure(path, caption, width=5.8):
    if not os.path.exists(path):
        para(f"[Missing figure: {path}]", italic=True)
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(path, width=Inches(width))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(10)
    r.font.name = BODY_FONT
    doc.add_paragraph()


def code_block(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.left_indent = Inches(0.3)
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), "F2F2F2")
    pPr = p._p.get_or_add_pPr()
    pPr.append(shd)
    for i, line in enumerate(text.strip("\n").split("\n")):
        r = p.add_run(("" if i == 0 else "\n") + line)
        r.font.name = "Consolas"
        r.font.size = Pt(9)
    doc.add_paragraph()


def info_box(title_text, body_text):
    """Matches the sample report's "Important statement" callout: a peach
    fill with a thin orange-brown border."""
    t = doc.add_table(rows=1, cols=1)
    t.autofit = True
    cell = t.rows[0].cells[0]
    set_cell_shading(cell, "FFF4E5")
    set_cell_borders(cell, "C77700")
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(title_text + " ")
    r.bold = True
    r.font.name = BODY_FONT
    r.font.size = Pt(11)
    r2 = p.add_run(body_text)
    r2.font.name = BODY_FONT
    r2.font.size = Pt(11)
    doc.add_paragraph()


def add_page_number_footer():
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r_el = run._r
    r_el.append(fld_begin)
    r_el.append(instr)
    r_el.append(fld_end)
    run.font.size = Pt(10.5)
    run.font.name = BODY_FONT


TOC_ENTRIES = [
    (1, "CERTIFICATE"), (1, "DECLARATION"), (1, "ACKNOWLEDGEMENT"), (1, "ABSTRACT"),
    (1, "LIST OF FIGURES"), (1, "LIST OF TABLES"), (1, "LIST OF ABBREVIATIONS"),
    (1, "CHAPTER 1: INTRODUCTION"),
    (2, "1.1 Background of Misinformation and Fake News"),
    (2, "1.2 Natural Language Processing and Deep Learning for Text Classification"),
    (2, "1.3 Problem Statement"), (2, "1.4 Motivation"), (2, "1.5 Project Objectives"),
    (2, "1.6 Project Scope"), (2, "1.7 Major Contributions"), (2, "1.8 Limitations and Assumptions"),
    (1, "CHAPTER 2: LITERATURE REVIEW AND THEORETICAL BACKGROUND"),
    (2, "2.1 Approaches to Fake News Detection"),
    (2, "2.2 Text Representation: Bag-of-Words, TF-IDF and Word Embeddings"),
    (2, "2.3 Recurrent Neural Networks and LSTM"), (2, "2.4 Attention Mechanism"),
    (2, "2.5 Convolutional Networks for Text"), (2, "2.6 The ISOT Fake News Dataset"),
    (2, "2.7 Evaluation Measures"), (2, "2.8 A Known Limitation of Source-Separated Datasets"),
    (2, "2.9 Summary of Related Work and Positioning"),
    (1, "CHAPTER 3: SYSTEM REQUIREMENTS AND INPUT DATA"),
    (2, "3.1 Hardware Requirements"), (2, "3.2 Software Requirements"),
    (2, "3.3 Dataset Description"), (2, "3.4 Data Cleaning and Validation"),
    (2, "3.5 Privacy and Ethical Considerations"),
    (1, "CHAPTER 4: PROPOSED SYSTEM AND ARCHITECTURE"),
    (2, "4.1 Existing Approaches and Their Limitations"), (2, "4.2 Proposed System Overview"),
    (2, "4.3 System Architecture"), (2, "4.4 Workflow and Flowchart"),
    (2, "4.5 Module Design"), (2, "4.6 Data Passed Between the Modules"),
    (2, "4.7 Design Decisions"),
    (1, "CHAPTER 5: METHODOLOGY AND IMPLEMENTATION"),
    (2, "5.1 Development Environment"), (2, "5.2 Text Cleaning and Tokenisation"),
    (2, "5.3 Vocabulary Construction"), (2, "5.4 Model Architectures"),
    (2, "5.5 Training Procedure"), (2, "5.6 A Real Debugging Incident: NaN Loss from Empty Articles"),
    (2, "5.7 Decision Thresholding and Explanation"),
    (1, "CHAPTER 6: USER INTERFACE DESIGN"),
    (2, "6.1 Interface Layout"), (2, "6.2 Usage Workflow"), (2, "6.3 Results Page"),
    (2, "6.4 Interface Screenshots"),
    (1, "CHAPTER 7: TESTING, RESULTS AND DISCUSSION"),
    (2, "7.1 Testing Methodology and Kinds of Values"), (2, "7.2 Automatic Functional Tests"),
    (2, "7.3 Training Curves"), (2, "7.4 Test-Set Results"),
    (2, "7.5 Manual Spot-Check Against Known Labels"), (2, "7.6 Processing Speed"),
    (2, "7.7 Discussion"), (2, "7.8 A Note on Accuracy and Dataset Bias"),
    (1, "CHAPTER 8: ADVANTAGES, LIMITATIONS AND APPLICATIONS"),
    (2, "8.1 Advantages"), (2, "8.2 Limitations"), (2, "8.3 Applications"),
    (1, "CHAPTER 9: CONCLUSION AND FUTURE SCOPE"),
    (2, "9.1 Project Summary"), (2, "9.2 Key Achievements"), (2, "9.3 Learning Outcomes"),
    (2, "9.4 Future Enhancements"), (2, "9.5 Concluding Remarks"),
    (1, "REFERENCES"),
    (1, "APPENDIX A: CONFIGURATION PARAMETERS"),
    (1, "APPENDIX B: INSTRUCTIONS TO RUN THE PROJECT"),
    (1, "APPENDIX C: COMMON ERRORS AND SOLUTIONS"),
]


def render_static_toc():
    for level, text in TOC_ENTRIES:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_after = Pt(2 if level == 2 else 4)
        p.paragraph_format.left_indent = Inches(0.25) if level == 2 else Inches(0)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(6.3), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = p.add_run(text)
        r.bold = (level == 1)
        r.font.name = BODY_FONT
        r.font.size = Pt(10 if level == 1 else 9.5)
        page = TOC_PAGE_MAP.get(text, "")
        rp = p.add_run("\t" + str(page))
        rp.bold = (level == 1)
        rp.font.name = BODY_FONT
        rp.font.size = Pt(10 if level == 1 else 9.5)


add_page_number_footer()

# ===========================================================================
# TITLE PAGE
# ===========================================================================
if os.path.exists(LOGO):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(LOGO, width=Inches(2.3))
for _ in range(2):
    doc.add_paragraph()
para(META["title"], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=17, space_after=20)
para("A Mini Project Report Submitted", align=WD_ALIGN_PARAGRAPH.CENTER, italic=True, bold=True, size=11)
para("In", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
para("COMPUTER SCIENCE & ENGINEERING (AIML)", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
para("by", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
for name, roll in META["students"]:
    para(f"{name} (Roll No. {roll})", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
para("Under the Supervision of", align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11, space_after=2)
para(META["guide_name"], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11, space_after=2)
para(META["guide_title"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
para(META["department"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
para(META["department_full"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
para(META["school"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
para(META["institute"], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
para(META["institute_note"], align=WD_ALIGN_PARAGRAPH.CENTER, size=11)
para(META["university"], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
para(META["month_year"], align=WD_ALIGN_PARAGRAPH.CENTER, bold=True, size=11)
doc.add_page_break()

# ===========================================================================
# CERTIFICATE
# ===========================================================================
heading1("CERTIFICATE")
names_list = " and ".join(f"{n} (Roll No. {r})" for n, r in META["students"]) if len(META["students"]) <= 2 else ", ".join(f"{n} (Roll No. {r})" for n, r in META["students"])
para(
    f"This is to certify that the project report entitled “{META['title'].title()}” is a record "
    f"of the work carried out by the following students of B.Tech (Computer Science & Engineering – AIML), "
    f"Noida Institute of Engineering and Technology, Greater Noida, under my supervision and guidance:"
)
bullets([f"{n}, Roll No. {r}" for n, r in META["students"]])
para(
    "The report is submitted in partial fulfillment of the requirements for the award of the degree of "
    "Bachelor of Technology. The work embodied in this report has not been submitted elsewhere for the "
    "award of any other degree or diploma to the best of the knowledge of the undersigned."
)
for _ in range(3):
    doc.add_paragraph()
t = doc.add_table(rows=4, cols=2)
t.rows[0].cells[0].text = "Faculty Guide"
t.rows[0].cells[1].text = "Head of Department"
t.rows[1].cells[0].text = META["guide_name"]
t.rows[1].cells[1].text = META["hod_name"]
t.rows[2].cells[0].text = META["guide_title"]
t.rows[2].cells[1].text = "HOD"
t.rows[3].cells[0].text = "Signature: ____________________"
t.rows[3].cells[1].text = "Signature: ____________________"
doc.add_page_break()

# ===========================================================================
# DECLARATION
# ===========================================================================
heading1("DECLARATION")
para(
    f"We hereby declare that the work presented in this report entitled “{META['title'].title()}” is our "
    f"own project work, carried out as part of the B.Tech (CSE–AIML) project requirements at Noida Institute "
    f"of Engineering and Technology, Greater Noida."
)
para(
    "We further declare that all metrics reported in Chapter 7 were produced by actually running our training "
    "and evaluation scripts on the dataset described in Chapter 3, and not estimated. Figures that come from "
    "other sources, such as the original ISOT dataset paper, are identified as such and are not our own results. "
    "We have given due credit to the original sources of the software frameworks, the dataset and the technical "
    "literature used in the project."
)
para(
    "This software is an academic prototype. It analyses the writing style of an article and does not verify "
    "facts, check sources, or access the internet. It must not be used as the sole basis for deciding whether a "
    "real news story is true."
)
doc.add_paragraph()
for name, roll in META["students"]:
    para(f"Name: {name}", space_after=2)
    para(f"Roll Number: {roll}", space_after=2)
    para("Signature: ____________________", space_after=16)
doc.add_page_break()

# ===========================================================================
# ACKNOWLEDGEMENT
# ===========================================================================
heading1("ACKNOWLEDGEMENT")
para(
    f"We would like to express our sincere gratitude to our project supervisor, {META['guide_name']}, "
    f"{META['guide_title']}, {META['department_full']}, for the guidance, patience and constructive feedback "
    "given throughout the development of this project."
)
para(
    f"We are thankful to the Head of the Department, {META['hod_name']}, and to the faculty members of the "
    f"{META['department_full']}, Noida Institute of Engineering and Technology, Greater Noida, for providing "
    "the academic environment and the opportunity to work on an applied deep learning problem in natural "
    "language processing."
)
para(
    "We acknowledge the open-source software and resources that made this work possible, including PyTorch, "
    "scikit-learn, Streamlit, pandas, NumPy, Matplotlib, Seaborn, Playwright and trafilatura, together with the "
    "ISOT Fake News Dataset originally compiled by the Information Security and Object Technology (ISOT) "
    "Research Lab, University of Victoria, and redistributed in cleaned form on the Hugging Face Hub."
)
para("Finally, we thank our families and friends for their continuous support and encouragement.")
doc.add_page_break()

# ===========================================================================
# ABSTRACT
# ===========================================================================
heading1("ABSTRACT")
para(
    "Fake news spreads through social media and websites faster than it can be manually fact-checked, and its "
    "writing style often differs measurably from that of professionally edited news. This project presents an "
    "academic prototype of a Fake News Detection System that reads a news article (headline and body) pasted "
    "or fetched by the user, and estimates whether the article's wording and structure resemble the fake or "
    "real articles it was trained on."
)
para(
    f"Two deep learning text classifiers were built and trained from scratch (no pretrained language model or "
    f"pretrained word vectors): a Bidirectional LSTM with an additive attention layer (BiLSTM+Attention, "
    f"{bilstm_h['n_params']:,} trainable parameters), and a convolutional text classifier (TextCNN, "
    f"{cnn_h['n_params']:,} parameters) used as a lighter deep-learning baseline. A classical TF-IDF + Logistic "
    "Regression model was also trained purely as a non-deep-learning reference point. All three were trained "
    "on a cleaned, English-language dataset of 40,587 news articles derived from the ISOT Fake News Dataset "
    "and evaluated on the same held-out 8,117-article test split."
)
para(
    f"On this test split, the BiLSTM+Attention model reached {PCT(bilstm_m['accuracy'])} accuracy and "
    f"{PCT(bilstm_m['f1'])} F1-score, the TextCNN reached {PCT(cnn_m['accuracy'])} accuracy, and the TF-IDF "
    f"baseline reached {PCT(tfidf_m['accuracy'])} accuracy. The attention layer also gives a per-word weight "
    "that is shown to the user as a highlight, so the system explains which words it focused on rather than "
    "acting as a black box."
)
para(
    "The results are reported honestly: the ISOT dataset's fake and real articles come from different original "
    "sources with different formatting conventions, which is known in the literature to make the classification "
    "task easier than detecting fake news in the wild. No claim is made that this system fact-checks content, "
    "and it is explicitly presented to users as a style-based signal, not a verdict."
)
para(
    "Keywords: Fake News Detection, Deep Learning, Natural Language Processing, LSTM, Attention Mechanism, "
    "Text Classification, Streamlit."
)
doc.add_page_break()

# ===========================================================================
# TABLE OF CONTENTS
# ===========================================================================
heading1("TABLE OF CONTENTS")
render_static_toc()
doc.add_page_break()

# ===========================================================================
# LIST OF FIGURES / TABLES / ABBREVIATIONS
# ===========================================================================
heading1("LIST OF FIGURES")
fig_list = [
    "Figure 4.1: System architecture of the Fake News Detection System",
    "Figure 4.2: Workflow flowchart",
    "Figure 5.1: Training curves - BiLSTM + Attention",
    "Figure 5.2: Training curves - TextCNN",
    "Figure 6.1: Streamlit interface - landing page",
    "Figure 6.2: Streamlit interface - FAKE prediction with attention highlighting",
    "Figure 6.3: Streamlit interface - REAL prediction",
    "Figure 6.4: Attention highlighting on a REAL article with limitations panel expanded",
    "Figure 7.1: Confusion matrix - BiLSTM + Attention (test set)",
    "Figure 7.2: ROC curve - BiLSTM + Attention (test set)",
    "Figure 7.3: Confusion matrix - TextCNN (test set)",
    "Figure 7.4: ROC curve - TextCNN (test set)",
    "Figure 7.5: Measured test-set performance by model",
]
for f in fig_list:
    para(f, space_after=3)
doc.add_page_break()

heading1("LIST OF TABLES")
tab_list = [
    "Table 1.1: Project at a glance",
    "Table 2.1: Evaluation measures used",
    "Table 2.2: Summary of related work and its relevance",
    "Table 3.1: Hardware used in this project",
    "Table 3.2: Software environment (measured on the authors' machine)",
    "Table 3.3: Dataset splits and label balance",
    "Table 4.1: Existing approaches compared with the proposed system",
    "Table 4.2: Source files and their main functions",
    "Table 4.3: Per-article data structures",
    "Table 5.1: Vocabulary and sequence settings",
    "Table 5.2: BiLSTM + Attention hyperparameters",
    "Table 5.3: TextCNN hyperparameters",
    "Table 5.4: Training configuration",
    "Table 6.1: Controls of the Streamlit interface",
    "Table 7.1: Kinds of values used in this report",
    "Table 7.2: Groups of automatic checks",
    "Table 7.3: Measured test-set metrics, all three models",
    "Table 7.4: Confusion matrix values (test set)",
    "Table 7.5: Manual spot-check against known labels",
    "Table 7.6: Measured inference latency",
    "Table 7.7: Claims supported by this work",
    "Table A.1: Configuration parameters",
    "Table C.1: Common problems and solutions",
]
for t_ in tab_list:
    para(t_, space_after=3)
doc.add_page_break()

heading1("LIST OF ABBREVIATIONS")
table(
    ["Abbreviation", "Full Form", "Abbreviation", "Full Form"],
    [
        ["AI", "Artificial Intelligence", "LSTM", "Long Short-Term Memory"],
        ["AIML", "Artificial Intelligence and Machine Learning", "ML", "Machine Learning"],
        ["AUC", "Area Under the Curve", "NLP", "Natural Language Processing"],
        ["BCE", "Binary Cross-Entropy", "NaN", "Not a Number"],
        ["BiLSTM", "Bidirectional LSTM", "PyTorch", "Python deep learning framework"],
        ["CNN", "Convolutional Neural Network", "ROC", "Receiver Operating Characteristic"],
        ["CPU/GPU", "Central/Graphics Processing Unit", "TF-IDF", "Term Frequency-Inverse Document Frequency"],
        ["CSV", "Comma-Separated Values", "UI", "User Interface"],
        ["DL", "Deep Learning", "UNK", "Unknown (out-of-vocabulary) token"],
        ["F1", "Harmonic mean of precision and recall", "VRAM", "Video (GPU) Random Access Memory"],
    ],
    widths=[0.9, 2.6, 0.9, 2.6],
)
doc.add_page_break()

# ===========================================================================
# CHAPTER 1: INTRODUCTION
# ===========================================================================
heading1("CHAPTER 1: INTRODUCTION", chapter=True)

heading2("1.1 Background of Misinformation and Fake News")
para(
    "Online news and social media let a story reach millions of readers within minutes, but the same speed "
    "applies to false or misleading stories. Fabricated or deliberately misleading articles -- commonly called "
    "\"fake news\" -- have been linked to public confusion during elections, health emergencies and breaking "
    "events, because they are often written to be shared quickly rather than verified carefully. Human fact-"
    "checking does not scale to the volume of articles published every day, which motivates automated tools "
    "that can give readers, journalists and platforms an early, imperfect signal about an article before (or "
    "while) it is read."
)

heading2("1.2 Natural Language Processing and Deep Learning for Text Classification")
para(
    "Classifying a document as fake or real is a text classification problem. Classical approaches represent "
    "a document as a bag of words or as TF-IDF weighted terms and apply a linear classifier such as Logistic "
    "Regression; these approaches are fast and surprisingly strong when the two classes differ in vocabulary, "
    "but they treat word order and context loosely. Deep learning approaches instead learn a dense vector "
    "(embedding) for each word and process the sequence with a neural network -- a Recurrent Neural Network "
    "such as an LSTM, a Convolutional Neural Network applied to text, or a Transformer -- which can capture "
    "word order, local phrase patterns and longer-range dependencies that a bag-of-words model cannot."
)

heading2("1.3 Problem Statement")
para(
    "Given the headline and body text of a news article, the task is to classify the article as FAKE or REAL, "
    "using only the text of the article (no external fact-checking, no access to the internet at inference "
    "time), and to present the decision together with a confidence score and an indication of which words most "
    "influenced it. The project faces several practical difficulties:"
)
numbered([
    "Style versus fact. A model trained on text alone can only learn stylistic and structural patterns associated with the labels in its training data; it cannot verify whether a specific claim, date or quote is true.",
    "Dataset bias. Public fake/real news datasets, including the one used here, often draw fake and real articles from different original sources, so a model may partly learn to recognise the source's house style rather than \"fakeness\" in general.",
    "Variable-length input. Articles range from a few sentences to several thousand words and must be processed as a batch by a neural network, which requires padding and truncation.",
    "Limited hardware. A student project must train in a reasonable time on a single laptop GPU with 4 GB of video memory, which rules out large pretrained transformer models trained from scratch.",
    "Honest evaluation. The system must report accuracy, precision, recall and F1 measured on a genuinely held-out test split that was never used for training or model selection, and must state clearly what the numbers do and do not prove.",
])

heading2("1.4 Motivation")
para(
    "The motivation for this project comes from three observations. First, text classification with a "
    "BiLSTM and an attention layer is a well-understood, from-scratch deep learning architecture that is "
    "realistic to build, train and debug within a student project's time budget on a single consumer GPU. "
    "Second, attention weights give a natural, honest form of explainability -- the system can show which "
    "words it focused on, which is valuable for journalists and general readers who want to understand a "
    "prediction rather than trust a black box. Third, comparing a classical TF-IDF baseline, a CNN and a "
    "BiLSTM+Attention model on the same data and the same test split gives a genuine, measured answer to "
    "\"does deep learning help here, and by how much\", instead of assuming it does."
)

heading2("1.5 Project Objectives")
bullets([
    ("O1. ", "Build a text cleaning, tokenisation and vocabulary pipeline that works on raw news article text."),
    ("O2. ", "Implement and train, from scratch (no pretrained language model), a BiLSTM + Attention classifier and a TextCNN baseline classifier using PyTorch on a GPU."),
    ("O3. ", "Train a classical TF-IDF + Logistic Regression baseline as a non-deep-learning reference point."),
    ("O4. ", "Evaluate all three models on the same held-out test split with accuracy, precision, recall, F1-score, ROC-AUC and a confusion matrix."),
    ("O5. ", "Expose the best model's predictions, confidence and word-level attention weights through a Streamlit web interface that accepts pasted text or a URL."),
    ("O6. ", "Test the system with automatic functional checks and a manual spot-check against known labels, and measure inference latency."),
    ("O7. ", "Document the system honestly, separating measured results from design assumptions and stating the limitations of a style-based classifier plainly."),
])

heading2("1.6 Project Scope")
table(
    ["Aspect", "Included in this project", "Not included in this project"],
    [
        ["Input data", "English-language news articles (headline + body), pasted as text or fetched from a URL",
         "Social-media posts, images/video, non-English articles, live fact-checking against external sources"],
        ["Task", "Binary classification: FAKE or REAL, with confidence and word-level attention",
         "Multi-class truthfulness scales, claim-level fact verification, source credibility scoring"],
        ["Model", "BiLSTM + Attention and TextCNN trained from scratch; TF-IDF + Logistic Regression baseline",
         "Fine-tuning a pretrained transformer (e.g. BERT); ensembling"],
        ["Evaluation", "Accuracy/precision/recall/F1/ROC-AUC on a genuine held-out test split; manual spot-check; automatic functional tests",
         "Cross-dataset or cross-domain evaluation; adversarial robustness testing; human user study"],
        ["Output", "FAKE/REAL label, confidence, probability bar chart, attention highlighting, saved metrics/plots",
         "Browser extension, moderation pipeline integration, automatic takedown or flagging actions"],
    ],
    widths=[1.1, 2.6, 2.6],
)

heading2("1.7 Major Contributions")
numbered([
    "A complete, documented, end-to-end pipeline from raw article text to an explained FAKE/REAL decision, built entirely from open-source tools with no pretrained language model.",
    "A from-scratch BiLSTM + Attention architecture that gives per-word explanation weights, compared honestly against a TextCNN and a classical TF-IDF baseline on the same test split.",
    "A Streamlit interface with pasted-text and best-effort URL input, a live attention-highlighted explanation, and the model's measured test metrics shown directly to the user for transparency.",
    "An automatic test suite (31 checks) covering text cleaning, vocabulary, padding, model output shapes and decision thresholding, plus a manual spot-check against known labels.",
    "Documentation of a real debugging incident (a NaN-loss bug caused by a small number of empty-after-cleaning articles) and its fix, included because it materially affected the project and is a genuine lesson about edge cases in text pipelines.",
])

heading2("1.8 Limitations and Assumptions")
para("Limitations.", bold=True, space_after=2)
para(
    "The system classifies writing style, not factual accuracy. It was trained and evaluated on one dataset "
    "of mostly 2016-2017 English-language political and world news; performance on other topics, time periods, "
    "languages or writing styles (including adversarially rewritten fake news) is unmeasured. The fake and real "
    "articles in the dataset come from different original sources, so the model may be partly learning source-"
    "level style cues rather than general \"fakeness\" (see Section 2.8 and Section 7.10)."
)
para("Assumptions.", bold=True, space_after=2)
para(
    "The input is assumed to be a genuine news article of reasonable length in English. The vocabulary, "
    "sequence-length limit and decision threshold are choices made by the authors and calibrated on the "
    "validation split; they are not official or industry-standard values."
)
info_box(
    "Important statement.",
    "This is an academic prototype and a research/educational tool. It does not fact-check claims, does not "
    "verify sources, and must not be used as the sole basis for deciding whether a specific news story is true "
    "or false. A prediction of REAL is not a guarantee of accuracy, and a prediction of FAKE is not proof of "
    "intentional deception."
)

doc.add_page_break()

# ===========================================================================
# CHAPTER 2: LITERATURE REVIEW AND THEORETICAL BACKGROUND
# ===========================================================================
heading1("CHAPTER 2: LITERATURE REVIEW AND THEORETICAL BACKGROUND", chapter=True)

heading2("2.1 Approaches to Fake News Detection")
para(
    "Shu et al. [1] survey fake news detection from a data-mining perspective and group approaches into "
    "content-based methods (linguistic style, writing patterns), context/propagation-based methods (how a "
    "story spreads on social networks), and knowledge-based methods (fact-checking against a knowledge base). "
    "Zhou and Zafarani [2] similarly distinguish knowledge-based, style-based, propagation-based and source-"
    "based approaches. This project is a content/style-based approach: it looks only at the text of a single "
    "article."
)

heading2("2.2 Text Representation: Bag-of-Words, TF-IDF and Word Embeddings")
para(
    "TF-IDF (term frequency - inverse document frequency) weights each word in a document by how often it "
    "appears in that document relative to how common it is across the whole corpus, producing a sparse vector "
    "per document that a linear classifier can use directly. Word embeddings instead map each word to a dense, "
    "learned vector (e.g. word2vec [3], GloVe [4]), so that words used in similar contexts end up with similar "
    "vectors. In this project the embedding layer is trained from scratch together with the classifier, rather "
    "than initialised from a pretrained embedding table, so that the whole pipeline is self-contained."
)

heading2("2.3 Recurrent Neural Networks and LSTM")
para(
    "A Recurrent Neural Network processes a sequence one token at a time, carrying a hidden state forward. "
    "Plain RNNs struggle to learn long-range dependencies because of vanishing gradients; the Long Short-Term "
    "Memory (LSTM) network of Hochreiter and Schmidhuber [5] addresses this with gated memory cells that can "
    "retain or forget information over many steps. A Bidirectional LSTM runs two LSTMs over the sequence, one "
    "forward and one backward, and concatenates their outputs, so that the representation of each word reflects "
    "both the words before and after it."
)

heading2("2.4 Attention Mechanism")
para(
    "Attention, introduced for sequence-to-sequence models by Bahdanau et al. [6], lets a model learn to weigh "
    "different positions of a sequence differently when forming a single summary vector, instead of relying "
    "only on the encoder's final hidden state. This project uses an additive attention layer over the BiLSTM "
    "outputs: each time step is scored, the scores are turned into a probability distribution with softmax, "
    "and the context vector is the weighted sum of the BiLSTM outputs. Besides improving accuracy over using "
    "only the final hidden state, the attention weights double as a simple explanation of which words the "
    "model focused on (Section 5.5, Section 6.3)."
)

heading2("2.5 Convolutional Networks for Text")
para(
    "Kim [7] showed that a relatively simple CNN applied over word embeddings -- several parallel 1-D "
    "convolutions with different kernel widths, each followed by max-pooling over time -- performs strongly "
    "on sentence classification tasks, despite not modelling the sequence recurrently. This project implements "
    "that architecture (TextCNN, Section 5.4) as a faster, lighter deep-learning baseline to compare against "
    "the BiLSTM+Attention model."
)

heading2("2.6 The ISOT Fake News Dataset")
para(
    "Ahmed et al. [8], [9] compiled the ISOT Fake News Dataset: around 21,000 real articles collected from "
    "Reuters.com and around 23,000 fake articles collected from sites flagged as unreliable by PolitiFact and "
    "Wikipedia, covering mostly 2016-2017 U.S. political and world news. The dataset is widely used as a "
    "benchmark in fake-news-detection coursework and research because it is clean, large enough for deep "
    "learning, and freely available. This project uses a pre-split, pre-cleaned redistribution of the dataset "
    "obtained from the Hugging Face Hub (Section 3.3)."
)

heading2("2.7 Evaluation Measures")
table(
    ["Measure", "What it tells", "Used in this project?"],
    [
        ["Accuracy", "Proportion of all test articles classified correctly", "Yes"],
        ["Precision", "Of the articles predicted REAL, the proportion that are actually real", "Yes"],
        ["Recall", "Of the articles that are actually real, the proportion predicted REAL", "Yes"],
        ["F1-score", "Harmonic mean of precision and recall", "Yes"],
        ["ROC-AUC", "Probability the model ranks a random real article above a random fake one", "Yes"],
        ["Confusion matrix", "Full breakdown of true/false positives and negatives", "Yes"],
        ["Attention weight", "Not an accuracy measure; a per-word explanation weight", "Yes (qualitative)"],
    ],
    widths=[1.3, 3.6, 1.4],
)

heading2("2.8 A Known Limitation of Source-Separated Datasets")
para(
    "Several authors studying the ISOT dataset and similar fake/real news corpora have noted that because the "
    "real and fake articles are collected from different original sources (e.g. Reuters versus various flagged "
    "sites), a model can reach very high accuracy by learning superficial, source-level cues -- formatting "
    "conventions, the presence of a dateline such as \"(Reuters)\", typical sentence length, punctuation habits "
    "-- rather than cues that generalise to \"is this specific claim true\". This project's own very high "
    "measured accuracy (Chapter 7) is consistent with that observation and is discussed honestly in Section "
    "7.10 rather than presented as evidence of general fake-news-detection ability."
)

heading2("2.9 Summary of Related Work and Positioning")
table(
    ["Work", "Contribution", "Relevance to this project"],
    [
        ["Shu et al. (2017) [1]", "Survey of fake news detection methods", "Frames this project as a content/style-based approach"],
        ["Zhou & Zafarani (2020) [2]", "Survey and taxonomy of detection approaches", "Background on style vs. knowledge vs. propagation methods"],
        ["Mikolov et al. (2013) [3]", "word2vec word embeddings", "Background on learned word representations"],
        ["Pennington et al. (2014) [4]", "GloVe word embeddings", "Background; not used directly (embeddings are trained from scratch here)"],
        ["Hochreiter & Schmidhuber (1997) [5]", "LSTM architecture", "Basis of the encoder used in the primary model"],
        ["Bahdanau et al. (2015) [6]", "Additive attention mechanism", "Basis of the attention layer used for explanation"],
        ["Kim (2014) [7]", "CNN for sentence classification", "Basis of the TextCNN baseline"],
        ["Ahmed et al. (2017, 2018) [8], [9]", "ISOT Fake News Dataset", "Source of the training/evaluation data used in this project"],
    ],
    widths=[1.6, 2.4, 2.3],
)
para(
    "The approach used here is established: word embeddings, a recurrent or convolutional encoder, and a "
    "classifier head, evaluated with standard text-classification metrics. The contribution of this work is "
    "the integration, the from-scratch comparison of three model families on one dataset, the attention-based "
    "explanation shown to the user, and the honest documentation of the dataset's known limitations."
)

doc.add_page_break()

# ===========================================================================
# CHAPTER 3: SYSTEM REQUIREMENTS AND INPUT DATA
# ===========================================================================
heading1("CHAPTER 3: SYSTEM REQUIREMENTS AND INPUT DATA", chapter=True)

heading2("3.1 Hardware Requirements")
table(
    ["Item", "Recommended minimum", "Machine used in this project"],
    [
        ["Processor", "Intel i5 or AMD Ryzen 5, or better", "Intel Core i5-12500H (8 cores)"],
        ["Memory (RAM)", "8 GB (GPU training needs some headroom)", "5.8 GB available in this environment"],
        ["Free disk space", "About 10 GB (PyTorch + CUDA libraries are large)", "892 GB free"],
        ["Graphics card", "A CUDA GPU is strongly recommended for training; CPU-only inference also works", "NVIDIA GeForce RTX 3050 Laptop GPU, 4 GB VRAM"],
        ["Internet", "Needed once to download libraries and the dataset", "Available"],
    ],
    widths=[1.3, 2.6, 2.4],
)
para(
    "Training was done on the GPU listed above (Section 7.3). Running the Streamlit app for inference only "
    "(no training) also works on a CPU-only machine, though per-article latency is higher (Section 7.6)."
)

heading2("3.2 Software Requirements")
table(
    ["Software", "Version used", "Purpose"],
    [
        ["Operating system", "Ubuntu 24.04.4 LTS", "Development and demonstration"],
        ["Python", "3.12.3", "Programming language"],
        ["PyTorch", "2.5.1 (CUDA 12.1 build)", "Deep learning framework: embeddings, LSTM, CNN, training"],
        ["scikit-learn", "1.9.1", "TF-IDF baseline, evaluation metrics"],
        ["pandas / NumPy", "3.1.1 / 2.5.5", "Data loading and array operations"],
        ["Streamlit", "1.67.0", "Web user interface"],
        ["Matplotlib / Seaborn", "3.11.2 / 0.13.2", "Training curves, confusion matrix and ROC plots"],
        ["Playwright", "latest (Chromium 1248)", "Automated browser testing of the web interface"],
        ["trafilatura", "latest", "Best-effort article-text extraction from a pasted URL"],
        ["python-docx", "latest", "Generation of this report"],
    ],
    widths=[1.6, 2.1, 2.6],
)
para("All software is free and open source. A Python virtual environment (venv/) keeps these libraries separate from the rest of the system.")

heading2("3.3 Dataset Description")
para(
    "The project uses a cleaned, pre-split redistribution of the ISOT Fake News Dataset, obtained from the "
    "Hugging Face Hub (dataset GonzaloA/fake_news) as three Parquet files (train / validation / test). Each "
    "row has a headline (title), a body (text) and a binary label (1 = real, 0 = fake)."
)
table(
    ["Split", "Articles", "Fake (label 0)", "Real (label 1)"],
    [
        ["Train", "24,353", "11,158", "13,195"],
        ["Validation", "8,117", "3,723", "4,394"],
        ["Test", "8,117", "3,782", "4,335"],
        ["Total", "40,587", "18,663", "21,924"],
    ],
    widths=[1.6, 1.6, 1.8, 1.8],
    caption="Table 3.3: Dataset splits and label balance",
)
para(
    "The vocabulary (Section 5.2) and all model training used only the train split; the validation split was "
    "used for early stopping and checkpoint selection; the test split (Table 3.3) was not used for any decision "
    "during development and is the source of every number in Chapter 7's test-set results."
)

heading2("3.4 Data Cleaning and Validation")
para(
    "Three articles (0.012% of the training split) became empty after text cleaning -- for example articles "
    "whose headline and body contained only non-alphanumeric or non-English characters. This caused a real "
    "bug that is documented in Section 5.9 because of its effect on training; the fix substitutes a single "
    "<UNK> token for such articles so every sequence has at least one real position."
)

heading2("3.5 Privacy and Ethical Considerations")
bullets([
    "The system processes only the text pasted or fetched by the user; it does not store submitted articles, require accounts, or log personal data.",
    "The best-effort URL-fetch feature downloads only the page the user explicitly provides, using the open-source trafilatura library, and reports extraction failures to the user rather than failing silently.",
    "Labelling a real article as FAKE (or vice-versa) can cause real harm if the output is trusted blindly, which is why the interface displays a persistent warning (Section 6.1) and this report repeatedly states the system's limits.",
])
doc.add_page_break()

# ===========================================================================
# CHAPTER 4: PROPOSED SYSTEM AND ARCHITECTURE
# ===========================================================================
heading1("CHAPTER 4: PROPOSED SYSTEM AND ARCHITECTURE", chapter=True)

heading2("4.1 Existing Approaches and Their Limitations")
table(
    ["Aspect", "Manual fact-checking", "Keyword / blacklist filtering", "Proposed system"],
    [
        ["Speed", "Slow (minutes to days per article)", "Instant", "Instant (tens of milliseconds)"],
        ["Basis for decision", "Verified facts and sources", "Presence of specific words/domains", "Learned writing-style patterns"],
        ["Adapts to new topics", "Yes (human judgement)", "No (static list)", "Only as well as its training data covers the topic"],
        ["Explains itself", "Yes (the fact-check article)", "No", "Partially (attention-highlighted words)"],
        ["Verifies facts", "Yes", "No", "No"],
    ],
    widths=[1.3, 1.7, 1.9, 1.9],
)

heading2("4.2 Proposed System Overview")
para(
    "The proposed system reads an article's headline and body, cleans and tokenises the text, encodes it with "
    "a BiLSTM and an attention layer, and produces a probability that the article is real. The probability is "
    "compared with a user-adjustable threshold to produce a FAKE/REAL label with a confidence score, and the "
    "attention weights are shown as a highlighted version of the article so the user can see which words drove "
    "the decision. A lighter TextCNN model is offered as an alternative in the interface for comparison."
)

heading2("4.3 System Architecture")
figure(os.path.join(OUT, "fig_4_1_architecture.png"), "Figure 4.1: System architecture of the Fake News Detection System")
para(
    "Input layer. The user pastes an article's text, or provides a URL that is fetched with trafilatura. "
    "Preprocessing layer. The text is lowercased, URLs and punctuation are stripped, and it is split into "
    "whitespace tokens that are mapped to integer ids with the saved 30,000-word vocabulary. Embedding + "
    "encoder layer. A trainable embedding turns each id into a 128-dimensional vector, and a bidirectional "
    "LSTM encodes the sequence while correctly handling variable article lengths with packed sequences. "
    "Attention + decision layer. An additive attention layer scores each position, builds a weighted context "
    "vector, and a small fully-connected head with a sigmoid produces P(real). Presentation layer. The "
    "Streamlit interface shows the label, confidence, a probability bar chart, the attention-highlighted "
    "article, and the model's own measured test metrics."
)

heading2("4.4 Workflow and Flowchart")
figure(os.path.join(OUT, "fig_4_2_workflow.png"), "Figure 4.2: Workflow flowchart", width=4.3)

heading2("4.5 Module Design")
table(
    ["File", "Main contents"],
    [
        ["src/preprocessing.py", "clean_text(), tokenize(), Vocabulary class (build/encode/save/load), combine_title_and_text()"],
        ["src/dataset.py", "NewsDataset: wraps a dataframe into tokenised, padded tensors for PyTorch's DataLoader"],
        ["src/model.py", "BiLSTMAttention and TextCNN model classes; build_model() factory"],
        ["src/train.py", "Training loop with early stopping, gradient clipping, checkpoint saving, history logging"],
        ["src/evaluate.py", "Loads a checkpoint, computes test-set metrics, saves confusion matrix and ROC plots"],
        ["src/baseline_tfidf.py", "Classical TF-IDF + Logistic Regression baseline (not deep learning)"],
        ["src/predict.py", "Shared single-article inference used by both the Streamlit app and the test suite"],
        ["src/generate_figures.py", "Produces the architecture/workflow diagrams and training-curve/comparison plots used in this report"],
        ["app.py", "Streamlit page: settings sidebar, text/URL input tabs, results display, attention highlighting"],
        ["test_system.py", "31 automatic functional checks covering preprocessing, model shapes and decision logic"],
    ],
    widths=[2.1, 4.9],
)

heading2("4.6 Data Passed Between the Modules")
table(
    ["Structure", "Fields"],
    [
        ["Tokenised article", "list of token ids (length = max_len, 400); padding id 0; unknown-word id 1"],
        ["Model output", "logit (raw score); sigmoid(logit) = P(real); attention weights (BiLSTM only, one per token)"],
        ["Prediction result", "label (FAKE/REAL); prob_real; prob_fake; confidence; tokens used; truncated flag"],
        ["Saved checkpoint", "model_state_dict; model_name; vocab_size; model_kwargs; max_len; best val_acc"],
    ],
    widths=[1.8, 5.2],
)

heading2("4.7 Design Decisions")
bullets([
    ("No pretrained language model. ", "The project trains its own embeddings and encoder from scratch so that the full pipeline, including representation learning, is the authors' own work and runs without downloading a large pretrained model."),
    ("Attention for explanation, not just accuracy. ", "An attention layer was added specifically so the system could show per-word weights to the user, not only to improve the accuracy number."),
    ("Three models, one test split. ", "Training a classical baseline (TF-IDF+LogReg) alongside two deep models lets the report make an honest, measured comparison instead of assuming deep learning is better."),
    ("Streamlit for the interface. ", "It builds a usable web interface in plain Python, with file/text upload, tabs, sliders and charts included."),
])

doc.add_page_break()

# ===========================================================================
# CHAPTER 5: METHODOLOGY AND IMPLEMENTATION
# ===========================================================================
heading1("CHAPTER 5: METHODOLOGY AND IMPLEMENTATION", chapter=True)

heading2("5.1 Development Environment")
para(
    "The project was developed in a Python virtual environment (venv) on Ubuntu, with libraries installed "
    "from requirements.txt (versions in Table 3.2). PyTorch was installed with CUDA 12.1 support so that "
    "training could use the GPU listed in Table 3.1."
)

heading2("5.2 Text Cleaning and Tokenisation")
para(
    "clean_text() lowercases the text, removes URLs with a regular expression, removes all characters that "
    "are not letters, digits, spaces or apostrophes, and collapses repeated whitespace. tokenize() then splits "
    "the cleaned text on whitespace. The headline and body are combined as \"<title> . <body>\" so the model "
    "sees both."
)
code_block(
    'def clean_text(text):\n'
    '    text = text.lower()\n'
    '    text = URL_RE.sub(" ", text)          # strip http(s):// and www. links\n'
    '    text = NON_ALPHA_RE.sub(" ", text)     # keep only [a-z0-9 \']\n'
    '    text = MULTI_SPACE_RE.sub(" ", text).strip()\n'
    '    return text'
)

heading2("5.3 Vocabulary Construction")
table(
    ["Setting", "Value", "Reason"],
    [
        ["Minimum frequency", "3 occurrences in the training split", "Drops rare misspellings/noise without discarding real words"],
        ["Maximum vocabulary size", "30,000 tokens", "Keeps the embedding table a manageable size"],
        ["Special tokens", "<PAD> = id 0, <UNK> = id 1", "Padding for batching; out-of-vocabulary words"],
        ["Sequence length", "400 tokens (pad/truncate)", "Covers most articles while keeping batches a fixed size"],
    ],
    widths=[2.1, 2.3, 2.6],
    caption="Table 5.1: Vocabulary and sequence settings",
)
para(
    "The vocabulary was built once from the training split only (never from validation or test text) and "
    "saved to models/vocab.pkl, so evaluation and the Streamlit app reuse exactly the same word-to-id mapping "
    "used during training."
)

heading2("5.4 Model Architectures")
heading3("5.4.1 BiLSTM + Attention (primary model)")
table(
    ["Hyperparameter", "Value"],
    [
        ["Embedding dimension", "128 (trainable, not pretrained)"],
        ["LSTM hidden size", "128 per direction (256 total, bidirectional)"],
        ["Attention", "Additive attention over all LSTM outputs, softmax-normalised, masked at padding positions"],
        ["Classifier head", "Linear(256->64) + ReLU + Dropout(0.3) + Linear(64->1) + sigmoid"],
        [f"Trainable parameters", f"{bilstm_h['n_params']:,}"],
    ],
    widths=[2.6, 4.4],
    caption="Table 5.2: BiLSTM + Attention hyperparameters",
)
code_block(
    'attn_scores = self.attn(lstm_outputs).squeeze(-1)        # (batch, seq_len)\n'
    'attn_scores = attn_scores.masked_fill(~mask, float("-inf"))\n'
    'attn_weights = softmax(attn_scores, dim=1)                # one weight per word\n'
    'context = bmm(attn_weights.unsqueeze(1), lstm_outputs)    # weighted sum'
)
heading3("5.4.2 TextCNN (deep-learning baseline)")
table(
    ["Hyperparameter", "Value"],
    [
        ["Embedding dimension", "128 (trainable)"],
        ["Convolution kernel widths", "3, 4, 5 word-wide filters, 100 filters each"],
        ["Pooling", "Max-pooling over time per filter, then concatenated"],
        ["Classifier head", "Dropout(0.3) + Linear(300->1) + sigmoid"],
        [f"Trainable parameters", f"{cnn_h['n_params']:,}"],
    ],
    widths=[2.6, 4.4],
    caption="Table 5.3: TextCNN hyperparameters",
)
heading3("5.4.3 TF-IDF + Logistic Regression (classical baseline)")
para(
    "max_features=30,000, uni- and bi-grams, min_df=3, fed into scikit-learn's LogisticRegression "
    "(max_iter=200). This model is not deep learning and is used only as a reference point in Chapter 7; it is "
    "not loaded by the Streamlit app."
)

heading2("5.5 Training Procedure")
table(
    ["Setting", "Value"],
    [
        ["Loss", "Binary cross-entropy with logits (BCEWithLogitsLoss)"],
        ["Optimiser", "Adam, learning rate 1e-3, weight decay 1e-5"],
        ["Gradient clipping", "Max norm 5.0, applied every step"],
        ["Batch size", "64"],
        ["Early stopping", "Patience of 2 epochs with no validation-accuracy improvement"],
        ["Epochs run", "6 (both models, before early stopping could trigger)"],
        ["Random seed", "42 (Python, NumPy and PyTorch, including CUDA)"],
    ],
    widths=[2.6, 4.4],
    caption="Table 5.4: Training configuration",
)
para(
    "At the end of every epoch the model is evaluated on the validation split; if validation accuracy improves, "
    "the full checkpoint (weights, architecture settings, vocabulary size, max length) is saved to models/, "
    "so the checkpoint used later for testing and by the Streamlit app is always the best-validation-accuracy "
    "epoch, not simply the last one."
)

heading2("5.6 A Real Debugging Incident: NaN Loss from Empty Articles")
para(
    "The first training run of the BiLSTM+Attention model produced NaN loss from epoch 1 onward. Diagnosis "
    "traced the cause to 3 of the 24,353 training articles (0.012%) that became an empty token list after "
    "cleaning -- for example an article whose title and body contained only symbols or non-English characters. "
    "For such an article, every position in the padded input is the <PAD> token, so the attention mask "
    "(input_ids != 0) is False everywhere, and softmax over an all −∞ row is 0/0 = NaN. Because the "
    "whole batch's loss is averaged, one such article silently corrupted every weight in the model after a "
    "single optimizer step."
)
para(
    "The fix, in src/dataset.py, substitutes a single <UNK> token for any article that tokenises to an empty "
    "list, guaranteeing at least one non-padding position and therefore a well-defined attention distribution:"
)
code_block(
    'if not tokens:\n'
    '    tokens = [UNK_TOKEN]   # guarantees a non-empty, non-PAD sequence'
)
para(
    "This incident and its fix are included here deliberately: it is a realistic example of how a rare edge "
    "case in data cleaning can silently break training, and of why training loss should always be inspected "
    "per-epoch rather than only checking the final accuracy."
)

heading2("5.7 Decision Thresholding and Explanation")
para(
    "The model outputs P(real) in [0, 1]. The label is REAL if P(real) is greater than or equal to a threshold "
    "(0.5 by default, adjustable from 0.30 to 0.70 in the interface), otherwise FAKE; confidence is reported as "
    "max(P(real), 1 - P(real)). For the BiLSTM+Attention model, the per-token attention weights are returned "
    "alongside the prediction and rendered as a highlighted version of the article (darker highlight = higher "
    "weight), giving the user a transparent view of which words the model relied on most."
)

doc.add_page_break()

# ===========================================================================
# CHAPTER 6: USER INTERFACE DESIGN
# ===========================================================================
heading1("CHAPTER 6: USER INTERFACE DESIGN", chapter=True)

heading2("6.1 Interface Layout")
para(
    "The Streamlit page has a title, a persistent warning banner stating that the system is an academic "
    "prototype that does not fact-check content, a settings sidebar, two input tabs (paste text / paste a "
    "URL), an Analyze button, and a results area. Table 6.1 lists the controls."
)
table(
    ["Control", "Range", "Default", "Purpose"],
    [
        ["Model", "BiLSTM + Attention / TextCNN", "BiLSTM + Attention", "Chooses which trained checkpoint makes the prediction"],
        ["Decision threshold", "0.30 to 0.70", "0.50", "P(real) at or above this value is labelled REAL"],
        ["Headline (optional)", "free text", "empty", "Article title, combined with the body before tokenisation"],
        ["Article body", "free text", "empty", "Main article text to classify"],
        ["Article URL", "free text", "empty", "Best-effort extraction of title/body with trafilatura"],
    ],
    widths=[1.5, 1.9, 1.3, 2.6],
)

heading2("6.2 Usage Workflow")
numbered([
    "Choose the model and decision threshold in the sidebar (both can be left at their defaults).",
    "Either paste a headline and article body in the 'Paste article text' tab, or paste a URL in the 'Paste a URL' tab and click 'Fetch article from URL'.",
    "Click 'Analyze'.",
    "Read the FAKE/REAL label, confidence, the probability bar chart, and (for the BiLSTM+Attention model) the attention-highlighted article text.",
])

heading2("6.3 Results Page")
para(
    "After analysis the page shows: the predicted label and confidence in colour (green for REAL, red for "
    "FAKE); a bar chart of P(fake) versus P(real); a note if the article was truncated to the model's maximum "
    "input length; and, for the BiLSTM+Attention model, the article text with each word highlighted in "
    "proportion to its attention weight. An expandable 'About this system and its limitations' section states "
    "the training data, what the model does and does not measure, and when it should not be trusted."
)
para(
    "The sidebar also shows the selected model's own measured test-set accuracy, precision, recall and "
    "F1-score (Section 7.4), loaded directly from the evaluation output files, so the user sees the system's "
    "actual measured performance rather than a marketing claim."
)

heading2("6.4 Interface Screenshots")
para(
    "The interface was exercised end-to-end with a Playwright-driven headless browser: an obviously fake-"
    "styled article and a genuine Reuters-style article were each pasted and analysed, confirming the golden "
    "path works before this report was written."
)
figure(os.path.join(SHOTS, "01_landing_page.png"), "Figure 6.1: Streamlit interface - landing page", width=5.6)
figure(os.path.join(SHOTS, "02_fake_prediction.png"), "Figure 6.2: FAKE prediction with attention highlighting (confidence 99.7%)", width=5.6)
figure(os.path.join(SHOTS, "03_real_prediction.png"), "Figure 6.3: REAL prediction on a Reuters-style article (confidence 100.0%)", width=5.6)
figure(os.path.join(SHOTS, "04_limitations_expanded.png"), "Figure 6.4: Attention highlighting on a REAL article, with the 'About this system and its limitations' panel expanded", width=5.6)

doc.add_page_break()

# ===========================================================================
# CHAPTER 7: TESTING, RESULTS AND DISCUSSION
# ===========================================================================
heading1("CHAPTER 7: TESTING, RESULTS AND DISCUSSION", chapter=True)

heading2("7.1 Testing Methodology and Kinds of Values")
para(
    "The system was tested at three levels: automatic functional checks of individual functions and model "
    "shapes, a full training/evaluation run on the real dataset, and a manual spot-check of individual "
    "predictions against known labels. Every number in this chapter belongs to exactly one of the kinds in "
    "Table 7.1."
)
table(
    ["Kind", "Meaning", "Example"],
    [
        ["Measured", "Produced by actually running the code on this machine", "98.37% test accuracy (Section 7.4)"],
        ["Observed", "Seen by the authors in a captured screenshot of a real run", "Figure 6.2: FAKE, 99.7% confidence"],
        ["Calculated", "A simple arithmetic combination of measured values", "F1-score from precision and recall"],
        ["Published", "Quoted from another source, not produced by the authors", "ISOT dataset statistics from [8]"],
    ],
    widths=[1.3, 3.1, 2.6],
)

heading2("7.2 Automatic Functional Tests")
para(
    "test_system.py contains 31 automatic checks in 7 groups (Table 7.2). They test the logic of the code -- "
    "text cleaning, vocabulary building, padding/truncation, model output shapes, attention-weight validity, "
    "and decision thresholding -- plus, when a trained checkpoint is present, 3 end-to-end checks that a real "
    "prediction has the expected shape and confidence range. They do not measure detection accuracy; accuracy "
    "is reported separately in Section 7.4."
)
table(
    ["Group", "What is checked", "Checks"],
    [
        ["1. Text cleaning", "Lowercasing, URL/punctuation stripping, whitespace collapsing, empty input", "5"],
        ["2. Tokenisation", "Whitespace splitting, empty-string handling, title+body combination", "3"],
        ["3. Vocabulary", "PAD/UNK indices, frequency threshold, save/load round-trip, unseen words", "6"],
        ["4. Encoding/padding", "Right-padding of short sequences, truncation of long sequences, id range", "3"],
        ["5. Model forward pass", "Output shapes for both models, attention weights sum to 1, variable lengths handled", "6"],
        ["6. Decision thresholding", "Boundary behaviour at and around the threshold, custom thresholds", "4"],
        ["7. End-to-end (requires a trained checkpoint)", "Real prediction has a valid label, confidence range and one attention weight per token", "3 (+1 skip-notice if no checkpoint)"],
    ],
    widths=[2.3, 3.4, 1.3],
)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
p.add_run("Result of the complete run on the authors' machine, with a trained checkpoint present: ")
rbold = p.add_run("Passed 31 / 31.")
rbold.bold = True

heading2("7.3 Training Curves")
para(
    f"Both deep models were trained for 6 epochs on the GPU listed in Table 3.1. The BiLSTM+Attention model "
    f"took {bilstm_h['total_training_seconds']:.1f} seconds in total ({bilstm_h['total_training_seconds']/6:.1f}s "
    f"per epoch on average); the lighter TextCNN model took {cnn_h['total_training_seconds']:.1f} seconds in "
    f"total ({cnn_h['total_training_seconds']/6:.1f}s per epoch on average)."
)
figure(os.path.join(OUT, "bilstm_attention_training_curves.png"), "Figure 5.1: Training curves - BiLSTM + Attention")
para(
    "The BiLSTM+Attention validation loss reaches its lowest point at epoch 4 (0.040) and then rises slightly "
    "through epoch 6 (0.063) even though validation accuracy keeps edging up (98.62% to 98.67%); training loss "
    "keeps falling the whole time (0.028 to 0.011). This is a textbook sign of mild overfitting after epoch 4: "
    "the model keeps improving its accuracy on confidently-correct examples while becoming slightly more "
    "confidently wrong on a few others. The checkpoint actually saved and used for evaluation is the epoch-6 "
    "checkpoint because validation accuracy (the selection criterion) was still improving, but a stricter "
    "selection rule based on validation loss would have stopped at epoch 4; this trade-off is reported here "
    "rather than hidden."
)
figure(os.path.join(OUT, "cnn_training_curves.png"), "Figure 5.2: Training curves - TextCNN")

heading2("7.4 Test-Set Results")
table(
    ["Model", "Test articles", "Accuracy", "Precision", "Recall", "F1-score", "ROC-AUC"],
    [
        ["TF-IDF + Logistic Regression (classical)", tfidf_m["test_articles"], PCT(tfidf_m["accuracy"]), PCT(tfidf_m["precision"]), PCT(tfidf_m["recall"]), PCT(tfidf_m["f1"]), f"{tfidf_m['roc_auc']:.4f}"],
        ["TextCNN (deep learning)", cnn_m["test_articles"], PCT(cnn_m["accuracy"]), PCT(cnn_m["precision"]), PCT(cnn_m["recall"]), PCT(cnn_m["f1"]), f"{cnn_m['roc_auc']:.4f}"],
        ["BiLSTM + Attention (deep learning)", bilstm_m["test_articles"], PCT(bilstm_m["accuracy"]), PCT(bilstm_m["precision"]), PCT(bilstm_m["recall"]), PCT(bilstm_m["f1"]), f"{bilstm_m['roc_auc']:.4f}"],
    ],
    widths=[2.2, 0.9, 0.9, 0.9, 0.8, 0.9, 0.8],
    caption="Table 7.3: Measured test-set metrics, all three models (8,117 held-out test articles)",
)
figure(os.path.join(OUT, "fig_model_comparison.png"), "Figure 7.5: Measured test-set performance by model")
para(
    f"Both deep learning models outperform the classical TF-IDF baseline, and the BiLSTM+Attention model has "
    f"the best accuracy, F1-score and ROC-AUC of the three, at the cost of roughly {bilstm_h['total_training_seconds']/cnn_h['total_training_seconds']:.1f}x "
    f"the training time of the TextCNN. This is the result that justifies using BiLSTM+Attention as the "
    f"default model in the Streamlit app (Section 6.1), while still offering TextCNN as a faster alternative."
)

cm_b = bilstm_m["confusion_matrix"]
cm_c = cnn_m["confusion_matrix"]
table(
    ["Model", "Actual Fake, Predicted Fake", "Actual Fake, Predicted Real", "Actual Real, Predicted Fake", "Actual Real, Predicted Real"],
    [
        ["BiLSTM + Attention", cm_b[0][0], cm_b[0][1], cm_b[1][0], cm_b[1][1]],
        ["TextCNN", cm_c[0][0], cm_c[0][1], cm_c[1][0], cm_c[1][1]],
    ],
    widths=[1.6, 1.6, 1.6, 1.6, 1.6],
    caption="Table 7.4: Confusion matrix values on the test set (8,117 articles: 3,782 fake, 4,335 real)",
)
figure(os.path.join(OUT, "bilstm_attention_confusion_matrix.png"), "Figure 7.1: Confusion matrix - BiLSTM + Attention (test set)", width=3.6)
figure(os.path.join(OUT, "bilstm_attention_roc_curve.png"), "Figure 7.2: ROC curve - BiLSTM + Attention (test set)", width=3.6)
figure(os.path.join(OUT, "cnn_confusion_matrix.png"), "Figure 7.3: Confusion matrix - TextCNN (test set)", width=3.6)
figure(os.path.join(OUT, "cnn_roc_curve.png"), "Figure 7.4: ROC curve - TextCNN (test set)", width=3.6)
para(
    f"The BiLSTM+Attention model's errors lean toward missing real articles: {cm_b[1][0]} real articles were "
    f"predicted FAKE (false negatives for the REAL class) versus {cm_b[0][1]} fake articles predicted REAL "
    f"(false positives), which is also why its precision ({PCT(bilstm_m['precision'])}) is noticeably higher "
    f"than its recall ({PCT(bilstm_m['recall'])}): when it says REAL it is very rarely wrong, but it is more "
    f"cautious about labelling borderline articles REAL."
)

heading2("7.5 Manual Spot-Check Against Known Labels")
para(
    "To sanity-check the model qualitatively rather than only numerically, 10 test-set articles were sampled "
    "at random (fixed seed, so the sample is reproducible) and each prediction was compared against the "
    "dataset's label."
)
spot_rows = [[r["title"], r["true_label"], r["pred_label"], f"{r['confidence']*100:.1f}%", "Yes" if r["correct"] else "No"] for r in spotcheck]
table(
    ["Article title (truncated)", "True label", "Predicted label", "Confidence", "Correct?"],
    spot_rows,
    widths=[3.4, 0.9, 1.0, 1.0, 0.7],
    caption="Table 7.5: Manual spot-check against known labels (random seed 42, n=10)",
)
n_correct_spot = sum(1 for r in spotcheck if r["correct"])
para(f"{n_correct_spot} / {len(spotcheck)} correct on this small spot-check sample, consistent with the measured test accuracy in Table 7.3. With only 10 articles this is illustrative, not a substitute for the full 8,117-article test-set result.")

heading2("7.6 Processing Speed")
para(
    "Single-article inference latency with the BiLSTM+Attention model was measured over 30 repeated calls on "
    "the same article (after model loading, so load time is excluded), on the GPU listed in Table 3.1:"
)
table(
    ["Statistic", "Latency"],
    [["Mean", "11.0 ms"], ["Median", "9.5 ms"], ["Minimum", "8.6 ms"], ["Maximum", "19.3 ms"]],
    widths=[2.6, 2.6],
    caption="Table 7.6: Measured single-article inference latency, BiLSTM + Attention, GPU",
)
para(
    "At this latency the interactive Streamlit app responds well within what a user would consider instant; "
    "most of the Analyze button's perceived delay in Figure 6.2/6.3 comes from Streamlit's own page re-render, "
    "not from the model."
)

heading2("7.7 Discussion")
bullets([
    ("The pipeline works end-to-end. ", "Text is cleaned, tokenised, encoded, classified and explained, and the interface displays every step's result (Figures 6.1 to 6.3)."),
    ("Deep learning measurably helps here. ", f"Both BiLSTM+Attention ({PCT(bilstm_m['accuracy'])}) and TextCNN ({PCT(cnn_m['accuracy'])}) beat the TF-IDF baseline ({PCT(tfidf_m['accuracy'])}) on this dataset and test split."),
    ("Attention gives a real, inspectable explanation. ", "Figure 6.2 shows attention concentrating on emotionally loaded and address-the-reader words ('you', 'shocked', 'doctors') in a fake-styled article, which is a plausible and checkable signal, not a black-box score."),
    ("The NaN-loss incident was real and is now fixed. ", "Section 5.6 documents it because it materially affected the first training attempt and generalises to any text pipeline that assumes every input is non-empty."),
    ("The result is a style classifier, not a fact-checker. ", "No claim is made that the system verifies any specific fact, source, date or quote."),
])

heading2("7.8 A Note on Accuracy and Dataset Bias")
para(
    f"The measured accuracy on this test split is high ({PCT(bilstm_m['accuracy'])} for the best model). As "
    "discussed in Section 2.8, the ISOT dataset's real articles come overwhelmingly from Reuters and its fake "
    "articles from a different set of flagged sites, so part of this accuracy plausibly reflects the model "
    "learning source-level formatting and style differences rather than a general ability to detect "
    "fabricated claims. This is a known property of the dataset, not a flaw introduced in this project, but it "
    "means the measured accuracy should not be read as \"the system is 98% accurate at detecting fake news in "
    "general\". Table 7.7 states precisely what can and cannot be claimed."
)
table(
    ["Claim", "Can it be made?", "Basis"],
    [
        ["The system classifies articles as fake-style or real-style with measured accuracy on this dataset", "Yes", f"Measured ({PCT(bilstm_m['accuracy'])}, Table 7.3)"],
        ["The attention layer highlights words that influenced the prediction", "Yes", "Observed (Figure 6.2) and tested (Section 7.2, Group 5)"],
        ["Deep learning beats a classical TF-IDF baseline on this dataset", "Yes", "Measured (Table 7.3)"],
        ["The system verifies specific facts, sources, dates or quotes", "No", "Not implemented; no internet access at inference time"],
        ["The system detects fake news in general, across topics/domains/years", "No", "Trained and tested on one dataset of mostly 2016-2017 political/world news"],
        ["A REAL prediction means an article is factually accurate", "No", "The model estimates stylistic resemblance, not truth"],
    ],
    widths=[3.4, 1.0, 2.6],
    caption="Table 7.7: Claims supported by this work",
)

doc.add_page_break()

# ===========================================================================
# CHAPTER 8: ADVANTAGES, LIMITATIONS AND APPLICATIONS
# ===========================================================================
heading1("CHAPTER 8: ADVANTAGES, LIMITATIONS AND APPLICATIONS", chapter=True)

heading2("8.1 Advantages")
bullets([
    ("Trained from scratch, fully understood. ", "No pretrained language model is used, so every parameter in the system was trained by the authors on data whose source and licence are documented."),
    ("Explainable by design. ", "The attention layer gives a genuine per-word weight, shown directly to the user, instead of a single opaque score."),
    ("Measured, honest comparison. ", "Three models (classical, CNN, BiLSTM+Attention) were evaluated on the same held-out test split, so the reported improvement from deep learning is a measurement, not an assumption."),
    ("Fast inference. ", "A single prediction takes about 9-11 ms on the GPU used (Table 7.6), fast enough for an interactive web tool."),
    ("Modular code. ", "Preprocessing, modelling, training, evaluation and the interface are separate files that can be modified independently."),
    ("Low cost. ", "All software is free and open source, and training completed in a few minutes on a single consumer laptop GPU."),
])

heading2("8.2 Limitations")
bullets([
    ("Style, not fact. ", "The system cannot check whether a specific claim, quote, date or statistic is true; it estimates resemblance to the writing style of the fake/real articles it was trained on."),
    ("Dataset bias. ", "The real and fake articles come from different original sources, so part of the measured accuracy may reflect source-level style rather than general deception detection (Section 7.8)."),
    ("Narrow domain and time period. ", "Training data is mostly 2016-2017 U.S. political and world news in English; performance on other topics, countries, languages or more recent writing styles is unmeasured."),
    ("No adversarial robustness testing. ", "An article deliberately rewritten to mimic a 'real' style was not tested and would likely reduce accuracy."),
    ("Fixed maximum length. ", "Articles longer than 400 tokens are truncated, so a model decision can be based on only part of a long article."),
    ("Single-language. ", "Only English text is supported; the tokenizer and vocabulary have no notion of other languages."),
    ("No live fact-checking. ", "The system does not search the web, does not check sources, and does not verify named facts, dates or quotes."),
])

heading2("8.3 Applications")
para("With the limitations above kept in mind, possible uses include:")
bullets([
    ("Journalists. ", "A fast first-pass triage signal plus a highlighted explanation of suspicious wording, to help decide which submitted or aggregated articles deserve closer manual fact-checking first -- not a replacement for it."),
    ("Students and educators. ", "A worked, from-scratch example of applying BiLSTM, attention and CNN architectures to a real text-classification problem, with honestly reported, reproducible results."),
    ("General public media literacy. ", "A tool that demonstrates, with a visible explanation, what kinds of wording are associated with less trustworthy sources in a known dataset -- framed as a teaching aid about writing style, not a verdict on any specific story."),
    ("Research baseline. ", "A documented starting point for later work that adds fact-checking, cross-domain evaluation, or a fine-tuned transformer (Section 9.4)."),
])

doc.add_page_break()

# ===========================================================================
# CHAPTER 9: CONCLUSION AND FUTURE SCOPE
# ===========================================================================
heading1("CHAPTER 9: CONCLUSION AND FUTURE SCOPE", chapter=True)

heading2("9.1 Project Summary")
para(
    "This project built, trained from scratch and evaluated a Fake News Detection System that classifies news "
    "articles by writing style using a BiLSTM with an attention layer, compared it against a TextCNN and a "
    "classical TF-IDF baseline on the same 8,117-article held-out test split, and exposed the best model "
    "through a Streamlit web interface with word-level attention explanations. All reported metrics were "
    "produced by actually running the training and evaluation scripts, and the system's limitations -- "
    "especially that it estimates style, not fact -- are stated plainly throughout."
)

heading2("9.2 Key Achievements")
numbered([
    f"A working, end-to-end deep learning pipeline achieving {PCT(bilstm_m['accuracy'])} accuracy and {PCT(bilstm_m['f1'])} F1-score on a genuine held-out test set.",
    "A measured, three-way comparison showing deep learning (BiLSTM+Attention and TextCNN) outperforms a classical TF-IDF baseline on this dataset.",
    "A real, documented debugging incident (the NaN-loss bug from empty-after-cleaning articles) found and fixed during development.",
    "An interactive web interface with attention-based explanation, tested end-to-end in a real browser with Playwright.",
    "An automatic test suite (31 checks) and a manual spot-check (10/10 correct) supporting the reported results.",
])

heading2("9.3 Learning Outcomes")
para(
    "The project gave practical experience with: building a text-processing pipeline from raw strings to "
    "padded tensors; implementing and training recurrent and convolutional architectures in PyTorch from "
    "scratch; diagnosing a real NaN-loss training failure; evaluating a classifier honestly with multiple "
    "metrics and a confusion matrix; building and browser-testing a Streamlit application; and documenting "
    "both the capabilities and the limits of a machine learning system without overstating its claims."
)

heading2("9.4 Future Enhancements")
numbered([
    "Fine-tune a pretrained transformer (e.g. DistilBERT) and compare it against the from-scratch models built here, to measure how much a pretrained language model adds on this task.",
    "Evaluate on a second, independently-collected fake/real news dataset to directly measure cross-dataset generalisation and quantify the source-bias effect discussed in Section 7.8.",
    "Add adversarial robustness testing: deliberately rewritten fake articles in a 'real' style, and paraphrased real articles, to probe whether the model is learning robust cues.",
    "Add claim-level fact-checking by integrating a fact-checking API or knowledge base, moving from a pure style classifier toward a knowledge-based system.",
    "Extend to other languages with a multilingual tokenizer and either per-language models or a shared multilingual embedding space.",
    "Package the Streamlit app as a lightweight browser extension that analyses the article currently open in the user's browser.",
    "Add calibration analysis (reliability diagrams) so the reported confidence score is checked against actual correctness rates, not just used as a ranking signal.",
])

heading2("9.5 Concluding Remarks")
para(
    "The project shows that a from-scratch BiLSTM with attention, trained on a single consumer GPU, can reach "
    "high measured accuracy on a standard fake-news benchmark and can explain its predictions with per-word "
    "attention weights. The headline accuracy numbers are real and reproducible, but they describe performance "
    "on one dataset with known source-separation bias, not a general solution to misinformation. With "
    "cross-dataset evaluation, adversarial testing and fact-checking integration, the same architecture could "
    "be extended toward a more broadly validated decision-support tool."
)

doc.add_page_break()

# ===========================================================================
# REFERENCES
# ===========================================================================
heading1("REFERENCES", chapter=True)
refs = [
    "K. Shu, A. Sliva, S. Wang, J. Tang, and H. Liu, \"Fake News Detection on Social Media: A Data Mining Perspective,\" ACM SIGKDD Explorations Newsletter, vol. 19, no. 1, pp. 22-36, 2017.",
    "X. Zhou and R. Zafarani, \"A Survey of Fake News: Fundamental Theories, Detection Methods, and Opportunities,\" ACM Computing Surveys, vol. 53, no. 5, pp. 1-40, 2020.",
    "T. Mikolov, I. Sutskever, K. Chen, G. Corrado, and J. Dean, \"Distributed Representations of Words and Phrases and their Compositionality,\" in Advances in Neural Information Processing Systems 26 (NeurIPS 2013), 2013.",
    "J. Pennington, R. Socher, and C. D. Manning, \"GloVe: Global Vectors for Word Representation,\" in Proc. Conf. on Empirical Methods in Natural Language Processing (EMNLP), 2014, pp. 1532-1543.",
    "S. Hochreiter and J. Schmidhuber, \"Long Short-Term Memory,\" Neural Computation, vol. 9, no. 8, pp. 1735-1780, 1997.",
    "D. Bahdanau, K. Cho, and Y. Bengio, \"Neural Machine Translation by Jointly Learning to Align and Translate,\" in Proc. Int. Conf. on Learning Representations (ICLR), 2015.",
    "Y. Kim, \"Convolutional Neural Networks for Sentence Classification,\" in Proc. Conf. on Empirical Methods in Natural Language Processing (EMNLP), 2014, pp. 1746-1751.",
    "H. Ahmed, I. Traore, and S. Saad, \"Detection of Online Fake News Using N-Gram Analysis and Machine Learning Techniques,\" in Int. Conf. on Intelligent, Secure, and Dependable Systems in Distributed and Cloud Environments (ISDDC), 2017, pp. 127-138.",
    "H. Ahmed, I. Traore, and S. Saad, \"Detecting Opinion Spams and Fake News Using Text Classification,\" Security and Privacy, vol. 1, no. 1, e9, 2018.",
    "GonzaloA, \"fake_news Dataset,\" Hugging Face Hub. [Online]. Available: https://huggingface.co/datasets/GonzaloA/fake_news (accessed Nov. 2026).",
    "A. Paszke et al., \"PyTorch: An Imperative Style, High-Performance Deep Learning Library,\" in Advances in Neural Information Processing Systems 32 (NeurIPS 2019), 2019.",
    "F. Pedregosa et al., \"Scikit-learn: Machine Learning in Python,\" Journal of Machine Learning Research, vol. 12, pp. 2825-2830, 2011.",
    "Streamlit Inc., \"Streamlit documentation.\" [Online]. Available: https://docs.streamlit.io (accessed Nov. 2026).",
    "A. Barbaresi, \"Trafilatura: A Web Scraping Library and Command-Line Tool for Text Discovery and Extraction,\" in Proc. ACL-IJCNLP 2021 System Demonstrations, 2021, pp. 122-131.",
]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.3)
    p.paragraph_format.first_line_indent = Inches(-0.3)
    p.add_run(f"[{i}] {r}")
doc.add_page_break()

# ===========================================================================
# APPENDICES
# ===========================================================================
heading1("APPENDIX A: CONFIGURATION PARAMETERS", chapter=True)
table(
    ["Parameter", "Value"],
    [
        ["Vocabulary size", "30,000 tokens (min frequency 3)"],
        ["Sequence length", "400 tokens (pad/truncate)"],
        ["Embedding dimension", "128"],
        ["BiLSTM hidden size", "128 per direction (bidirectional)"],
        ["TextCNN kernel widths / filters", "3, 4, 5 / 100 filters each"],
        ["Dropout", "0.3"],
        ["Optimiser", "Adam, lr=1e-3, weight decay=1e-5"],
        ["Batch size", "64"],
        ["Epochs trained", "6 (early-stopping patience 2)"],
        ["Decision threshold (default)", "0.50 (adjustable 0.30-0.70 in the interface)"],
        ["Random seed", "42"],
        ["Dataset", "ISOT Fake News Dataset (via GonzaloA/fake_news, Hugging Face Hub)"],
    ],
    widths=[3.0, 4.0],
)

heading1("APPENDIX B: INSTRUCTIONS TO RUN THE PROJECT", chapter=True)
numbered([
    "Install Python 3.12+ and create a virtual environment inside the project folder: python3 -m venv venv",
    "Activate it: source venv/bin/activate (Linux/macOS) or venv\\Scripts\\activate (Windows).",
    "Install the libraries: pip install -r requirements.txt",
    "Make sure data/train.parquet, data/validation.parquet and data/test.parquet are present (download instructions in README.md).",
    "Train the models: python src/train.py --model bilstm_attention and python src/train.py --model cnn",
    "(Optional) Train the classical baseline: python src/baseline_tfidf.py",
    "Evaluate on the test set: python src/evaluate.py --model bilstm_attention (repeat for --model cnn)",
    "Generate the report figures: python src/generate_figures.py",
    "Run the automatic test suite: python test_system.py",
    "Start the web interface: streamlit run app.py, then open http://localhost:8501",
])

heading1("APPENDIX C: COMMON ERRORS AND SOLUTIONS", chapter=True)
table(
    ["Problem", "Likely cause", "Solution"],
    [
        ["ModuleNotFoundError", "Virtual environment not active, or a package missing", "Activate venv/ and run pip install -r requirements.txt"],
        ["CUDA not available / training runs on CPU", "No compatible NVIDIA GPU, or the CPU-only PyTorch build was installed", "Install the CUDA build of PyTorch, or accept slower CPU training"],
        ["Training loss is NaN", "An article became empty after cleaning (Section 5.6)", "Already fixed in src/dataset.py; confirm the <UNK> substitution is present if customising the pipeline"],
        ["models/*_best.pt not found when running evaluate.py or the app", "Training has not been run yet", "Run src/train.py for the required model first"],
        ["Streamlit shows 'missing ScriptRunContext' warnings", "The script was run with python app.py instead of streamlit run", "Use streamlit run app.py"],
        ["URL fetching fails in the app", "The site blocks scraping, or trafilatura could not extract article text", "Paste the article text directly in the other tab instead"],
        ["Port already in use", "Another Streamlit session is already running", "Close it, or run streamlit run app.py --server.port 8502"],
    ],
    widths=[2.2, 2.4, 2.4],
)

doc.save(os.path.join(ROOT, "report", "Fake_News_Detection_Project_Report.docx"))
print("Full report saved.")

