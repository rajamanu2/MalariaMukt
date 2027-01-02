package com.ncvbdc.malariamukt

import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.AuthSession
import com.ncvbdc.malariamukt.data.CaseCreate
import com.ncvbdc.malariamukt.data.CaseResponse137Update
import com.ncvbdc.malariamukt.data.ChatRequest
import com.ncvbdc.malariamukt.data.CorrectiveAction
import com.ncvbdc.malariamukt.data.CrossNotification
import com.ncvbdc.malariamukt.data.DiseaseCatalogResponse
import com.ncvbdc.malariamukt.data.EntomologySite
import com.ncvbdc.malariamukt.data.FieldInspection
import com.ncvbdc.malariamukt.data.HouseholdCreate
import com.ncvbdc.malariamukt.data.HouseholdsSummaryResponse
import com.ncvbdc.malariamukt.data.LogisticsIndent
import com.ncvbdc.malariamukt.data.MalariaCase
import com.ncvbdc.malariamukt.data.MonthlyReviewResponse
import com.ncvbdc.malariamukt.data.OfflineSyncBatchResponse
import com.ncvbdc.malariamukt.data.OfflineSyncItemResult
import com.ncvbdc.malariamukt.data.OfflineSyncStore
import com.ncvbdc.malariamukt.data.Options
import com.ncvbdc.malariamukt.data.PatientDossier
import com.ncvbdc.malariamukt.data.PhcMicroplan
import com.ncvbdc.malariamukt.data.PhcRankingResponse
import com.ncvbdc.malariamukt.data.SeasonalTrendsResponse
import com.ncvbdc.malariamukt.data.StaffKpisResponse
import com.ncvbdc.malariamukt.data.TrainingHubResponse
import com.ncvbdc.malariamukt.data.UrgentEscalation
import com.ncvbdc.malariamukt.data.UrgentEscalationCreate
import com.ncvbdc.malariamukt.data.VectorControlFormatsResponse
import com.ncvbdc.malariamukt.data.WorkCalendarResponse
import kotlinx.coroutines.runBlocking
import kotlinx.serialization.encodeToString
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

class AsrFrameworkModelsTest {
    private val json = Api.json

    @Test
    fun decodesDigitContainingResponse137FieldsCorrectly() {
        val raw = """
            {
              "case": { "id": 42, "case_uid": "MLR-TEST42", "patient_name": "Killo Raju" },
              "response_137": {
                "id": 7,
                "case_id": 42,
                "day1_notified_at": "2026-12-28T10:00:00Z",
                "day1_notified_by": "ASHA Satyavati",
                "day1_within_sla": true,
                "day1_notes": "RDT positive reported within 24h",
                "day3_investigated_at": "2026-12-29T11:00:00Z",
                "day3_investigated_by": "MTS Ramakrishna",
                "day3_travel_history": "Forest / Podu",
                "day3_likely_source": "Local hill stream",
                "day3_classification_confirmed": "Indigenous",
                "day3_within_sla": true,
                "day3_notes": "Confirmed indigenous focus",
                "day7_completed_at": "2026-12-30T15:00:00Z",
                "day7_completed_by": "MPHW Srinivas",
                "day7_racd_screened_households": 48,
                "day7_racd_slides_or_rdts": 112,
                "day7_vector_control_actions": "Focal IRS + LLIN + Friday Dry Day",
                "day7_within_sla": true,
                "day7_notes": "Focus cleared",
                "overall_sla_status": "Completed (1-3-7)",
                "updated_at": "2026-12-30T15:00:00Z"
              }
            }
        """.trimIndent()

        val dossier = json.decodeFromString(PatientDossier.serializer(), raw)
        val r = dossier.response137
        assertNotNull(r)
        assertEquals(7, r!!.id)
        assertEquals(42, r.caseId)
        assertEquals("2026-12-28T10:00:00Z", r.day1NotifiedAt)
        assertEquals("ASHA Satyavati", r.day1NotifiedBy)
        assertTrue(r.day1WithinSla)
        assertEquals("RDT positive reported within 24h", r.day1Notes)
        assertEquals("2026-12-29T11:00:00Z", r.day3InvestigatedAt)
        assertEquals("MTS Ramakrishna", r.day3InvestigatedBy)
        assertEquals("Forest / Podu", r.day3TravelHistory)
        assertEquals("Local hill stream", r.day3LikelySource)
        assertEquals("Indigenous", r.day3ClassificationConfirmed)
        assertTrue(r.day3WithinSla)
        assertEquals("Confirmed indigenous focus", r.day3Notes)
        assertEquals("2026-12-30T15:00:00Z", r.day7CompletedAt)
        assertEquals("MPHW Srinivas", r.day7CompletedBy)
        assertEquals(48, r.day7RacdScreenedHouseholds)
        assertEquals(112, r.day7RacdSlidesOrRdts)
        assertEquals("Focal IRS + LLIN + Friday Dry Day", r.day7VectorControlActions)
        assertTrue(r.day7WithinSla)
        assertEquals("Focus cleared", r.day7Notes)
        assertEquals("Completed (1-3-7)", r.overallSlaStatus)
    }

