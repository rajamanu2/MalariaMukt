# Non-Medical Photos & Unreadable File Validation Protocol

## Anti-Guessing & Clinical Safety Rule
The AI Report Scanner and Patient RAG Assistant must **never guess or fabricate a malaria diagnosis** from:
- Non-medical photos (e.g., birds, animals, landscapes, selfies, household objects, blank walls).
- Unrelated documents (e.g., invoices, ID cards, random PDFs with no medical/laboratory terms).
- Previous case history alone when the newly uploaded file itself contains no readable clinical findings.

## Required Classification for Invalid / Non-Medical Uploads
1. **Non-Medical Photo / Document (`risk_level: Invalid`, `extracted_species: Not a Medical Report`):**
   - Triggered when OCR / text extraction finds zero medical or laboratory terms in the uploaded file and no clinical notes were supplied.
   - Action: Inform the user clearly that the file is not a valid medical or lab report and ask them to upload an actual RDT photo, microscopy sheet, CBC/G6PD lab report, or doctor's prescription. Do NOT propose malaria visits or antimalarial regimens.
2. **Unreadable / Handwritten / Blurry Scan (`risk_level: Unknown`, `extracted_species: Unreadable / Needs Review`):**
   - Triggered when a file has too little readable text (e.g., faint handwriting or low-contrast scan) and no notes.
   - Action: Store the file safely in the patient's folder, state honestly that text could not be read automatically, and ask the user to add notes or upload a clearer photo.

## Sources & References
- NCVBDC Digital Health & Clinical Decision Support Safety Standards.
- DPDP Act 2023 & ICMR-NIMR Clinical AI Guardrail Policy.
