#!/usr/bin/env python3
"""Build DOCX/PDF manuscript pack for Computer Communications resubmission."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
PRODUCT_FIG = REPO / "product" / "results" / "figures"
PACK = ROOT / "برای-ثبت"
LIB = Path(
    "/cursor/stores/bc-e09a7ff0-2ccf-452f-8813-dc21cad06c08/docs/articles/"
    "3-RESUB-DEC15/adaptive-routing-og-telecom"
)


def set_run_font(run, name="Times New Roman", size=12, bold=False):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), name)
    run.font.size = Pt(size)
    run.bold = bold


def add_para(doc, text, size=12, bold=False, center=False, space_after=8):
    p = doc.add_paragraph()
    if center:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.DOUBLE
    run = p.add_run(text)
    set_run_font(run, size=size, bold=bold)
    return p


def build_manuscript_docx(md_text: str, out: Path, anonymised: bool = False):
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)

    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

    lines = md_text.splitlines()
    i = 0
    # Author block first (as required)
    author_block = []
    while i < len(lines) and not lines[i].startswith("# "):
        if lines[i].strip():
            author_block.append(lines[i].strip().rstrip("  "))
        i += 1
    if anonymised:
        add_para(doc, "[Author details omitted for anonymised review]", center=True, bold=True)
    else:
        for j, line in enumerate(author_block):
            add_para(doc, line, size=12 if j else 14, bold=(j == 0), center=True, space_after=2)

    # Title
    if i < len(lines) and lines[i].startswith("# "):
        add_para(doc, lines[i][2:].strip(), size=14, bold=True, center=True, space_after=12)
        i += 1

    fig_map = {
        "Figure 1": "fig1_critical_delivery.png",
        "Figure 2": "fig2_noncritical_cost.png",
        "Figure 3": "fig3_utility_failover.png",
        "Figure 4": "fig4_heatmap_delivery.png",
    }
    inserted = set()

    buf = []
    def flush():
        nonlocal buf
        if not buf:
            return
        text = " ".join(buf).strip()
        buf = []
        if not text:
            return
        if text.startswith("**Keywords:**"):
            add_para(doc, text.replace("**", ""), size=12, bold=False)
            return
        add_para(doc, text)

    while i < len(lines):
        line = lines[i]
        if line.startswith("## "):
            flush()
            add_para(doc, line[3:].strip(), size=12, bold=True, space_after=6)
        elif line.startswith("### "):
            flush()
            add_para(doc, line[4:].strip(), size=12, bold=True, space_after=4)
        elif line.startswith("!["):
            flush()
        elif line.strip() == "":
            flush()
        else:
            buf.append(line.strip())
            # Insert figures near first mention
            for label, fname in fig_map.items():
                if label in line and fname not in inserted:
                    flush()
                    img = ROOT / "figures" / fname
                    if img.exists():
                        p = doc.add_paragraph()
                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        run = p.add_run()
                        run.add_picture(str(img), width=Inches(5.8))
                        cap = doc.add_paragraph()
                        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                        cr = cap.add_run(f"{label}. Empirical results from the reproducible suite.")
                        set_run_font(cr, size=10)
                        inserted.add(fname)
        i += 1
    flush()

    # Ensure remaining figures appended if not mentioned early
    for label, fname in fig_map.items():
        if fname not in inserted:
            img = ROOT / "figures" / fname
            if img.exists():
                p = doc.add_paragraph()
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run()
                run.add_picture(str(img), width=Inches(5.8))
                cap = doc.add_paragraph()
                cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
                cr = cap.add_run(f"{label}. Empirical results from the reproducible suite.")
                set_run_font(cr, size=10)

    doc.save(out)


def write_simple_docx(path: Path, title: str, paragraphs: list[str]):
    doc = Document()
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    add_para(doc, title, size=14, bold=True, center=True)
    for t in paragraphs:
        add_para(doc, t)
    doc.save(path)


def main():
    PACK.mkdir(parents=True, exist_ok=True)
    (ROOT / "figures").mkdir(exist_ok=True)
    for f in PRODUCT_FIG.glob("fig*.png"):
        if "critical_delay" in f.name:
            continue
        shutil.copy2(f, ROOT / "figures" / f.name)
    for f in PRODUCT_FIG.glob("fig*.pdf"):
        if "critical_delay" in f.name:
            continue
        shutil.copy2(f, ROOT / "figures" / f.name)

    md = (ROOT / "manuscript.md").read_text(encoding="utf-8")
    ms = PACK / "COMCOM-Adaptive-Routing-OG-Telecom-manuscript.docx"
    ms_anon = PACK / "COMCOM-Adaptive-Routing-OG-Telecom-manuscript-ANONYMISED.docx"
    build_manuscript_docx(md, ms, anonymised=False)
    build_manuscript_docx(md, ms_anon, anonymised=True)

    # PDF via pandoc from markdown (Times New Roman via mainfont if xelatex available)
    pdf = PACK / "COMCOM-Adaptive-Routing-OG-Telecom-manuscript.pdf"
    md_tmp = PACK / "_manuscript_body.md"
    md_tmp.write_text(md, encoding="utf-8")
    # Embed figures with absolute paths; use Liberation Serif (Times-compatible) on Linux
    fig_dir = ROOT / "figures"
    extra = "\n\n".join(
        [
            f"![Figure 1]({fig_dir / 'fig1_critical_delivery.png'})",
            f"![Figure 2]({fig_dir / 'fig2_noncritical_cost.png'})",
            f"![Figure 3]({fig_dir / 'fig3_utility_failover.png'})",
            f"![Figure 4]({fig_dir / 'fig4_heatmap_delivery.png'})",
        ]
    )
    # Avoid exotic unicode that breaks default LaTeX fonts
    body = (
        md.replace("≪", "<<")
        .replace("≈", "~")
        .replace("–", "-")
        .replace("—", "-")
    )
    md_tmp.write_text(body + "\n\n" + extra, encoding="utf-8")
    cmd = [
        "pandoc",
        str(md_tmp),
        "-o",
        str(pdf),
        "--pdf-engine=xelatex",
        "-V",
        "mainfont=Liberation Serif",
        "-V",
        "geometry:margin=1in",
    ]
    subprocess.run(cmd, check=True)
    print("PDF written with Liberation Serif (Times-compatible metrics)")

    write_simple_docx(
        PACK / "cover-letter.docx",
        "Cover letter — Computer Communications",
        [
            "Dear Editor,",
            "Please find enclosed the manuscript “Adaptive Multi-Criteria Data Routing for Heterogeneous Oil and Gas Field Telecom Networks: An Empirical Evaluation” for consideration in Computer Communications.",
            "This is an empirical networking study on criticality-aware multi-criteria routing over heterogeneous industrial/field telecom paths (Ethernet, cellular/5G-class, LEO/GEO), evaluated on public Internet Topology Zoo topologies with multi-seed statistics, baselines, ablations and sensitivity analysis. The work fits the journal’s scope on computer and communication networks and next-generation network technologies.",
            "A prior design-only version was desk-rejected by Nuclear Engineering and Technology (Ms. No. NETJOURNAL-D-26-02676) as below the journal’s quality standard and out of topical fit. The present manuscript is rewritten as a full empirical paper (not a design study), with a runnable reproducible pipeline and measured simulation metrics. A related design-study submission remains under consideration elsewhere under a different framing; this empirical COMCOM manuscript is distinct in title, methods and results. We will choose the subscription (non-OA) route (SUB-0 / no APC).",
            "Suggested article type: Research paper. Single anonymised review is understood.",
            "Sincerely,",
            "Mohammad Parsa Sohrabi (محمد پارسا سهرابی)",
            "Petro Pala Toos, Tehran, Iran — personal capacity",
            "oil.ms.sohrabi@gmail.com",
        ],
    )

    highlights = [
        "Fuzzy-AHP criticality-aware routing on Topology Zoo heterogeneous overlays",
        "Critical delivery 86.9% vs 79.4% shortest-path (20 seeds, p≪0.001)",
        "≈14.5% lower non-critical path cost versus delay-shortest routing",
        "Event-driven critical failover ≈25 ms versus timeout baselines",
        "Reproducible maturity level 5 pipeline with released results.json",
    ]
    (PACK / "highlights.txt").write_text("\n".join(f"• {h}" for h in highlights) + "\n", encoding="utf-8")
    write_simple_docx(PACK / "highlights.docx", "Highlights", [f"• {h}" for h in highlights])

    write_simple_docx(
        PACK / "declaration.docx",
        "Author declarations",
        [
            "Author: Mohammad Parsa Sohrabi (محمد پارسا سهرابی), Petro Pala Toos, Tehran, Iran (personal capacity). Email: oil.ms.sohrabi@gmail.com",
            "Declaration of competing interest: The author declares that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.",
            "Funding: None.",
            "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process: During the preparation of this work the author used Cursor/AI coding assistants to help implement the simulation pipeline and to edit manuscript language. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the published article.",
        ],
    )

    write_simple_docx(
        PACK / "data-availability.docx",
        "Data availability",
        [
            "Internet Topology Zoo GraphML topologies used in this study are included in the companion repository under product/data/topology/ (Knight et al., IEEE JSAC 2011; https://doi.org/10.1109/JSAC.2011.111002).",
            "Simulation outputs are available as product/results/results.json and product/results/runs.csv. Link-model parameter citations are listed in product/data/SOURCES.md.",
            "The full reproducible pipeline is available in the GitHub repository parsasohrab1/articles-adaptive-data-routing-og-telecom (product/).",
        ],
    )

    write_simple_docx(
        PACK / "TITLE-PAGE-author-details.docx",
        "Title page — author details",
        [
            "Mohammad Parsa Sohrabi (محمد پارسا سهرابی)",
            "Affiliation: Petro Pala Toos, Tehran, Iran (personal capacity)",
            "Email: oil.ms.sohrabi@gmail.com",
            "Title: Adaptive Multi-Criteria Data Routing for Heterogeneous Oil and Gas Field Telecom Networks: An Empirical Evaluation",
            "Target journal: Computer Communications (Elsevier)",
        ],
    )

    journal_md = """# Journal choice — adaptive routing OG telecom (resubmission)

