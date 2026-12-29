# DPDP Act 2023: Health Data Privacy & Consent Basics

## Overview of the DPDP Act 2023
The **Digital Personal Data Protection (DPDP) Act, 2023** (Government of India) establishes the legal framework for processing digital personal data, including clinical, diagnostic, and surveillance health records collected by hospitals, PHCs, labs, and digital health portals.

## Key Roles: Data Principal, Data Fiduciary & Data Processor
- **Data Principal**: The individual (patient/citizen) to whom the personal health data relates (or parent/lawful guardian for a child).
- **Data Fiduciary**: The entity (e.g., health department, hospital, PHC, or digital health platform) that determines the purpose and means of processing personal data.
- **Data Processor**: Any third-party software vendor or cloud service that processes personal data on behalf of a Data Fiduciary.

## Consent Principles for Health Data
Under the DPDP Act 2023, consent for processing personal data must be:
1. **Free, Specific, Informed, Unconditional, and Unambiguous**: Obtained through a clear affirmative action (no pre-ticked boxes or bundled blanket waivers).
2. **Clear Privacy Notice**: Before or at the time of requesting consent, the Data Fiduciary must provide a plain-language notice (available in English and regional languages such as Telugu/Hindi) stating *what* data is collected, the *specific purpose* (e.g., malaria treatment, ABDM record sharing), and *how to withdraw consent* or file a grievance.
3. **Right to Withdraw Consent**: A patient can withdraw consent at any time as easily as they gave it, without affecting prior lawful processing.
4. **Data Minimization & Retention**: Collect only data necessary for the stated health purpose, and erase/anonymize it once the purpose is served unless retention is required by law (e.g., public health surveillance mandates).

## Alignment with ABDM & Security Safeguards
- **ABDM Synergy**: ABDM's **HIE-CM consent artifacts** operationalize DPDP principles by enforcing granular, purpose-bound, time-limited consent for sharing FHIR R4 health records.
- **Security & Breach Notification**: Data Fiduciaries must implement reasonable security safeguards (encryption in transit/at rest, role-based access control, audit logs) to prevent personal data breaches, and must notify the **Data Protection Board of India** and affected individuals in the event of a breach.

## Sources & References
- The Digital Personal Data Protection Act, 2023 (No. 22 of 2023), Ministry of Electronics and Information Technology (MeitY), Government of India — [meity.gov.in](https://www.meity.gov.in)
- ABDM Data Privacy & Consent Management Framework, National Health Authority — [abdm.gov.in](https://abdm.gov.in)
