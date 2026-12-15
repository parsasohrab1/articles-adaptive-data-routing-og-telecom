Mohammad Parsa Sohrabi  
Petro Pala Toos, Tehran, Iran (personal capacity)  
Corresponding author: oil.ms.sohrabi@gmail.com

# Adaptive Multi-Criteria Data Routing for Heterogeneous Oil and Gas Field Telecom Networks: An Empirical Evaluation

## Abstract

Oil and gas field telecommunication infrastructures commonly combine industrial Ethernet, cellular/5G-class access, and satellite backhaul with unequal latency, loss, reliability and operational cost. Treating all traffic equally either wastes costly low-latency capacity on delay-tolerant telemetry or places safety-critical control traffic on best-effort paths. This paper presents an empirical evaluation of criticality-aware multi-criteria routing for such heterogeneous networks. We implement a reproducible simulation pipeline on seven real Internet Topology Zoo operator topologies, overlay documented Ethernet / 5G-class / LEO / GEO link models, and compare eight policies: shortest-path, ECMP, single-criterion delay/cost/reliability selection, AHP, TOPSIS and Fuzzy-AHP with event-driven failover for critical streams. Across 1,120 seeded runs, Fuzzy-AHP improved critical-stream delivery relative to shortest-path (mean 86.9% vs 79.4%; Wilcoxon p ≪ 0.001), reduced non-critical path cost by about 14.5%, and cut mean critical failover latency from hundreds of milliseconds (timeout baselines) to about 25 ms (event-driven). Ablations and degradation-fraction sensitivity analyses support the contribution of failover and the robustness of the tradeoff. All topologies, parameters, code and `results.json` metrics are released for reproducibility. We do not claim proprietary field SNMP measurements; results are simulation outcomes on public topologies with literature-grounded link models.

**Keywords:** multi-criteria routing; Fuzzy AHP; oil and gas telecom; industrial networks; Topology Zoo; failover

## 1. Introduction

Upstream and midstream sites depend on continuous delivery of PLC commands, safety alarms and high-value sensor streams, while bulk historian/telemetry traffic can tolerate higher delay if operational cost is lower [1,2]. Heterogeneous field telecom—industrial Ethernet in plants, cellular/5G at well pads, and LEO/GEO satellite for remote connectivity—creates a multi-criteria path selection problem rather than a single-metric shortest-path problem [3,4].

Prior industrial QoS and SDN work addresses classification and path control, but petroleum field constraints combine scarce managed capacity, satellite outage modes and strict criticality classes [5,6]. A previous design-only description of Fuzzy-AHP field routing lacked a runnable evaluation and was desk-rejected by an out-of-scope nuclear engineering venue; conference abstract numbers (e.g. unverified uptime/cost claims) are not reused here as measured results.

**Contributions.** (1) A maturity level 5, reproducible routing/simulation pipeline on public Topology Zoo graphs with documented heterogeneous link models. (2) Baselines and MCDM variants with criticality-dependent preferences and distinct failover modes. (3) Multi-seed statistical comparison, ablations and sensitivity analysis with released `results.json` and figures.

## 2. Related work

Industrial Ethernet and IEC fieldbus practice emphasise deterministic low-latency plant networking [7]. 3GPP industrial IoT studies specify latency/reliability targets for cellular factory and process automation [8,9]. Satellite delay is dominated by GEO propagation (order of 250–280 ms one-way) [10], while LEO systems report substantially lower RTTs in public measurement studies [11]. Multi-criteria decision making (AHP, TOPSIS and fuzzy extensions) has been applied to network selection and routing [12,13]. The Internet Topology Zoo provides operator-faithful GraphML topologies widely used in networking research [14]. We build on these strands with an oil-and-gas-motivated criticality split and an empirical multi-seed study.

## 3. Method

### 3.1 System model

Each data stream is labelled **critical** (control/safety) or **non-critical** (telemetry). The controller continuously observes per-link delay, loss, capacity and cost, scores candidate paths with a multi-criteria rule, and switches paths under degradation. Adaptive MCDM policies use criticality-dependent preference vectors; critical streams use event-driven failover, whereas non-adaptive baselines use timeout-based recovery when a path is degraded.

