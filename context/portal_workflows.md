# NCVBDC Malaria Portal — Workflows & Role Guide

## Hierarchical Roles & Login
1. **Citizen Portal (Level 1)**: Residents/patients log in via mobile or 14-digit **ABHA ID** to view malaria test status (*Pf*/*Pv*), uploaded diagnostic reports, prescribed NCVBDC treatment schedule (ACT-SP or CQ+PQ), and book PHC/ANM follow-up appointments.
2. **ANM / ASHA / MPHW (Level 2)**: Field workers log fever cases (RDT *Pf*/*Pv*, microscopy), capture village GPS coordinates, submit IHIP Form S/M1 entries, upload patient diagnostic documents, and record weekly clinical states (`improving`, `stable`, `deteriorating`, `cured`).
3. **PHC Medical Officer (Level 3)**: Reviews field submissions, runs AI Report Scanner on uploaded lab PDFs/images to extract parasite species/count/Hb, approves NCVBDC CDSS care plans (checking pregnancy/G6PD/infant contraindications), submits Day 3 case investigations, and schedules follow-up visits.
4. **District Malaria Officer — DMO (Level 4)**: Inspects GIS Foci & Hotspots (Google Maps / Leaflet), dispatches **Rapid Response Teams (RRT)** within 48 hours, monitors ACT-SP, Chloroquine, Primaquine, RDT, Temephos, and LLIN stock levels, and audits IHIP/ABDM sync queues.
5. **State / NCVBDC National (Level 5)**: Views statewide and national aggregates, Category 0–3 API stratification, 1-3-7 compliance logs, and ABDM FHIR R4 bridge health.

## Key Platform Modules
- **Dashboard & Case Entry**: Real-time surveillance KPIs (API, ABER, SPR), new case entry with automatic NCVBDC CDSS regimen generation.
- **Patient Dossier & Weekly Care Plan**: Per-patient timeline with uploaded lab reports, AI-extracted findings, Day 3/7/14/28 follow-up tracking, and appointment booking.
- **GIS Foci & Hotspot Map**: Spatial distribution of *Pf*, *Pv*, and mixed cases across ASR mandals with RRT alert overlays and 7-day RACD radius tracking.
- **IHIP & ABDM Sync Queue**: Outbound IHIP Form-S/P/L submissions and ABDM FHIR R4 `DiagnosticReport`/`Condition`/`MedicationRequest` bundles with retry and `/api/abdm/bridge/v0.5/callback` verification.
- **Stock & Vector Control**: District inventory tracking for ACT-SP, Chloroquine, Primaquine, bivalent RDT kits, LLINs, Temephos/Bti, and IRS spray rounds.

## Sources & References
- NCVBDC Operational Workflows & ABDM FHIR R4 Integration Standards — [ncvbdc.mohfw.gov.in](https://ncvbdc.mohfw.gov.in) / [abdm.gov.in](https://abdm.gov.in)
