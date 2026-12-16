# Journal choice — SR-CAP field-network management (16 Dec 2026)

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