    @Test
    fun day1UpdateDoesNotSerializeDay3OrDay7Fields() {
        val payload = CaseResponse137Update(
            day1NotifiedBy = "ASHA Satyavati",
            day1Notes = "Notified within 12h",
            markDay1Done = true,
        )
        val encoded = json.encodeToString(CaseResponse137Update.serializer(), payload)
        assertTrue(encoded.contains("\"mark_day1_done\":true"))
        assertTrue(encoded.contains("\"day1_notified_by\":\"ASHA Satyavati\""))
        assertFalse(encoded.contains("mark_day3_done"))
        assertFalse(encoded.contains("mark_day7_done"))
        assertFalse(encoded.contains("day3_"))
        assertFalse(encoded.contains("day7_"))
    }

    @Test
    fun decodesInspectionPhcRankingStaffKpisAndVectorControl() {
        val inspRaw = """
            {
              "id": 3,
              "inspection_uid": "INSP-ASR-2026-003",
              "district": "Alluri Sitharama Raju",
              "block": "Paderu",
              "phc_name": "Paderu PHC",
              "score_out_of_9": 8,
              "compliance_pct": 88.9,
              "status": "Compliant"
            }
        """.trimIndent()
        val insp = json.decodeFromString(FieldInspection.serializer(), inspRaw)
        assertEquals(8, insp.scoreOutOf9)
        assertEquals("Compliant", insp.status)

        val rankRaw = """
            {
              "district": "Alluri Sitharama Raju",
              "methodology_note": "Non-punitive",
              "phcs": [
                {
                  "rank": 1,
                  "phc_name": "Paderu PHC",
                  "block": "Paderu",
                  "composite_score": 91.5,
                  "timeliness_137_pct": 94.2,
                  "trend_label": "Improving"
                }
              ]
            }
        """.trimIndent()
        val rank = json.decodeFromString(PhcRankingResponse.serializer(), rankRaw)
        assertEquals(1, rank.phcs.size)
        assertEquals(94.2, rank.phcs.first().timeliness137Pct, 0.01)

        val kpiRaw = """
            {
              "district": "Alluri Sitharama Raju",
              "evaluation_principle": "Multi-metric",
              "roles": [
                {
                  "role": "asha",
                  "level": 1,
                  "title": "ASHA",
                  "composite_score": 92.0,
                  "sla_137_pct": 96.5,
                  "inspection_avg_score": 8.5,
                  "pending_tasks": 2,
                  "kpis": [
                    { "metric": "ACD", "target": 95.0, "actual": 92.0, "unit": "%", "status": "Watch" }
                  ]
                }
              ]
            }
        """.trimIndent()
        val kpis = json.decodeFromString(StaffKpisResponse.serializer(), kpiRaw)
        assertEquals(96.5, kpis.roles.first().sla137Pct, 0.01)

        val vcRaw = """
            {
              "formats_meta": [
                { "format_code": "VC1", "format_title": "VC1 Plan", "frequency": "Weekly (Every Friday)", "responsible_roles": ["mphw"] }
              ],
              "records": [
                { "id": 1, "record_uid": "VC1-ASR-001", "format_code": "VC1", "target_units": 100, "covered_units": 92, "coverage_pct": 92.0, "dry_day_observed": true }
              ]
            }
        """.trimIndent()
        val vc = json.decodeFromString(VectorControlFormatsResponse.serializer(), vcRaw)
        assertEquals("VC1", vc.formatsMeta.first().formatCode)
        assertTrue(vc.records.first().dryDayObserved)

        val calRaw = """
            {
              "role": "asha",
              "pending_alerts_count": 3,
              "overdue_count": 1,
              "cadence_summary": { "Daily": 1, "Weekly": 1, "Monthly": 1 },
              "tasks": [ { "id": 1, "task_uid": "TSK-1", "role": "asha", "cadence": "Weekly", "title": "Friday Dry Day", "status": "Pending" } ],
              "alerts": []
            }
        """.trimIndent()
        val cal = json.decodeFromString(WorkCalendarResponse.serializer(), calRaw)
        assertEquals(3, cal.pendingAlertsCount)
        assertEquals(1, cal.overdueCount)
    }