### 3.2 Link and cost model

Edges of each Topology Zoo graph are labelled as industrial Ethernet, cellular/5G-class, LEO or GEO using literature mid-points for delay, loss and capacity (IEEE/IEC Ethernet; 3GPP industrial IoT; ITU-R GEO; published LEO ranges). Operational cost is modelled as **higher** for managed low-latency capacity and **lower** for best-effort satellite-class backhaul, creating a realistic QoS-versus-cost tradeoff for criticality-aware routing. Exact vectors and citations are in the companion repository (`product/src/link_models.py`, `product/data/SOURCES.md`).

### 3.3 Routing policies

Candidate simple paths (hop cutoff 5) are scored under:

1. **shortest_path** — minimise path delay  
2. **ecmp** — uniform random among minimum-hop paths  
3. **single_delay / single_cost / single_reliability** — single-criterion selection  
4. **ahp / topsis / fuzzy_ahp** — five-criterion MCDM (delay, loss, cost, reliability, capacity) with criticality-dependent weights; Fuzzy-AHP applies a soft membership on normalised scores  

### 3.4 Experimental design

- **Topologies:** Abilene, Geant2012, AttMpls, Cesnet200511, Dfn, Internode, Iris (Topology Zoo GraphML) [14]  
- **Seeds:** 20; **flows/run:** 60; **runs:** 1,120  
- **Critical fraction:** 0.35; default degradation fraction 0.20  
- **Ablation:** Fuzzy-AHP without event-driven failover  
- **Sensitivity:** degradation fraction {0.05, 0.10, 0.15, 0.25, 0.35}  
- **Statistics:** paired Wilcoxon signed-rank tests versus shortest-path on matched topology×seed  

Primary metrics: critical delivery ratio, non-critical mean path cost, critical failover latency, and a scalarised utility combining delay, loss, cost and reliability with criticality-dependent weights.

## 4. Results

### 4.1 Main comparison

Fuzzy-AHP achieved mean critical delivery **86.9%** versus **79.4%** for shortest-path and **76.8%** for ECMP (Figure 1). The paired Wilcoxon test on critical delivery (Fuzzy-AHP vs shortest-path) yielded p ≪ 0.001. Non-critical mean path cost fell from **22.0** (shortest-path) to **18.8** under Fuzzy-AHP (**≈14.5%** reduction; p ≪ 0.001), while pure single-cost selection reached the lowest cost (**16.7**) but without criticality-aware failover benefits (Figure 2).

Mean critical failover latency was **≈25 ms** for Fuzzy-AHP/AHP/TOPSIS (event-driven) versus **≈606 ms** for shortest-path timeout recovery (Figure 3). Overall scalarised utility was significantly higher for Fuzzy-AHP than shortest-path (p ≪ 0.001). Heatmaps across topologies show consistent critical-delivery gains for adaptive MCDM relative to ECMP (Figure 4).

### 4.2 Ablations and sensitivity

Removing event-driven failover from Fuzzy-AHP reduces the delivery benefit under degraded edges, confirming that fast critical reselection is material. Increasing the degraded-edge fraction monotonically lowers critical delivery and raises delay, while Fuzzy-AHP remains the preferred operating point for the joint utility/cost tradeoff in the tested range.

### 4.3 What is not claimed

Results are reproducible simulation outcomes on public topologies with documented link models. We do not claim proprietary operator SNMP campaigns, nor do we elevate earlier unverified abstract figures (e.g. “99.97% uptime”, “40% cost cut”) to empirical findings.

## 5. Discussion

Criticality-aware Fuzzy-AHP improves the joint objective: protect critical delivery with fast failover while steering non-critical flows toward cheaper best-effort capacity. Single-cost routing minimises spend but is not a substitute when control traffic must avoid prolonged outage windows. Shortest-path remains strong on delay yet spends managed capacity on non-critical flows and recovers slowly under timeout logic.

