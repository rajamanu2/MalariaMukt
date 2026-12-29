from datetime import timezone
from app.models import MalariaCase

ICD10_MAP = {
    "P. falciparum": ("B50.9", "Plasmodium falciparum malaria, unspecified"),
    "P. vivax": ("B51.9", "Plasmodium vivax malaria, unspecified"),
    "Mixed": ("B50.8", "Other severe and complicated Plasmodium falciparum / mixed malaria"),
    "Negative": ("R50.9", "Fever, unspecified (malaria ruled out)"),
}

SNOMED_TEST_MAP = {
    "RDT": ("440564004", "Rapid diagnostic test for malaria"),
    "Microscopy": ("104177005", "Blood film examination for malaria parasites"),
}


def build_fhir_r4_bundle(case: MalariaCase) -> dict:
    """Build an ABDM-aligned HL7 FHIR R4 Bundle for a MalariaCase."""
    icd_code, icd_display = ICD10_MAP.get(case.species, ("B54", "Unspecified malaria"))
    snomed_code, snomed_display = SNOMED_TEST_MAP.get(case.test_type, ("440564004", "Malaria test"))
    ts = (
        case.created_at.astimezone(timezone.utc).isoformat()
        if case.created_at
        else "2026-12-28T00:00:00+00:00"
    )

    patient_ref = f"Patient/{case.case_uid}"
    return {
        "resourceType": "Bundle",
        "id": f"bundle-{case.case_uid}",
        "meta": {
            "profile": [
                "https://nrces.in/ndhm/fhir/r4/StructureDefinition/DiagnosticReportLab"
            ]
        },
        "type": "collection",
        "timestamp": ts,
        "entry": [
            {
                "fullUrl": f"urn:uuid:patient-{case.case_uid}",
                "resource": {
                    "resourceType": "Patient",
                    "id": case.case_uid,
                    "identifier": [
                        {
                            "system": "https://healthid.ndhm.gov.in",
                            "value": case.abha_id,
                        }
                    ],
                    "name": [{"text": case.patient_name}],
                    "gender": case.sex.lower(),
                    "address": [
                        {
                            "text": f"{case.village}, {case.block}, {case.district}, {case.state}",
                            "district": case.district,
                            "state": case.state,
                            "country": "IN",
                            "extension": [
                                {
                                    "url": "http://hl7.org/fhir/StructureDefinition/geolocation",
                                    "extension": [
                                        {"url": "latitude", "valueDecimal": case.latitude},
                                        {"url": "longitude", "valueDecimal": case.longitude},
                                    ],
                                }
                            ],
                        }
                    ],
                },
            },
            {
                "fullUrl": f"urn:uuid:obs-{case.case_uid}",
                "resource": {
                    "resourceType": "Observation",
                    "id": f"obs-{case.case_uid}",
                    "status": "final",
                    "code": {
                        "coding": [
                            {
                                "system": "http://snomed.info/sct",
                                "code": snomed_code,
                                "display": snomed_display,
                            }
                        ]
                    },
                    "subject": {"reference": patient_ref},
                    "effectiveDateTime": ts,
                    "valueString": case.species,
                },
            },
            {
                "fullUrl": f"urn:uuid:cond-{case.case_uid}",
                "resource": {
                    "resourceType": "Condition",
                    "id": f"cond-{case.case_uid}",
                    "clinicalStatus": {
                        "coding": [
                            {
                                "system": "http://terminology.hl7.org/CodeSystem/condition-clinical",
                                "code": "active",
                            }
                        ]
                    },
                    "code": {
                        "coding": [
                            {
                                "system": "http://hl7.org/fhir/sid/icd-10",
                                "code": icd_code,
                                "display": icd_display,
                            }
                        ]
                    },
                    "subject": {"reference": patient_ref},
                    "note": [
                        {
                            "text": (
                                f"Classification: {case.case_classification} | "
                                f"IHIP Form: {case.ihip_form_type} | "
                                f"DPDP Consent: {case.dpdp_consent_given}"
                            )
                        }
                    ],
                },
            },
            {
                "fullUrl": f"urn:uuid:med-{case.case_uid}",
                "resource": {
                    "resourceType": "MedicationRequest",
                    "id": f"med-{case.case_uid}",
                    "status": "active",
                    "intent": "order",
                    "medicationCodeableConcept": {"text": case.regimen_name},
                    "subject": {"reference": patient_ref},
                    "dosageInstruction": [{"text": case.regimen_notes}],
                },
            },
        ],
    }