    @Test
    fun rbacRulesAndElevenFallbackRoles() {
        assertEquals(11, Options.fallbackRoles.size)
        val expectedSlugs = setOf(
            "citizen", "asha", "anm", "mphw", "health_supervisor",
            "mts", "mpheo", "phc_mo", "dvbd_consultant", "dmo", "dmho",
        )
        assertEquals(expectedSlugs, Options.fallbackRoles.map { it.role }.toSet())

        val citizen = AuthSession(role = "citizen", level = 0)
        assertTrue(citizen.isCitizen)
        assertFalse(citizen.canManage)
        assertFalse(citizen.canEditStock)
        assertFalse(citizen.canClinicalOverride)

        val asha = AuthSession(role = "asha", level = 1)
        assertFalse(asha.isCitizen)
        assertTrue(asha.canManage)
        assertFalse(asha.canEditStock)
        assertFalse(asha.canClinicalOverride)

        val hs = AuthSession(role = "health_supervisor", level = 3)
        assertFalse(hs.isCitizen)
        assertTrue(hs.canManage)
        assertTrue(hs.canEditStock)
        assertFalse(hs.canClinicalOverride)

        val mo = AuthSession(role = "phc_mo", level = 6)
        assertFalse(mo.isCitizen)
        assertTrue(mo.canManage)
        assertTrue(mo.canEditStock)
        assertTrue(mo.canClinicalOverride)
    }

    @Test
    fun decodesExtendedGovernanceMicroplansAndSeasonalTrends() {
        val reviewRaw = """
            {
              "district": "Alluri Sitharama Raju",
              "review_period": "December 2026",
              "mandate_reference": "Sec. 8F Monthly Review",
              "total_points": 12,
              "agenda_items": [
                {
                  "point_number": 1,
                  "title": "Previous Month Performance",
                  "status": "On Track",
                  "metric_summary": "12 positives / 140 tested (TPR 8.6%)",
                  "details": { "total_cases_recorded": 140, "test_positivity_rate_pct": 8.6 },
                  "action_required": "Sustain fortnightly ACD"
                }
              ],
              "printable_summary": "ASR Monthly Review Summary"
            }
        """.trimIndent()
        val review = json.decodeFromString(MonthlyReviewResponse.serializer(), reviewRaw)
        assertEquals(12, review.totalPoints)
        assertEquals(1, review.agendaItems.size)
        assertEquals("On Track", review.agendaItems.first().status)

        val actRaw = """
            {
              "id": 4,
              "action_uid": "ACT-ASR-2026-004",
              "phc": "Paderu PHC",
              "block": "Paderu",
              "observation": "Verify evening LLIN use",
              "assigned_to": "MO, Paderu PHC",
              "due_date": "2027-01-15",
              "status": "Open"
            }
        """.trimIndent()
        val act = json.decodeFromString(CorrectiveAction.serializer(), actRaw)
        assertEquals("ACT-ASR-2026-004", act.actionUid)

        val mpRaw = """
            {
              "id": 2,
              "microplan_uid": "MP-ASR-2026-002",
              "phc": "Chintapalli PHC",
              "block": "Chintapalli",
              "high_risk_villages_count": 7,
              "priority_villages": "Lothugedda, Tajangi",
              "monthly_fever_target": 620,
              "monthly_rdt_target": 580,
              "irs_round1_date": "2026-05-15",
              "irs_round2_date": "2026-08-20",
              "llin_target": 1500,
              "status": "Active"
            }
        """.trimIndent()
        val mp = json.decodeFromString(PhcMicroplan.serializer(), mpRaw)
        assertEquals("2026-05-15", mp.irsRound1Date)
        assertEquals("2026-08-20", mp.irsRound2Date)

        val trendRaw = """
            {
              "district": "Alluri Sitharama Raju",
              "years": [2022, 2023, 2024, 2025, 2026],
              "annual_totals": { "2022": 2698, "2026": 1085 },
              "five_year_reduction_pct": 59.8,
              "monthly_trends": [
                { "month": "Aug", "y2022": 438, "y2023": 365, "y2024": 295, "y2025": 221, "y2026": 168, "season": "Monsoon Peak" }
              ],
              "monsoon_surge_summary": {
                "peak_months": ["June", "July", "August", "September"],
                "monsoon_share_pct": 53.6,
                "irs_round1_window": "May (Pre-Monsoon)",
                "irs_round2_window": "August (Peak Monsoon)",
                "advisory": "Complete Round-1 IRS before June."
              },
              "high_risk_forest_fringe_villages": [
                {
                  "village": "Lothugedda",
                  "block": "Chintapalli",
                  "phc": "Chintapalli PHC",
                  "api_per_1000": 9.1,
                  "dominant_vector": "An. fluviatilis",
                  "risk_tier": "High-Risk Forest Fringe",
                  "priority_action": "Focal IRS + LLIN"
                }
              ],
              "active_microplans_count": 5,
              "total_high_risk_villages_planned": 28
            }
        """.trimIndent()
        val trends = json.decodeFromString(SeasonalTrendsResponse.serializer(), trendRaw)
        assertEquals(59.8, trends.fiveYearReductionPct, 0.01)
        assertEquals(438, trends.monthlyTrends.first().y2022)
        assertEquals(168, trends.monthlyTrends.first().y2026)
        assertEquals(9.1, trends.highRiskForestFringeVillages.first().apiPer1000, 0.01)
        assertEquals("May (Pre-Monsoon)", trends.monsoonSurgeSummary.irsRound1Window)
    }

