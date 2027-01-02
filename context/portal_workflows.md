# NCVBDC Malaria Portal — Workflows & 10-Role ASR Hierarchy Guide

## Official 8-Level / 10-Role ASR Staff Hierarchy & Citizen Login
1. **Citizen — ABHA Malaria Health Card (Level 0, `citizen`)**: Residents/patients log in via mobile or 14-digit **ABHA ID** (`91-2814-6620-1104`) to view malaria test status (*Pf*/*Pv*), uploaded diagnostic reports, prescribed NCVBDC treatment schedule (ACT-SP or CQ+PQ), **Friday Dry Day** guidance, hazard reporting, and PHC/ANM follow-up appointments.
2. **ASHA (Level 1 — Village / Habitation, `asha`)**: Logs **fortnightly house-to-house ACD** fever screens, bivalent RDT results, Day 1 notifications <=24h, 14-day Primaquine supervision, weekly patient clinical states, and **Friday Dry Day** / LLIN community outreach.
3. **ANM (Level 2 — Sub-Centre, `anm`)**: Supervises ASHAs at Sub-Centre level, screens pregnant women & infants (enforcing Primaquine blocks), compiles M1/M2 into IHIP Form S, uploads diagnostic documents, and tracks maternal/weekly follow-ups.
4. **MPHW / MPHA(M) (Level 2 — Sub-Centre, `mphw`)**: Conducts fortnightly active surveillance in remote hamlets, logs blood slides (M2), supports Day 3 source investigation, executes Day 7 RACD & focal IRS/Temephos/Bti/Gambusia, and updates **VC1–VC4** & **Friday Dry Day** logs.
5. **Health Supervisor (Level 3 — Sector / PHC, `health_supervisor`)**: Performs **9-Point Field Inspection Checklists** across Sub-Centres, reconciles M1–M4 & VC1–VC6 registers, tracks pending work calendar alerts, and monitors stock reorder thresholds.
6. **MTS — Malaria Technical Supervisor (Level 4 — Mandal / Cluster, `mts`)**: Audits RDT/microscopy EQA quality, checks 1–3–7 SLA compliance, coordinates Day 7 foci containment, and submits mandal-level 9-Point Field Inspections.
7. **MPHEO / Subunit Officer (Level 5 — Block / Sub-Unit, `mpheo`)**: Manages block IRS/LLIN/Friday Dry Day micro-plans, **VC1–VC6** vector control formats, sub-unit antimalarial/larvicide buffer stocks, and RRT logistics.
8. **Medical Officer — PHC MO (Level 6 — PHC Clinical, `phc_mo`)**: Reviews field submissions, runs AI Report Scanner on lab PDFs/images, approves NCVBDC CDSS regimens, completes mandatory **Day 3 case investigations** (travel history, likely source, Indigenous/Imported/Relapse), exercises clinical state overrides, and submits IHIP Form P/L.
9. **DVBD Consultant (Level 7 — District Technical, `dvbd_consultant`)**: Audits district-wide 1–3–7 SLA performance, GIS foci stratification, IHIP/ABDM sync queues, M1–M4 & VC1–VC6 datasets, and non-punitive role KPIs.
10. **District Malaria Officer — DMO (Level 7 — District Technical, `dmo`)**: Inspects GIS Foci & Hotspots, dispatches **Rapid Response Teams (RRT)** within 48 hours, manages district stocks, reviews **DMO PHC Ranking** (non-punitive multi-metric evaluation), and oversees district-wide 9-Point Field Inspections.
11. **DM&HO — District Medical & Health Officer (Level 8 — District Head, `dmho`)**: District administrative lead enforcing the **10-Point Proposed District Administrative Order**, overseeing all blocks, ITDA Paderu inter-departmental convergence, zero-mortality audits, and state/national NCVBDC reporting. *(Legacy `state_ncvbdc` login remains supported as a compatibility alias.)*

## Key Platform Modules
- **Dashboard & Case Entry**: Real-time surveillance KPIs (API, ABER, SPR), new case entry with automatic NCVBDC CDSS regimen generation and auto-initialized Day 1 notification.
- **Patient Dossier & 1–3–7 SLA Tracker**: Per-patient timeline with uploaded lab reports, AI-extracted findings, **1–3–7 Case Response SLA** tab (Day 1 <=24h, Day 3 <=72h investigation & classification, Day 7 <=7d RACD & focal vector control), weekly care milestones, and appointment booking.
- **9-Point Field Inspection Checklist**: Digital scoring and corrective-action tracking across Household coverage, Fever surveillance, Testing, Treatment, Follow-up, LLIN, IRS, Registers, and Reporting.
- **Role Work Calendar & Pending Alerts**: Daily, Weekly (**Every Friday — Friday Dry Day**), Fortnightly (15-day ACD per 26 September 2025 NCVBDC advisory), and Monthly task checklists with pending/overdue alert counts per role.
- **DMO PHC Ranking & Role KPIs**: Non-punitive multi-metric PHC and role performance analytics across coverage, testing, treatment quality, 1–3–7 timeliness, zero mortality, vector control, and trends — never judging staff solely by raw case count changes.
- **Stock & VC1–VC6 Vector Control**: District inventory tracking for ACT-SP, Chloroquine, Primaquine, RDTs, LLINs, Temephos/Bti, IRS rounds, and structured **VC1–VC6** vector control format logs.
- **GIS Foci Map & IHIP/ABDM Sync Queue**: Spatial *Pf*/*Pv* mapping with 48h RRT dispatch and outbound IHIP Form-S/P/L & ABDM FHIR R4 bundle sync.

## Sources & References
- ASR Malaria Control — Hierarchy-wise Functional Field Work and Accountability Framework (Paderu Tribal Areas, ASR District)
- NCVBDC Operational Workflows, 26 September 2025 Advisory & ABDM FHIR R4 Standards — [ncvbdc.mohfw.gov.in](https://ncvbdc.mohfw.gov.in) / [abdm.gov.in](https://abdm.gov.in)
