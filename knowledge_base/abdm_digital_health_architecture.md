# ABDM Digital Health Architecture: ABHA, HPR, HFR & FHIR R4

## Federated Architecture & Core Building Blocks
The **Ayushman Bharat Digital Mission (ABDM)** operates on a **federated architecture**: patient health records remain stored at the point of care (PHCs, hospitals, labs) and are exchanged securely only with patient consent.
- **ABHA (Ayushman Bharat Health Account)**: A voluntary **14-digit** unique health ID (and linked ABHA address, e.g., `name@abdm`) that uniquely identifies a citizen and links their longitudinal malaria and clinical records across public and private providers.
- **HPR (Healthcare Professionals Registry)**: A verified national registry of licensed doctors, nurses, and allied health professionals (including PHC Medical Officers and specialists) enabling real-time credential verification.
- **HFR (Health Facility Registry)**: A comprehensive national directory of public and private health facilities (Sub-Centres, PHCs, CHCs, District Hospitals, diagnostic labs, pharmacies), each assigned a unique HFR ID.

## Consent Manager (HIE-CM) & Consent Artifacts
- **HIE-CM (Health Information Exchange & Consent Manager)**: An intermediary layer linked to each patient's ABHA address.
- **Consent Artifact**: A cryptographically signed, machine-readable digital permission specifying:
  - **Who** is requesting data (Health Information User — **HIU**)
  - **Where** data comes from (Health Information Provider — **HIP**)
  - **What** specific records/date range are shared, **Purpose** of use, and **Expiry** duration.
- Health data cannot be exchanged across ABDM gateways without a valid, active consent artifact (processed asynchronously via `/api/abdm/bridge/v0.5/callback`).

## HL7 FHIR R4 & NRCeS Standards
ABDM mandates **HL7 FHIR R4** with **NRCeS** (National Resource Centre for EHR Standards) India implementation profiles, using **SNOMED CT**, **LOINC**, and **ICD-10** terminologies:
- `Patient`: Demographics, 14-digit ABHA number, ABHA address, and ASR mandal/village location.
- `Condition`: ICD-10 diagnosis codes — **B50** (*P. falciparum*), **B51** (*P. vivax*), **B52** (*P. malariae*), **B54** (Unspecified malaria).
- `DiagnosticReport` / `Observation`: Bivalent RDT result, microscopy parasite species and density, hemoglobin (g/dL), and G6PD status.
- `MedicationRequest`: NCVBDC-compliant ACT-SP / ACT-AL / Chloroquine / Primaquine regimen with dose, frequency, and duration.

## Sources & References
- Ayushman Bharat Digital Mission (ABDM) Architecture & Sandbox Documentation, National Health Authority (NHA), Government of India — [abdm.gov.in](https://abdm.gov.in)
- NRCeS FHIR R4 Implementation Guide for ABDM — [nrces.in](https://www.nrces.in)
