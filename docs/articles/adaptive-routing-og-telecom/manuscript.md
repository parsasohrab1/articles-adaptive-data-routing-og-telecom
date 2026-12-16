Mohammad Parsa Sohrabi
Petro Pala Toos, Tehran, Iran (personal capacity)
Corresponding author: oil.ms.sohrabi@gmail.com
ORCID: 0009-0007-8557-3201

# Managing critical flows under shared technology risk on dual-homed field networks

## Abstract

Pads in a field network are often dual-homed: several cellular links share one radio group, and one satellite link is the diverse exit. Multi-attribute methods such as the analytic hierarchy process (AHP), TOPSIS and a fuzzy AHP score still return a single working path. A link-disjoint backup of that path can remain inside the same radio group and fail with the primary. This paper evaluates SR-CAP, a management rule that places critical working paths first, reserves a backup that minimises shared-risk overlap, and may use one dedicated protection slot on the satellite homing. Best-effort flows then take the minimum-cost residual path. Every policy that recovers is charged the same 20 ms detection time. On seven Internet Topology Zoo graphs and 20 seeds (140 paired instances, 12 policies), mean critical-flow survival was 69.3% for SR-CAP, 68.8% for reserved link-disjoint fuzzy AHP, and 67.8% for fuzzy AHP with restoration only. Of 2,119 critical flows whose primary met the failed group, SR-CAP saved 547 (25.8%), link-disjoint protection saved 491 (23.2%), and fuzzy AHP saved 413 (19.5%). Critical admission stayed at 85.7%. Best-effort admission fell from 46.3% to 38.3%. Dropping either the reservation or the shared-risk term removed the gain over fuzzy AHP. The study uses public topologies and literature link models.

**Keywords:** network management; shared risk; critical traffic; class admission; Topology Zoo

## 1. Introduction

Field telecommunication has to carry two kinds of traffic on the same pipes. Control and safety flows need a path that survives a radio or satellite failure. Historian and telemetry flows can wait, and they should not occupy the protection circuit. The usual multi-attribute selector does the first half of a different job: it ranks paths by delay, loss, cost, reliability and capacity, and it installs the winner [1-4]. It does not name the shared risk, and it does not keep a slot for a backup.

That gap is a management gap, not only a routing gap. Fault management needs a protection path that is still up when the working path's radio group or satellite beam fails. Configuration management needs an admission order so best-effort traffic cannot fill the protection circuit before the failure. Performance management needs the cost of that choice stated in lost best-effort admissions, not only in a p-value [5].

Computer Communications desk-rejected an earlier empirical comparison of AHP, TOPSIS and fuzzy AHP on Topology Zoo graphs (COMCOM-D-26-05668) because, in light of prior work, the novel contribution appeared limited. That journal will not consider a resubmission. This paper does not resubmit that comparison. The proposed object is SR-CAP (shared-risk class admission and protection). AHP, TOPSIS and fuzzy AHP are baselines. A reserved link-disjoint backup that ignores shared risk is the strong baseline.

The contributions are:

1. A field overlay on public Topology Zoo graphs in which pad access is dual-homed, cellular edges of one pad share a radio group, LEO edges share one shell, and GEO edges share one beam.
2. SR-CAP: critical working paths first, then a backup of minimum shared-risk overlap, with one dedicated protection slot on the satellite homing that working admission cannot use, then minimum-cost best-effort admission on the residual working slots.
3. A maturity level 5 comparison against shortest-path, ECMP, single-criterion rules, AHP, TOPSIS, fuzzy AHP, link-disjoint reserved protection, and two ablations, with paired Wilcoxon tests and a load sweep. Detection time is equalized.

## 2. Related work

Network selection with multiple attributes is a mature line. Stevens-Navarro and Wong compared SAW, MEW, TOPSIS and grey relational analysis for vertical handoff and found that the additive and TOPSIS rules behave similarly across traffic classes [1]. Wang and Kuo survey utility, multi-attribute decision making, fuzzy logic and related theories for choosing one network in a heterogeneous wireless setting [2]. Saaty's AHP and the TOPSIS construction of Hwang and Yoon are the weight and ideal-point methods used as baselines here [3, 4]. Those papers select one option. They do not reserve a second path, and they do not model a radio group that kills every cellular edge of a pad at once.

