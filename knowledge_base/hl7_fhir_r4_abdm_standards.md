# HL7 FHIR R4 Malaria Profile & ABDM / IHIP Standards

This document defines the authoritative **HL7 FHIR R4 Malaria Profile** aligned with the **Ayushman Bharat Digital Mission (ABDM)** National Resource Centre for EHR Standards (NRCES), **Healthcare Professionals Registry (HPR)**, **Health Information Exchange & Consent Manager (ABDM HIE-CM)**, and **Integrated Health Information Platform (IHIP) NCVBDC M1–M4** reporting.

## Core HL7 FHIR R4 Resources for Malaria

Every confirmed or suspected malaria encounter transmitted from Malaria Mukt Bharat to ABDM HIE-CM is packaged as a `Bundle` (`type: collection`) conforming to `https://nrces.in/ndhm/fhir/r4/StructureDefinition/DiagnosticReportLab`.

| FHIR R4 Resource | Purpose in Malaria Mukt Bharat | Key Identifiers & Terminology |
|---|---|---|
| `Patient` | Identifies the citizen via 14-digit ABHA ID (`XX-XXXX-XXXX-XXXX`), demographics, and geolocation (`latitude`, `longitude`) for 1 km RRT hotspot clustering. | System: `https://healthid.ndhm.gov.in` |
| `Practitioner` | Identifies the treating Medical Officer, ANM, or ASHA supervisor via ABDM Healthcare Professionals Registry (HPR) ID. | System: `https://hpr.abdm.gov.in` (e.g., `HPR-IN-MO-100234`) |
| `Observation` | Records parasitological test result (RDT HRP2/pLDH or blood smear microscopy), hemoglobin (Hb), platelet count, bilirubin, creatinine, and G6PD status. | LOINC & SNOMED CT India Extension |
| `DiagnosticReport` | Aggregates lab/RDT observations, microscopy slide status (`Pending`, `Confirmed`, `Concordant`), and clinical conclusion linked to `Practitioner`. | LOINC `51990-0` / `11502-2` |
| `Condition` | Encodes clinical diagnosis (`P. falciparum`, `P. vivax`, `Mixed`, or `Negative`) with ICD-10 code and case classification (`Indigenous`, `Imported`, `Relapse`). | ICD-10 `B50.9`, `B51.9`, `B50.8`, `R50.9` |
| `MedicationRequest` | Orders weight- and safety-verified ICMR antimalarial regimen (AS-SP, ACT-AL, Chloroquine, Primaquine, or parenteral Artesunate). | NCVBDC / NRCES Medication codes |

## Authoritative LOINC, SNOMED CT & ICD-10 Codes

### Diagnostic Tests (SNOMED CT & LOINC)
- **Rapid Diagnostic Test (RDT) for Malaria**: SNOMED CT `440564004` (*Rapid diagnostic test for malaria*); LOINC `70569-9` (*Plasmodium falciparum and Plasmodium vivax Ag [Presence] in Blood by Rapid immunoassay*).
- **Blood Smear Microscopy (Thick & Thin Film)**: SNOMED CT `104177005` (*Blood film examination for malaria parasites*); LOINC `32700-7` (*Microscopic observation in Blood by Giemsa stain*).
- **Hemoglobin (Hb)**: LOINC `718-7` (*Hemoglobin [Mass/volume] in Blood*, unit `g/dL`).
- **Platelet Count**: LOINC `777-3` (*Platelets [#/volume] in Blood*, unit `10*3/uL`).
- **Total Bilirubin**: LOINC `1975-2` (*Bilirubin.total [Mass/volume] in Serum or Plasma*, unit `mg/dL`).
- **Serum Creatinine**: LOINC `2160-0` (*Creatinine [Mass/volume] in Serum or Plasma*, unit `mg/dL`).
- **G6PD Screening**: LOINC `2354-9` (*Glucose-6-phosphate dehydrogenase [Enzymatic activity/volume] in Red Blood Cells*).

### Diagnosis Codes (ICD-10 & SNOMED CT)
- **Plasmodium falciparum malaria**: ICD-10 `B50.9` (`B50.0` for cerebral malaria, `B50.8` for severe/mixed); SNOMED CT `61462000`.
- **Plasmodium vivax malaria**: ICD-10 `B51.9` (`B51.8` for complicated); SNOMED CT `19484003`.
- **Malaria Ruled Out / Fever Unspecified**: ICD-10 `R50.9`.

## HPR Practitioner ID & ABDM HIE-CM Consent Flow

1. **HPR Verification**: Reporting clinicians (PHC Medical Officer, Lab Technician, ANM) carry a verified **HPR ID** (`https://hpr.abdm.gov.in`) attached to `DiagnosticReport.performer` and `MedicationRequest.requester`.
2. **ABDM HIE-CM Consent**: Before pushing or fetching Health Information (`HI`) across facilities, the citizen grants explicit, granular, revocable consent via the **HIE-CM** (`dpdp_consent_given = true`) in compliance with the DPDP Act 2023.
3. **Health Information Provider (HIP) & User (HIU)**: Malaria Mukt Bharat acts as both HIP (exposing citizen Health Vault & FHIR DiagnosticReport bundles) and HIU (ingesting linked PHC lab reports).

## IHIP NCVBDC M1–M4 Surveillance Mapping

| IHIP Form | Reporting Cadence | Trigger & Content Mapped from FHIR Bundle |
|---|---|---|
| **M1 (Fortnightly / Active Case Detection)** | Every 15 days / ASHA house-to-house | Fever suspects screened, blood slides collected, RDTs performed (`Observation`), and presumptive treatment avoided. |
| **M2 (Line List of Positive Malaria Cases)** | Immediate / Daily real-time | Every `Condition` positive for `B50.9`, `B51.9`, or `B50.8` with ABHA ID, GPS coordinates, species, and `MedicationRequest` regimen. |
| **M3 (Monthly Lab & Slide Cross-Check)** | Monthly at PHC / District Lab | Total slides examined, `microscopy_slide_status` concordance, and NIMR QA audit metrics. |
| **M4 (Monthly Vector Control & Stock)** | Monthly at Sub-centre / Block | IRS spray coverage percentage, LLIN distribution, larval source management, and RDT/ACT/CQ/PQ stock thresholds. |