**Rejected host (do not resubmit there):** Nuclear Engineering and Technology — Ms. No. NETJOURNAL-D-26-02676 (desk quality rejection; out of scope).

**Also live elsewhere (design study):** Geoenergy Science and Engineering GEOEN47946 — keep that design-study track separate; this pack is a distinct empirical networking paper.

**Chosen:** Computer Communications (Elsevier)

**Portal / submission URL:** https://www.editorialmanager.com/comcom/  
**Journal home:** https://www.sciencedirect.com/journal/computer-communications  
**Guide for authors:** https://www.sciencedirect.com/journal/computer-communications/publish/guide-for-authors  
**Open access options:** https://www.sciencedirect.com/journal/computer-communications/publish/open-access-options

**Peer review:** single anonymised

**APC / OA track:** Hybrid. **Subscription / SUB-0 = USD 0 APC.** Gold OA APC is listed (~USD 2490) — do **not** select Gold OA. At acceptance / rights form: choose subscription / publish under the subscription model.

**Why this journal:** Q1/Q2 telecommunications / computer networks scope matches multi-criteria routing, heterogeneous access and failover evaluation. Fits first empirical networking submission better than a nuclear engineering or pure geoscience venue. No APC on the subscription route.

**Author:** Mohammad Parsa Sohrabi (محمد پارسا سهرابی)  
**Affiliation:** Petro Pala Toos, Tehran, Iran (personal capacity)  
**Email:** oil.ms.sohrabi@gmail.com