Diverse routing under shared risk link groups is also mature. Hu showed that finding a pair of paths that survive any one shared-risk group is NP-complete and gave an integer program for optical meshes [6]. That line asks for two diverse routes for a demand. It does not decide which flows are critical, it does not price a satellite homing against plant Ethernet, and it does not admit best-effort traffic onto the residual working pool. SR-CAP is smaller than that integer program: on the enumerated simple paths of a Topology Zoo graph it prefers the feasible backup with the smallest shared-risk overlap, and it will not spend a working slot on protection when a dedicated protection slot is free.

The Internet Topology Zoo supplies the graphs [7]. Industrial Ethernet practice, 3GPP industrial latency targets, and the classical GEO propagation delay supply the link classes [8, 9]. The management reading follows the network and service management taxonomy: this paper is about fault protection, admission configuration, and the performance consequence of holding protection capacity [5].

## 3. Method

### 3.1 Field overlay

Each Zoo graph is copied and labelled. A fraction 0.45 of nodes, drawn with probability proportional to the inverse of degree, are remote pads. Remaining nodes are plant nodes. A plant-plant edge is industrial Ethernet and is its own shared-risk group. For a pad, incident edges are ordered by endpoint name. If the pad has one edge, that edge is cellular and carries the pad's radio group. If the pad has more than one edge, every edge but the last is cellular in that same radio group, and the last edge is the satellite homing: LEO on one shared shell, or GEO on one shared beam, according to a stable hash of the pad. Radio groups are two (`ran-0`, `ran-1`). There is one `leo-shell` and one `geo-beam`.

Link parameters are literature mid-points with a small seeded perturbation of delay, loss and capacity in megabits per second. Operational cost is higher on Ethernet (12) and cellular (7) than on LEO (3.5) and GEO (1.5), so a cheap path is a slow path. Working slot capacities are 8 (Ethernet), 3 (cellular), 2 (LEO) and 2 (GEO). The satellite homing edge also has one protection slot. Working paths and best-effort flows cannot occupy a protection slot. A backup that is selected and reserved at admission time can. Exact vectors are in `product/src/link_models.py`.

### 3.2 SR-CAP

Candidate paths are the simple paths with at most five hops. SR-CAP admits in three passes.

Pass 1. Every critical flow takes a working path under the fuzzy AHP score with the critical weight vector (reliability 0.39, delay 0.28, loss 0.18, capacity 0.10, cost 0.05), using only working slots. A critical flow that finds no residual working path is not admitted.

Pass 2. For each admitted critical flow, SR-CAP searches edge-disjoint paths that fit in residual working slots or in a free protection slot. It minimises the number of shared-risk groups in common with the working path, and it breaks ties by the critical fuzzy AHP score. The chosen backup is reserved. If none fits, the flow stays unprotected.

Pass 3. Non-critical flows, in draw order, take the minimum-cost path on residual working slots. They cannot use protection slots, and they cannot displace a reserved backup.

On a failure, a critical flow whose working path avoids the failed group stays up. If the working path meets the failed group and the reserved backup does not, the flow switches. The detection time is 20 ms. A policy with no surviving reserved backup may restore on residual working capacity, also at 20 ms. Restoration cannot seize a protection slot that the policy did not reserve. Best-effort flows have no backup; if their path meets the failed group they are down.

### 3.3 Baselines and ablations

All policies use the same three-pass skeleton so that admission order is not the hidden variable. They differ in the critical working rule and in the backup rule.

- shortest_path and single_delay minimise delay. ECMP draws uniformly among minimum-hop working paths. single_cost minimises cost. single_reliability maximises reliability. None of these reserves a backup.
- ahp, topsis and fuzzy_ahp score the critical working path with that method and the critical weights. They do not reserve a backup. After a hit they may restore.
- link_disjoint uses the fuzzy AHP critical score for the working path, then reserves the edge-disjoint feasible backup with the best critical score, ignoring shared-risk overlap. It may use a protection slot if that high-scoring path happens to use one.
- srcap_no_backup is fuzzy AHP with no backup. It is a sanity check that the harness matches fuzzy_ahp.
- srcap_no_reserve selects the SR-CAP backup but does not occupy its slots. Best-effort traffic may take them. At failure the backup is usable only if working capacity remains.

Non-critical admission is minimum-cost for every policy.

### 3.4 Experiment