    @Test
    fun decodesHouseholdsEscalationsIndentsCrossNotifyEntomologyAndTraining() {
        val hhSumRaw = """
            {
              "district": "Alluri Sitharama Raju",
              "total_households": 10,
              "surveyed_households": 8,
              "fortnightly_coverage_pct": 80.0,
              "missed_habitations_count": 2,
              "missed_habitations": [
                { "id": 9, "household_uid": "HH-ASR-009", "block": "G. Madugula", "village": "Solabham", "habitation": "Hilltop", "head_of_household": "Korra Somayya", "last_fortnightly_survey_date": "2026-12-01" }
              ],
              "total_llin_distributed": 24,
              "llin_sleeping_verified_count": 7,
              "actual_llin_sleeping_pct": 70.0,
              "total_fever_cases_found": 3,
              "advisory_reference": "NCVBDC 26 Sep 2025"
            }
        """.trimIndent()
        val hhSum = json.decodeFromString(HouseholdsSummaryResponse.serializer(), hhSumRaw)
        assertEquals(2, hhSum.missedHabitationsCount)
        assertEquals(70.0, hhSum.actualLlinSleepingPct, 0.01)

        val escRaw = """
            {
              "id": 1,
              "escalation_uid": "ESC-ASR-001",
              "severity": "Severe Malaria",
              "block": "Paderu",
              "phc": "Paderu PHC",
              "patient_name": "Killo Raju",
              "escalated_to": "DMO",
              "status": "Open"
            }
        """.trimIndent()
        assertEquals("Severe Malaria", json.decodeFromString(UrgentEscalation.serializer(), escRaw).severity)

        val indRaw = """
            {
              "id": 3,
              "indent_uid": "IND-ASR-003",
              "category": "Spray Pumps & PPE",
              "item_name": "Hand Compression Sprayer",
              "current_qty": 2,
              "required_qty": 10,
              "urgency": "Critical",
              "escalated_to": "DM&HO",
              "status": "Pending"
            }
        """.trimIndent()
        assertEquals("Critical", json.decodeFromString(LogisticsIndent.serializer(), indRaw).urgency)

        val cnRaw = """
            {
              "id": 5,
              "notification_uid": "XNOT-ASR-005",
              "record_type": "Migrant Cross-Notification",
              "facility_or_source": "Koraput Border Clinic",
              "origin_district_or_state": "Odisha",
              "patient_name": "M. Apparao",
              "species": "P. falciparum",
              "status": "Pending"
            }
        """.trimIndent()
        assertEquals("Odisha", json.decodeFromString(CrossNotification.serializer(), cnRaw).originDistrictOrState)

        val entoRaw = """
            {
              "id": 6,
              "site_uid": "ENTO-ASR-006",
              "village": "Chintalaveedhi",
              "block": "Paderu",
              "habitat_type": "Perennial Stream",
              "latitude": 18.0816,
              "longitude": 82.6604,
              "vector_species": "An. fluviatilis",
              "larval_density": "High",
              "intervention": "Gambusia Fish",
              "status": "Active"
            }
        """.trimIndent()
        assertEquals("Gambusia Fish", json.decodeFromString(EntomologySite.serializer(), entoRaw).intervention)

        val trnRaw = """
            {
              "modules": [
                {
                  "id": 1,
                  "module_code": "MOD-ACD-2025",
                  "title_en": "Fortnightly ACD & LLIN Verification",
                  "title_te": "పక్షం రోజుల ACD మరియు LLIN పరిశీలన",
                  "target_roles": "asha,mphw",
                  "duration_mins": 20,
                  "summary_en": "House-to-house fever screening",
                  "summary_te": "ఇంటింటికి జ్వరం పరీక్ష",
                  "key_points_en": "Test within 24h",
                  "key_points_te": "24 గంటల్లో పరీక్ష",
                  "guideline_ref": "NCVBDC 2025"
                }
              ],
              "completions": [
                {
                  "id": 1,
                  "completion_uid": "TRN-ASR-2026-001",
                  "staff_name": "ASHA Satyavati",
                  "role": "asha",
                  "block": "Paderu",
                  "module_code": "MOD-ACD-2025",
                  "quiz_score_pct": 90.0,
                  "certified": true
                }
              ],
              "summary": {
                "total_modules": 1,
                "total_completions": 1,
                "certified_count": 1,
                "average_quiz_score_pct": 90.0,
                "passing_threshold_pct": 70.0
              }
            }
        """.trimIndent()
        val hub = json.decodeFromString(TrainingHubResponse.serializer(), trnRaw)
        assertEquals(1, hub.modules.size)
        assertTrue(hub.completions.first().certified)
        assertEquals(90.0, hub.summary.averageQuizScorePct, 0.01)
    }