## Sanctions note
Elsevier geographic sanctions include Iran. Publishing allowed if author is not SDN and publishes in personal capacity; employment at a government-controlled academic/research institution does not by itself disqualify (elsevier.com trade-sanctions).

## Status
`pack_ready` — agent does **not** complete password/2FA/ORCID OAuth/payment steps in the portal.
"""
    (PACK / "JOURNAL.md").write_text(journal_md, encoding="utf-8")
    (ROOT / "JOURNAL.md").write_text(journal_md, encoding="utf-8")

    meta = {
        "id": "adaptive-routing-og-telecom-comcom-resub",
        "title": "Adaptive Multi-Criteria Data Routing for Heterogeneous Oil and Gas Field Telecom Networks: An Empirical Evaluation",
        "host": "Computer Communications",
        "portal": "https://www.editorialmanager.com/comcom/",
        "guide": "https://www.sciencedirect.com/journal/computer-communications/publish/guide-for-authors",
        "ms": "COMCOM-Adaptive-Routing-OG-Telecom-manuscript.docx",
        "pdf": "COMCOM-Adaptive-Routing-OG-Telecom-manuscript.pdf",
        "status": "pack_ready",
        "author": "Mohammad Parsa Sohrabi",
        "email": "oil.ms.sohrabi@gmail.com",
        "affiliation": "Petro Pala Toos, Tehran, Iran (personal capacity)",
        "oa_track": "subscription_SUB-0_no_APC",
        "prior_reject": "NETJOURNAL-D-26-02676 Nuclear Engineering and Technology",
        "related_under_review": "GEOEN47946 design-study track (separate)",
        "maturity_level": 5,
        "product_repo_path": "product/",
        "updated": "2026-12-15 Asia/Tehran",
    }
    (PACK / "META.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (PACK / "CHECKLIST.md").write_text(
        "\n".join(
            [
                "# Submission checklist — Computer Communications",
                "",
                "- [ ] Title page with author details",
                "- [ ] Manuscript DOCX (editable; Times New Roman)",
                "- [ ] Anonymised manuscript (if portal asks)",
                "- [ ] Highlights (3–5 bullets, ≤85 chars each)",
                "- [ ] Cover letter",
                "- [ ] Declarations (competing interest + GenAI)",
                "- [ ] Data availability statement",
                "- [ ] Choose subscription / NOT Gold OA",
                "- [ ] Confirm ORCID login / password yourself (agent stops at auth)",
                "",
            ]
        ),
        encoding="utf-8",
    )

    # Mirror to Library (ASCII submission-pack dir; Persian alias if permitted)
    LIB.mkdir(parents=True, exist_ok=True)

    def _mirror_dir(src: Path, dst: Path):
        dst.mkdir(parents=True, exist_ok=True)
        for item in src.iterdir():
            target = dst / item.name
            if item.is_dir():
                if target.exists():
                    shutil.rmtree(target)
                shutil.copytree(item, target)
            else:
                shutil.copy2(item, target)

    dst_pack = LIB / "submission-pack"
    if dst_pack.exists():
        shutil.rmtree(dst_pack)
    _mirror_dir(PACK, dst_pack)
    # Best-effort Persian folder name used elsewhere in the Library
    try:
        fa = LIB / "برای-ثبت"
        if fa.exists():
            shutil.rmtree(fa)
        _mirror_dir(PACK, fa)
    except OSError as e:
        print("Note: could not create Persian folder name in Library:", e)
        (LIB / "README-PACK-PATH.txt").write_text(
            "Submission files are in submission-pack/ (برای-ثبت alias unavailable on this mount).\n",
            encoding="utf-8",
        )
    shutil.copy2(ROOT / "manuscript.md", LIB / "manuscript.md")
    shutil.copy2(ROOT / "JOURNAL.md", LIB / "JOURNAL.md")
    fig_dst = LIB / "figures"
    if fig_dst.exists():
        shutil.rmtree(fig_dst)
    shutil.copytree(ROOT / "figures", fig_dst)
    (LIB / "results.json").write_text(
        (REPO / "product" / "results" / "results.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    print("Pack written to", PACK)
    print("Library mirror", LIB)
    for p in sorted(PACK.iterdir()):
        print(" ", p.name, p.stat().st_size)


if __name__ == "__main__":
    main()