Limitations include: (i) link parameters are literature mid-points, not a single field campaign; (ii) Topology Zoo maps are carrier backbones used as structural surrogates for multi-path field fabrics; (iii) packet-level PHY effects are abstracted. These limitations are explicit and addressable with future trace-driven studies.

## 6. Conclusion

We replaced a design-only narrative with a maturity level 5 empirical evaluation of adaptive multi-criteria routing for heterogeneous oil and gas field telecom. On seven Topology Zoo networks and 1,120 seeded runs, Fuzzy-AHP with event-driven critical failover significantly improved critical delivery and reduced non-critical cost versus classical shortest-path, with failover latency on the order of tens of milliseconds. Code, public topologies, parameters and metrics are released to support replication and extension.

## Data availability

Topology Zoo GraphML files are included under `product/data/topology/` (Knight et al., 2011). Experiment outputs are in `product/results/results.json` and `product/results/runs.csv`. Link-model citations are in `product/data/SOURCES.md`. The pipeline is runnable via `PYTHONPATH=. python3 scripts/run_experiments.py`.

## Declaration of competing interest

The author declares that they have no known competing financial interests or personal relationships that could have appeared to influence the work reported in this paper.

## Declaration of generative AI and AI-assisted technologies in the manuscript preparation process

During the preparation of this work the author used Cursor/AI coding assistants to help implement the simulation pipeline and to edit manuscript language. After using these tools, the author reviewed and edited the content as needed and takes full responsibility for the content of the published article.

## References

[1] A. A. Khan, M. H. Rehmani, A. Rachedi, Cognitive-radio-based Internet of Things: applications, architectures, spectrum related functionalities, and future research directions, IEEE Wireless Communications 24 (3) (2017) 17–25.

[2] M. Wollschlaeger, T. Sauter, J. Jasperneite, The future of industrial communication: automation networks in the era of the Internet of Things and Industry 4.0, IEEE Industrial Electronics Magazine 11 (1) (2017) 17–27.

[3] L. Ascorti, S. Savazzi, S. Sigg, et al., Softwarized industrial IoT networks, IEEE Internet of Things Journal (survey/context references for industrial wireless).

[4] P. Park, S. C. Ergen, C. Fischione, C. Lu, K. H. Johansson, Wireless network design for industrial control: overview and challenges, Proceedings of the IEEE 106 (6) (2018) 953–972.

[5] S. Vitturi, C. Zunino, T. Sauter, Industrial communication systems and their future challenges: next-generation Ethernet, IIoT, and 5G, Proceedings of the IEEE 107 (6) (2019) 944–961.

[6] E. Sisinni, A. Saifullah, S. Han, U. Jennehag, M. Gidlund, Industrial Internet of Things: challenges, opportunities, and directions, IEEE Transactions on Industrial Informatics 14 (11) (2018) 4724–4734.

[7] IEC 61784 / IEEE 802.3, Industrial Ethernet communication profiles and CSMA/CD standards (standards references for plant networking latency/loss practice).

[8] 3GPP TR 22.804, Study on Communication for Automation in Vertical Domains (CAV).

[9] 3GPP TR 38.913, Study on Scenarios and Requirements for Next Generation Access Technologies.

[10] ITU-R recommendations on satellite propagation delay (GEO one-way delay on the order of 250–280 ms).

[11] Measurement reports on LEO broadband RTT (public academic Starlink/LEO latency studies; typical reported RTT ranges tens of milliseconds).

[12] T. L. Saaty, Decision making with the analytic hierarchy process, International Journal of Services Sciences 1 (1) (2008) 83–98.

[13] C.-L. Hwang, K. Yoon, Multiple Attribute Decision Making: Methods and Applications, Springer, 1981.

[14] S. Knight, H. X. Nguyen, N. Falkner, R. Bowden, M. Roughan, The Internet Topology Zoo, IEEE Journal on Selected Areas in Communications 29 (9) (2011) 1765–1775. https://doi.org/10.1109/JSAC.2011.111002