Topologies are Abilene, Geant2012, AttMpls, Cesnet200511, Dfn, Internode and Iris [7]. Seeds are 0 through 19. The flow count on a graph with S working slots is the integer closest to 0.70 S / 3, clipped to the range 24-80. The critical fraction is 0.40. About 70% of flows have a pad endpoint. Each instance draws up to three failures, one for each technology that the overlay actually used: the GEO beam, the LEO shell, and one of the two radio groups. The same flows and the same failures are given to every policy.

Primary outcomes are critical survival (delivered critical flows over all critical flows, averaged across the failure cases) and hit survival (saved critical flows over critical flows whose working path met the failed group). Pooled hit survival uses the sums across instances. Best-effort admission and the mean cost of admitted best-effort paths are the price of holding protection. Paired Wilcoxon signed-rank tests use the one-sided alternative that SR-CAP exceeds the comparator on the 140 topology-seed pairs. Holm adjustment is applied across the eleven comparators. A load sweep at offered-load targets 0.50, 0.70 and 0.90 repeats the three rules fuzzy AHP, link-disjoint and SR-CAP on Abilene, Geant2012 and AttMpls for seeds 0-7.

A four-node mechanism graph, not a Zoo result, checks the rule. Two cellular hops share `ran-0` and one LEO edge has a single working slot. Fuzzy AHP and link-disjoint protection both keep the critical flow inside `ran-0`. SR-CAP reserves the LEO edge. Under a `ran-0` failure only SR-CAP still delivers the critical flow, because best-effort has taken the LEO slot whenever it was not reserved. The check is `product/tests/test_srcap.py`.

### 3.5 Coding assistance

Cursor and other coding assistants helped implement the simulator and edit language. The author reviewed the code, the results files and the text, and is responsible for the content.

## 4. Results

### 4.1 Main comparison

The 140 instances are summarised as follows. Critical admission under fuzzy AHP, link-disjoint protection and SR-CAP is the same, 85.7%, because working paths are placed before backups. Mean critical survival is 69.3% (SR-CAP), 68.8% (link-disjoint) and 67.8% (fuzzy AHP). The paired differences are +1.5 percentage points versus fuzzy AHP and +0.5 points versus link-disjoint (both Holm-adjusted p < 0.001). Figure 1 shows the means and standard deviations. The standard deviation across instances is about 0.17, so the gain is small relative to the spread across graphs and seeds. It is consistent in sign.

The hit-conditional numbers carry the mechanism. Across policies that share the fuzzy AHP working rule, each faces the same 2,119 critical hits. SR-CAP saves 547 (25.8%), link-disjoint protection saves 491 (23.2%), and fuzzy AHP saves 413 (19.5%). The paired mean difference in the per-instance hit ratio is +7.0 points versus fuzzy AHP and +2.4 points versus link-disjoint (Holm-adjusted p < 0.001). Figure 2 shows that ratio. Mean shared-risk overlap of the reserved backups is 0.42 for SR-CAP and 0.55 for link-disjoint protection: the score-best disjoint path more often stays inside the working path's risk groups.

On radio-group failures alone, mean critical survival is 54.1% (SR-CAP), 52.6% (link-disjoint) and 50.2% (fuzzy AHP). Mean hit survival on those failures is 30.9%, 28.1% and 22.6%. GEO-beam and LEO-shell failures do not open a comparable gap, which is expected when the diverse homing is itself the failed group.

Best-effort admission is 38.3% under SR-CAP and 38.3% under link-disjoint protection, against 46.3% under fuzzy AHP. The mean cost of an admitted best-effort path is 27.04, 27.07 and 27.00 on the same cost scale. The price of a reserved backup is lost admissions, not a higher price on the flows that still get in (Figure 3). Figure 4 shows that the survival ordering is not uniform: small graphs with few Ethernet edges leave little room for a diverse backup, and the two protection rules meet.

Minimum-cost critical routing has a lower mean critical survival (65.0%) and a higher pooled hit survival (40.2% of 2,892 hits). It is hit more often, because cheap satellite paths sit inside the beam and the shell, and the one-sided test does not say that SR-CAP exceeds it on hit survival. ECMP similarly saves 27.6% of its hits and still finishes at 66.6% critical survival, below SR-CAP.

### 4.2 Ablations