    @Test
    fun offlineSyncQueuePersistsAndRetainsOnlyFailedItems() = runBlocking {
        val tempFile = File.createTempFile("offline_sync_test_", ".json")
        tempFile.deleteOnExit()
        try {
            val store = OfflineSyncStore(tempFile)
            assertEquals(0, store.pendingCount())

            val h1 = store.enqueueObject(
                entityType = "household",
                payloadObj = HouseholdCreate(
                    village = "Chintalaveedhi",
                    habitation = "Main Hamlet",
                    headOfHousehold = "Killo Raju",
                    llinSleepingVerified = true,
                ),
                label = "Household Killo Raju",
                clientUuid = "uuid-hh-1",
            )
            val e1 = store.enqueueObject(
                entityType = "escalation",
                payloadObj = UrgentEscalationCreate(
                    severity = "Severe Malaria",
                    patientName = "P. Lakshman",
                    dangerSigns = "Persistent vomiting",
                ),
                label = "Severe Malaria",
                clientUuid = "uuid-esc-2",
            )
            val h2 = store.enqueueObject(
                entityType = "household",
                payloadObj = HouseholdCreate(
                    village = "Lothugedda",
                    habitation = "Upper",
                    headOfHousehold = "Korra Somayya",
                ),
                label = "Household Korra",
                clientUuid = "uuid-hh-3",
            )
            assertEquals("uuid-hh-1", h1.clientUuid)
            assertEquals("uuid-esc-2", e1.clientUuid)
            assertEquals("uuid-hh-3", h2.clientUuid)
            assertEquals(3, store.pendingCount())

            // Reload from disk to verify JSON persistence
            val reloaded = OfflineSyncStore(tempFile)
            assertEquals(3, reloaded.listPending().size)

            val resp = reloaded.syncAll(deviceId = "test-device", role = "asha") { req ->
                assertEquals(3, req.items.size)
                OfflineSyncBatchResponse(
                    deviceId = req.deviceId,
                    syncedCount = 1,
                    duplicateCount = 1,
                    failedCount = 1,
                    results = listOf(
                        OfflineSyncItemResult("uuid-hh-1", "household", "synced", 101, "HH-101", "Created"),
                        OfflineSyncItemResult("uuid-esc-2", "escalation", "duplicate", 202, "ESC-202", "Duplicate"),
                        OfflineSyncItemResult("uuid-hh-3", "household", "failed", null, "", "Validation error"),
                    ),
                )
            }
            assertEquals(1, resp.syncedCount)
            assertEquals(1, resp.duplicateCount)
            assertEquals(1, resp.failedCount)

            // Synced & duplicate items removed; failed item kept for retry
            val remaining = reloaded.listPending()
            assertEquals(1, remaining.size)
            assertEquals("uuid-hh-3", remaining.first().clientUuid)
        } finally {
            tempFile.delete()
        }
    }

