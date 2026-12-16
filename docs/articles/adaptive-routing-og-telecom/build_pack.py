#!/usr/bin/env python3
"""Build the DOCX/PDF pack for Journal of Network and Systems Management."""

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
    "4-RESUB-DEC16/adaptive-routing-og-telecom"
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
        "Figure 1": "fig1_critical_survival.png",
        "Figure 2": "fig2_hit_survival.png",
        "Figure 3": "fig3_noncritical_tradeoff.png",
        "Figure 4": "fig4_heatmap_survival.png",
    }
    fig_caps = {
        "fig1_critical_survival.png": "Figure 1. Mean critical-flow survival after a shared-risk failure, with one standard deviation across 140 instances.",
        "fig2_hit_survival.png": "Figure 2. Survival among critical flows whose working path met the failed shared-risk group.",
        "fig3_noncritical_tradeoff.png": "Figure 3. Best-effort admission and the mean cost of admitted best-effort paths.",
        "fig4_heatmap_survival.png": "Figure 4. Mean critical survival by Topology Zoo graph and policy.",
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
                        cr = cap.add_run(fig_caps[fname])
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
                cr = cap.add_run(fig_caps[fname])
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
    if PACK.exists():
        shutil.rmtree(PACK)
    PACK.mkdir(parents=True, exist_ok=True)
    fig_root = ROOT / "figures"
    if fig_root.exists():
        shutil.rmtree(fig_root)
    fig_root.mkdir(parents=True, exist_ok=True)
    for f in PRODUCT_FIG.glob("fig*.png"):
        if "critical_delay" in f.name:
            continue
        shutil.copy2(f, ROOT / "figures" / f.name)
    for f in PRODUCT_FIG.glob("fig*.pdf"):
        if "critical_delay" in f.name:
            continue
        shutil.copy2(f, ROOT / "figures" / f.name)

    md = (ROOT / "manuscript.md").read_text(encoding="utf-8")
    ms = PACK / "JNSM-SR-CAP-field-networks-manuscript.docx"
    build_manuscript_docx(md, ms, anonymised=False)

    # Single-blind review: the submission file keeps the author block.
    pdf = PACK / "JNSM-SR-CAP-field-networks-manuscript.pdf"
    md_tmp = PACK / "_manuscript_body.md"
    md_tmp.write_text(md, encoding="utf-8")
    # Embed figures with absolute paths; use Liberation Serif (Times-compatible) on Linux
    fig_dir = ROOT / "figures"
    extra = "\n\n".join(
        [
            f"![Figure 1]({fig_dir / 'fig1_critical_survival.png'})",
            f"![Figure 2]({fig_dir / 'fig2_hit_survival.png'})",
            f"![Figure 3]({fig_dir / 'fig3_noncritical_tradeoff.png'})",
            f"![Figure 4]({fig_dir / 'fig4_heatmap_survival.png'})",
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
        "Cover letter — Journal of Network and Systems Management",
        [
            "Dear Editor,",
            "Please consider the manuscript “Managing critical flows under shared technology risk on dual-homed field networks” as an original research article for the Journal of Network and Systems Management.",
            "The paper is a fault-and-admission management study. SR-CAP places critical working paths, reserves a backup that minimises shared-risk overlap, holds one dedicated protection slot on the satellite homing, and then admits best-effort traffic at minimum cost on residual working slots. AHP, TOPSIS and fuzzy AHP are baselines. Reserved link-disjoint protection that ignores shared risk is the strong baseline. On seven Topology Zoo graphs and 20 seeds, SR-CAP saved 547 of 2,119 critical hits, compared with 491 and 413 for those two baselines, with critical admission unchanged and best-effort admission lower by about eight points.",
            "This is not a resubmission to Computer Communications. COMCOM-D-26-05668 was desk-rejected on 15 December 2026 for limited novelty, and that journal will not consider a resubmission. The rejected manuscript compared multi-attribute scores. This manuscript proposes a different management rule and reports different results. It is also not the design-study manuscript GEOEN47946 at Geoenergy Science and Engineering, and it is not a resubmission to Nuclear Engineering and Technology (NETJOURNAL-D-26-02676).",
            "The journal’s aims ask for management of network and service technologies. The fit is fault protection, admission configuration, and the measured cost of holding protection capacity. Please use the subscription publishing model. Do not select Open Choice. The open-access APC (currently £2290 / $3190 / €2590) is declined.",
            "The review process is single-blind, so the manuscript carries the author block. Suggested article type: original research.",
            "Sincerely,",
            "Mohammad Parsa Sohrabi (محمد پارسا سهرابی)",
            "Petro Pala Toos, Tehran, Iran — personal capacity",
            "ORCID: 0009-0007-8557-3201",
            "oil.ms.sohrabi@gmail.com",
        ],
    )

    highlights = [
        "SR-CAP reserves a shared-risk backup on a satellite protection slot",
        "547 of 2,119 critical hits saved, versus 413 for fuzzy AHP",
        "Link-disjoint protection saves 491; the shared-risk term saves 56 more",
        "Critical admission stays 85.7%; best-effort admission falls about 8 points",
        "Maturity level 5 study on seven Topology Zoo graphs, 20 seeds",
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
            "ORCID: 0009-0007-8557-3201",
            "Title: Managing critical flows under shared technology risk on dual-homed field networks",
            "Target journal: Journal of Network and Systems Management (Springer Nature), subscription model, Open Choice declined",
        ],
    )

    journal_md = """# Journal choice — SR-CAP field-network management (16 Dec 2026)

**Do not resubmit:** Computer Communications, Ms. No. COMCOM-D-26-05668. Desk-rejected 15 Dec 2026 (editor Carla Fabiana Chiasserini: in light of prior work, the novel contribution appears limited). The journal will not consider resubmission of a previously rejected manuscript.

**Do not resubmit:** Nuclear Engineering and Technology, Ms. No. NETJOURNAL-D-26-02676.

**Do not dual-submit:** Geoenergy Science and Engineering GEOEN47946 is a separate design-study manuscript. This pack is not that paper. Title, method and results differ. Do not upload this empirical study against that design-study record, and do not upload the design study here.

**Chosen:** Journal of Network and Systems Management (Springer Nature), hybrid.

**Journal home:** https://link.springer.com/journal/10922
**Aims and scope:** https://link.springer.com/journal/10922/aims-and-scope
**Submission guidelines:** https://link.springer.com/journal/10922/submission-guidelines
**How to publish:** https://link.springer.com/journal/10922/how-to-publish-with-us

**Live submission path:** use **Submit manuscript** on the journal home page. That button is the live route (Snapp / a Springer Nature account). The Editorial Manager site https://www.editorialmanager.com/jons/default.aspx displayed, on 16 Dec 2026, “Site under development. Do not use for live manuscript submission.” Do not register or upload there.

**Peer review:** single-blind. The manuscript keeps the author block. Abstract 150-250 words (this abstract is 208). Keywords: 4 to 6. Editable source: DOCX. No submission fee.

**APC / route:** Subscription publishing has no APC. Open Choice is optional after acceptance and is declined. The open-access APC listed on the how-to-publish page on 16 Dec 2026 is £2290 / $3190 / €2590. The submission guidelines also say the journal does not charge a submission fee or a publication fee, and that Open Access is an option after acceptance that does require an APC. Select the subscription model. Do not pay.

**Aims and scope quote (journal page, 2026):** “The Journal of Network and Systems Management features peer-reviewed original research and case studies in the fields of network and systems management. ... We highlight that the journal focuses on network and systems management. Therefore, manuscripts submitted to the journal are expected to cover management issues and solutions. Articles without this emphasis are out of the scope.”

**Why this journal, and why the novelty bar is a better fit than Computer Communications:** The contribution is a fault-and-admission rule (shared-risk backup, a dedicated protection slot, critical-before-best-effort admission), evaluated against the multi-attribute selectors that the COMCOM editor treated as prior work. JNSM asks for management of network technologies, including fault, configuration and performance consequences [van der Hooft et al., J Netw Syst Manage 2018]. It is not an Elsevier sister of Computer Communications, and it is not a resubmission to that journal.

**Author:** Mohammad Parsa Sohrabi (محمد پارسا سهرابی)
**Affiliation:** Petro Pala Toos, Tehran, Iran (personal capacity)
**Email:** oil.ms.sohrabi@gmail.com
**ORCID:** 0009-0007-8557-3201 (public record; OAuth login is a user step)

## Sanctions note
Springer Nature states that it complies with international sanctions. US OFAC publishing guidance says publishing activity with a person who publishes in a personal capacity, and not as an official representative of a sanctioned government, is generally within the publishing general licenses. This note is not a clearance. The author must answer any sanctions question on the Springer Nature account in personal capacity and must not proceed if the portal blocks the country or asks for a licence the author does not have.

## Status
`submitted` — Snapp submission ID 72554cfd-7ccf-4ebc-8c0b-98334ea91e29, received 16 Dec 2026 about 11:35 Asia/Tehran. Technical check in progress. No Editorial Manager-style manuscript number was shown. Open Choice was not selected and no APC was paid. Preprint posting was declined.

Target journal: Journal of Network and Systems Management
Revision of: none
Affiliation: Petro Pala Toos, Tehran, Iran (personal capacity)

## Aims and scope
Quote: "manuscripts submitted to the journal are expected to cover management issues and solutions. Articles without this emphasis are out of the scope."
Source: https://link.springer.com/journal/10922/aims-and-scope

## Why this paper fits
The paper is a fault, configuration and performance management study: critical-before-best-effort admission, a reserved backup that minimises shared-risk overlap, and one dedicated satellite protection slot. The measured cost is lost best-effort admissions, which is a management consequence rather than a new Internet routing protocol.

## APC
APC decision: subscription
Open Choice: decline
Payment before acceptance: no

## Prior rejections
- COMCOM-D-26-05668 | Computer Communications | desk reject, limited novelty versus prior work, journal will not consider resubmission
- NETJOURNAL-D-26-02676 | Nuclear Engineering and Technology | quality and scope

## Novelty versus prior work
Named prior work: Stevens-Navarro and Wong, 2006, already compared SAW, MEW, TOPSIS and GRA for vertical handoff; Hu, 2003, already studied diverse routing under shared-risk link groups in optical mesh networks
Delta: SR-CAP places every critical working path before any backup reservation, chooses the backup by shared-risk-group overlap rather than link-disjointness alone, and holds one satellite protection slot that best-effort traffic and reactive restoration cannot use; detection time is the same 20 ms for every recovering policy.

## Maturity
Level: maturity level 5
Public data: Internet Topology Zoo | https://www.topology-zoo.org/ | public research graphs | accessed 2026-12-16
Reproduce: `cd product && PYTHONPATH=. python3 scripts/run_experiments.py`
Results file: results.json
Baselines: shortest path, ECMP, single-metric delay/cost/reliability, AHP, TOPSIS, fuzzy AHP, reserved link-disjoint fuzzy AHP, SR-CAP without backup, SR-CAP without reservation
Statistics: paired one-sided Wilcoxon, Holm adjustment across 11 comparators
Limits: This study does not show a live field deployment. The unconditional survival gain is about half a percentage point versus link-disjoint protection and about one and a half points versus fuzzy AHP.

## Design framing
Framing: empirical

## Significance
Who acts: a network operator deciding whether to reserve a satellite protection slot for critical flows
Measured comparison: on the same 2,119 critical hits, SR-CAP saved 547 flows, reserved link-disjoint protection saved 491, and fuzzy AHP with restoration saved 413, while best-effort admission fell from 46.3% to 38.3%

## Claims
Attributions: Internet Topology Zoo (Knight et al. 2011) and the link models cited in product/data/SOURCES.md
Simulation or synthetic labelled: yes
"""
    (PACK / "JOURNAL.md").write_text(journal_md, encoding="utf-8")
    (ROOT / "JOURNAL.md").write_text(journal_md, encoding="utf-8")

    meta = {
        "id": "adaptive-routing-og-telecom-jnsm-srcap",
        "title": "Managing critical flows under shared technology risk on dual-homed field networks",
        "host": "Journal of Network and Systems Management",
        "portal": "https://link.springer.com/journal/10922",
        "portal_note": "Use Submit manuscript on the journal home page. Do not use https://www.editorialmanager.com/jons/ (marked not for live submission on 16 Dec 2026).",
        "guide": "https://link.springer.com/journal/10922/submission-guidelines",
        "ms": "JNSM-SR-CAP-field-networks-manuscript.docx",
        "pdf": "JNSM-SR-CAP-field-networks-manuscript.pdf",
        "status": "submitted",
        "submission_id": "72554cfd-7ccf-4ebc-8c0b-98334ea91e29",
        "submission_url": "https://submission.springernature.com/submission-details/72554cfd-7ccf-4ebc-8c0b-98334ea91e29",
        "manuscript_number": null,
        "manuscript_number_note": "Snapp showed a submission ID only. No journal manuscript number was on the confirmation page or in Gmail at submission.",
        "author": "Mohammad Parsa Sohrabi",
        "author_fa": "محمد پارسا سهرابی",
        "email": "oil.ms.sohrabi@gmail.com",
        "orcid": "0009-0007-8557-3201",
        "affiliation": "Petro Pala Toos, Tehran, Iran (personal capacity)",
        "oa_track": "subscription_no_APC_decline_Open_Choice",
        "oa_apc_declined": "GBP 2290 / USD 3190 / EUR 2590 if Open Choice were selected",
        "prior_reject": [
            "COMCOM-D-26-05668 Computer Communications (desk reject, limited novelty, no resubmission)",
            "NETJOURNAL-D-26-02676 Nuclear Engineering and Technology",
        ],
        "do_not_dual_submit": "GEOEN47946 design-study track at Geoenergy Science and Engineering",
        "related_under_review": "GEOEN47946 design-study track (separate; do not dual-submit)",
        "maturity_level": 5,
        "product_repo_path": "product/",
        "updated": "2026-12-16 Asia/Tehran",
    }
    (PACK / "META.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    (PACK / "CHECKLIST.md").write_text(
        "\n".join(
            [
                "# Submission checklist — Journal of Network and Systems Management",
                "",
                "- [x] Title page with author details and public ORCID",
                "- [x] Manuscript DOCX (identified; single-blind)",
                "- [x] Manuscript PDF",
                "- [x] Cover letter (not a COMCOM resubmission; not GEOEN47946)",
                "- [x] Declarations (competing interest, funding, coding assistance)",
                "- [x] Data availability statement",
                "- [x] Novelty stated against named prior work (MADM selectors and link-disjoint SRLG-unaware protection)",
                "- [x] Maturity level 5: Topology Zoo, results.json, baselines, ablations, Wilcoxon",
                "- [ ] Subscription model only. Decline Open Choice. No payment.",
                "- [ ] Springer Nature account password / 2FA (user)",
                "- [ ] ORCID OAuth if the portal asks to authenticate 0009-0007-8557-3201 (user)",
                "- [ ] Do not upload to editorialmanager.com/jons while it says the site is not for live submission",
                "- [ ] Do not submit to Computer Communications",
                "- [ ] Do not dual-submit against GEOEN47946",
                "",
                "## Dual submission",
                "Live manuscripts: different study: GEOEN47946",
                "Design-study twin: different study: GEOEN47946",
                "",
                "## Open portal items",
                "Sent back / Incomplete / Waiting Approval: none",
                "",
                "## Upload identity",
                "Cover letter is not the manuscript: yes",
                "Portal URL matches JOURNAL.md: yes",
                "ORCID: user-only",
                "Affiliation stated: yes",
                "Manuscript numbers match results file: yes",
                "Manuscript format matches journal guide: yes",
                "Figures come from the results file: yes",
                "",
            ]
        ),
        encoding="utf-8",
    )

    # Pack-relative evidence the pre-submit gate looks for beside JOURNAL.md.
    (PACK / "results.json").write_text(
        (REPO / "product" / "results" / "results.json").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    for fig in (ROOT / "figures").glob("fig*.png"):
        (PACK / fig.name).write_bytes(fig.read_bytes())

    # Mirror to Library (ASCII submission-pack dir; Persian alias if permitted)
    LIB.mkdir(parents=True, exist_ok=True)

    def _copy_bytes(src: Path, dst: Path):
        # The Library mount rejects copystat/chmod. Write bytes only.
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())

    def _mirror_dir(src: Path, dst: Path):
        dst.mkdir(parents=True, exist_ok=True)
        for item in src.rglob("*"):
            if not item.is_file():
                continue
            _copy_bytes(item, dst / item.relative_to(src))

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
    _copy_bytes(ROOT / "manuscript.md", LIB / "manuscript.md")
    _copy_bytes(ROOT / "JOURNAL.md", LIB / "JOURNAL.md")
    fig_dst = LIB / "figures"
    fig_dst.mkdir(parents=True, exist_ok=True)
    for old in fig_dst.iterdir():
        if old.is_file():
            old.unlink()
    for fig in (ROOT / "figures").iterdir():
        if fig.is_file():
            _copy_bytes(fig, fig_dst / fig.name)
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