srcap_no_backup reproduces fuzzy AHP (critical survival 67.8%, 413 of 2,119 hits saved). srcap_no_reserve selects the same diverse backup and does not hold the slots; it saves 412 of 2,119 hits. The diverse choice without a reservation does not beat restoration. Both the reservation and the shared-risk term are required for the full step from 413 to 547 saved hits. Of that step, link-disjoint reservation accounts for 78 additional saved hits (413 to 491) and the shared-risk term accounts for 56 more (491 to 547).

### 4.3 Load sensitivity

On Abilene, Geant2012 and AttMpls, seeds 0-7, the hit-survival ordering SR-CAP, then link-disjoint, then fuzzy AHP holds at offered-load targets 0.50, 0.70 and 0.90. Mean hit survival for those three rules is 46.8%, 41.0% and 35.3% at load 0.50; 42.0%, 36.6% and 28.5% at load 0.70; and 38.7%, 35.4% and 23.1% at load 0.90. The shared-risk increment over link-disjoint protection is larger when spare capacity remains and smaller when the network is full. This sweep is not the 140-instance sample; it is a stability check.

### 4.4 What is not claimed

These are simulation outcomes on public topologies with a documented overlay. They are not an operator trace, and they are not a packet-level radio model. The paper does not claim that SR-CAP dominates minimum-cost routing on every metric, and it does not claim a large unconditional gain over classical link-disjoint protection. The unconditional critical-survival gain over that baseline is about half a percentage point. Earlier unpublished figures for uptime or cost are not reused.

## 5. Discussion

The management reading of the table is narrow and, for that reason, usable. Holding any reserved disjoint backup is the larger change relative to a multi-attribute selector that only restores after the failure. Choosing the backup by shared-risk overlap, and giving the satellite homing a protection slot that best-effort traffic cannot take, saves a further 56 of 2,119 hits that the score-best disjoint backup misses. The invoice is about eight percentage points of best-effort admission. Critical admission does not move, because protection is configured after working critical paths.

Two comparisons keep the claim from running ahead of the data. First, the half-point unconditional gain over link-disjoint protection is statistically detectable in 140 paired instances and small next to the 0.17 standard deviation. A radio failure is where the rule is aimed, and even there the critical-survival gap versus link-disjoint protection is about 1.5 points (54.1% versus 52.6%). Second, minimum-cost routing survives a larger share of the hits it suffers, and it suffers more of them, so its unconditional critical survival is worse. A pad policy that only minimises cost will sit on the beam until the beam fails.

The overlay is a model. Real pads are not a 0.45 fraction of a research-backbone node set, and a single protection slot per satellite homing is a provisioning choice, not a measurement. Zoo graphs are structural surrogates. Where the graph has almost no diverse exit, SR-CAP and link-disjoint protection install the same kind of backup and the hit outcomes match. That is a capacity fact, not a tie that the test failed to break.

## 6. Conclusion

SR-CAP is a fault-and-admission rule for dual-homed field networks: critical working paths first, a reserved backup of minimum shared-risk overlap, a dedicated protection slot on the satellite homing, and minimum-cost best-effort traffic on what remains. On seven Topology Zoo graphs, 20 seeds and shared radio, LEO and GEO failures, it saved 547 of 2,119 critical hits, compared with 491 for reserved link-disjoint fuzzy AHP and 413 for fuzzy AHP restoration, with critical admission unchanged at 85.7% and best-effort admission lower by about eight points. The reservation does more of that work than the shared-risk term. Both terms are visible in the ablations, and neither term is a shorter detection timer. Code, graphs, parameters and `results.json` are released.

## Statements and Declarations

Competing interests. The author has no competing interests to declare that are relevant to the content of this article.

Funding. The author did not receive support from any organization for the submitted work.

## Data availability