    @Test
    fun decodesDiseaseCatalogAndSerializesDiseaseTypeAndChatDisease() {
        val catalogRaw = """
            {
              "total": 9,
              "diseases": [
                {
                  "code": "dengue",
                  "name": "Dengue",
                  "category": "Vector-Borne (Arboviral)",
                  "vector": "Aedes aegypti / Aedes albopictus",
                  "key_symptoms": "High fever, retro-orbital pain, rash, myalgia",
                  "diagnostic_test": "NS1 ELISA (Day 1-5) / IgM ELISA (>Day 5)",
                  "primary_treatment": "Oral fluids + Paracetamol ONLY (NO NSAIDs/Aspirin)",
                  "danger_signs": "Abdominal pain, persistent vomiting, mucosal bleeding",
                  "program": "NCVBDC"
                },
                {
                  "code": "diarrhea",
                  "name": "Diarrhea (ADD)",
                  "category": "Waterborne / Monsoon",
                  "vector": "Contaminated water / food",
                  "key_symptoms": "Loose watery stools >=3/day, dehydration",
                  "diagnostic_test": "Stool/Clinical dehydration assessment",
                  "primary_treatment": "Low-osmolarity ORS + Zinc 20mg/10mg x 14 days",
                  "danger_signs": "Lethargy, sunken eyes, unable to drink",
                  "program": "IDSP / Stop Diarrhoea"
                }
              ]
            }
        """.trimIndent()
        val catalog = json.decodeFromString(DiseaseCatalogResponse.serializer(), catalogRaw)
        assertEquals(9, catalog.total)
        assertEquals(2, catalog.diseases.size)
        assertEquals("Dengue", catalog.diseases.first().name)
        assertEquals("NCVBDC", catalog.diseases.first().program)
        assertTrue(catalog.diseases.last().primaryTreatment.contains("ORS"))

        val caseRaw = """
            {
              "id": 99,
              "case_uid": "MLR-DENG-001",
              "patient_name": "K. Lakshmi",
              "disease_type": "Dengue",
              "test_type": "NS1 ELISA",
              "species": "DENV"
            }
        """.trimIndent()
        val parsedCase = json.decodeFromString(MalariaCase.serializer(), caseRaw)
        assertEquals("Dengue", parsedCase.diseaseType)
        assertEquals("NS1 ELISA", parsedCase.testType)
        assertEquals("DENV", parsedCase.species)

        val createReq = CaseCreate(
            abhaId = "91-2814-6620-9999",
            patientName = "K. Lakshmi",
            ageYears = 24.0,
            weightKg = 52.0,
            sex = "Female",
            pregnant = false,
            pregnancyTrimester = 0,
            g6pdDeficient = false,
            severeDangerSigns = false,
            state = "Andhra Pradesh",
            district = "Alluri Sitharama Raju",
            block = "Paderu",
            village = "Chintalaveedhi",
            latitude = 18.084,
            longitude = 82.663,
            dpdpConsentGiven = true,
            diseaseType = "Diarrhea (ADD)",
            testType = "Stool/Clinical",
            species = "ADD/Vibrio",
            caseClassification = "Indigenous",
            reportedBy = "ASHA Satyavati",
        )
        val encodedCase = json.encodeToString(CaseCreate.serializer(), createReq)
        assertTrue(encodedCase.contains("\"disease_type\":\"Diarrhea (ADD)\""))

        val chatReq = ChatRequest(message = "Treatment for Dengue?", disease = "Dengue")
        val encodedChat = json.encodeToString(ChatRequest.serializer(), chatReq)
        assertTrue(encodedChat.contains("\"disease\":\"Dengue\""))
        assertEquals(9, Options.diseases.size)
    }
}