Topology Zoo GraphML files used here are in `product/data/topology/` (Knight et al., 2011; https://doi.org/10.1109/JSAC.2011.111002). Outputs are `product/results/results.json` and `product/results/runs.csv`. Link classes, the field overlay and the protection-slot rule are in `product/data/SOURCES.md`, `product/src/link_models.py`, `product/src/topology.py` and `product/src/protect.py`. Run `PYTHONPATH=. python3 scripts/run_experiments.py` from `product/`. The repository is parsasohrab1/articles-adaptive-data-routing-og-telecom.

## References

[1] Stevens-Navarro E, Wong VWS (2006) Comparison between vertical handoff decision algorithms for heterogeneous wireless networks. In: IEEE Vehicular Technology Conference, vol 2, pp 947-951. https://doi.org/10.1109/VETECS.2006.1682964

[2] Wang L, Kuo GS (2013) Mathematical modeling for network selection in heterogeneous wireless networks - a tutorial. IEEE Commun Surv Tutor 15(1):271-292. https://doi.org/10.1109/SURV.2012.010912.00044

[3] Saaty TL (2008) Decision making with the analytic hierarchy process. Int J Services Sciences 1(1):83-98

[4] Hwang CL, Yoon K (1981) Multiple attribute decision making: methods and applications. Springer, Berlin

[5] van der Hooft J, Claeys M, Bouten N et al (2018) Updated taxonomy for the network and service management research field. J Netw Syst Manage 26:790-808. https://doi.org/10.1007/s10922-017-9443-y

[6] Hu JQ (2003) Diverse routing in optical mesh networks. IEEE Trans Commun 51(3):489-494. https://doi.org/10.1109/TCOMM.2003.809779

[7] Knight S, Nguyen HX, Falkner N, Bowden R, Roughan M (2011) The Internet Topology Zoo. IEEE J Sel Areas Commun 29(9):1765-1775. https://doi.org/10.1109/JSAC.2011.111002

[8] 3GPP TR 22.804. Study on communication for automation in vertical domains.

[9] IEEE 802.3 and IEC 61784. Industrial Ethernet practice for plant networks. GEO one-way delay is the classical geometric range near 270 ms. LEO delay follows published measurement ranges of tens of milliseconds.

I duplicated Knight. I need to fix references so [8] isn't duplicated and the in-text citations match.

Looking at my citations:
[1] Stevens-Navarro - used
[2] Wang Kuo - used
[3] Hwang Yoon - used in section 2 as [5, 6] WAIT I said [5, 6] for Saaty and Hwang but Hwang is [3] in the list. I messed up the numbering.

Let me fix the reference list and in-text numbers carefully.

In text:
Section 1: [1-3] for AHP TOPSIS fuzzy - I said [1-3] pointing at Stevens, Wang, and I wanted Saaty/Hwang. Let me reassign:

[1] Stevens-Navarro & Wong 2006
[2] Wang & Kuo 2013
[3] Saaty 2008 AHP
[4] Hwang & Yoon 1981 TOPSIS
[5] van der Hooft taxonomy 2018
[6] Hu 2003
[7] Knight 2011
[8] 3GPP TR 22.804
[9] IEEE 802.3 / IEC 61784 and GEO/LEO delay note

In-text:
Intro first paragraph: score by attributes [1-4] or [1, 2, 3, 4]
"performance consequence [5]"
section 2: [1], [2], [3, 4], [6], [7], [8, 9], [5]
section 3.4 topologies [7]

I wrote [4] for taxonomy in intro and [5,6] for Saaty and Hwang and [7] Hu and [8] Knight and [9,10] standards. Then the reference list doesn't match because I numbered Hwang as [3] and also duplicated Knight as [6] and [8].

I'll fix the manuscript references section and the in-text cites with a search replace.

Current in-text:
- [1-3] intro
- [4] intro taxonomy
- [1] Stevens section 2
- [2] Wang section 2
- [5, 6] Saaty and Hwang section 2  -- WRONG relative to list
- [7] Hu
- [8] Zoo section 2 and 3.4
- [9, 10] standards
- [4] taxonomy again

I'll set the list to match what a clean numbering should be and then fix in-text to that numbering in one replace of the references and a few citation fixes.

Desired:
[1] Stevens-Navarro
[2] Wang Kuo
[3] Saaty
[4] Hwang Yoon
[5] van der Hooft
[6] Hu
[7] Knight
[8] 3GPP
[9] IEEE/IEC + GEO/LEO

Then in-text:
Intro: [1-4] for the MADM line - OK if [1-4] is Stevens, Wang, Saaty, Hwang. Change [1-3] to [1-4].
Intro taxonomy [4] must become [5].
Section 2 [5, 6] for Saaty and Hwang must become [3, 4].
Section 2 [7] Hu stays [6].
Section 2 [8] Knight becomes [7].
Section 2 [9, 10] becomes [8, 9].
Section 2 [4] taxonomy becomes [5].
Section 3.4 [8] becomes [7].

Let me do this with search_replace carefully by reading the citation sentences again from the file I wrote.

I'll replace the references block and the specific sentences.