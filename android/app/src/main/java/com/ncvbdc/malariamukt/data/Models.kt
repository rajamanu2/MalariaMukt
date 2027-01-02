package com.ncvbdc.malariamukt.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.JsonObject

// ---------- Responses ----------

@Serializable
data class MalariaCase(
    val id: Int = 0,
    val caseUid: String = "",
    val abhaId: String = "",
    val patientName: String = "",
    val ageYears: Double = 0.0,
    val weightKg: Double = 0.0,
    val sex: String = "",
    val pregnant: Boolean = false,
    val pregnancyTrimester: Int = 0,
    val g6pdDeficient: Boolean = false,
    val severeDangerSigns: Boolean = false,
    val state: String = "",
    val district: String = "",
    val block: String = "",
    val village: String = "",
    val latitude: Double = 0.0,
    val longitude: Double = 0.0,
    val dpdpConsentGiven: Boolean = false,
    @SerialName("disease_type") val diseaseType: String = "Malaria",
    val testType: String = "",
    val species: String = "",
    val microscopySlideStatus: String = "",
    val caseClassification: String = "",
    val regimenName: String = "",
    val regimenNotes: String = "",
    val primaquineBlocked: Boolean = false,
    val primaquineBlockReason: String = "",
    val pqDaysCompleted: Int = 0,
    val pqTotalDays: Int = 0,
    @SerialName("treatment_failure_72h") val treatmentFailure72h: Boolean = false,
    val ihipFormType: String = "",
    val ihipSyncStatus: String = "",
    val clinicalState: String = "",
    val reportedBy: String = "",
    val createdAt: String = "",
)

@Serializable
data class GisPin(
    val id: Int = 0,
    val caseUid: String = "",
    val patientName: String = "",
    val village: String = "",
    val block: String = "",
    val district: String = "",
    val state: String = "",
    val latitude: Double = 0.0,
    val longitude: Double = 0.0,
    val locationShared: Boolean = false,
    val locationUpdatedAt: String? = null,
    val species: String = "",
    val classification: String = "",
    val regimenName: String = "",
    val severeDangerSigns: Boolean = false,
)

@Serializable
data class PatientLocationRequest(
    val abhaId: String,
    val latitude: Double? = null,
    val longitude: Double? = null,
    val enabled: Boolean = true,
)

@Serializable
data class PatientLocationResponse(
    val status: String = "",
    val abhaId: String = "",
    val found: Boolean = true,
    val caseUid: String = "",
    val patientName: String = "",
    val village: String = "",
    val locationShared: Boolean = false,
    val latitude: Double? = null,
    val longitude: Double? = null,
    val locationUpdatedAt: String? = null,
)

@Serializable
data class RrtAlert(
    val id: Int = 0,
    val alertUid: String = "",
    val district: String = "",
    val block: String = "",
    val village: String = "",
    val latitude: Double = 0.0,
    val longitude: Double = 0.0,
    @SerialName("case_count_1km") val caseCount1km: Int = 0,
    val severity: String = "",
    val status: String = "",
    val assignedTeam: String = "",
)

@Serializable
data class GisFoci(
    val pins: List<GisPin> = emptyList(),
    val rrtAlerts: List<RrtAlert> = emptyList(),
)

@Serializable
data class StockItem(
    val id: Int = 0,
    val block: String = "",
    val district: String = "",
    val commodity: String = "",
    val category: String = "",
    val quantityAvailable: Int = 0,
    val reorderThreshold: Int = 0,
    val unit: String = "",
    val irsCoveragePct: Double = 0.0,
    val lowStock: Boolean = false,
)

@Serializable
data class M4Consolidated(
    val totalSuspectsTested: Int = 0,
    val totalPositive: Int = 0,
    val pfCases: Int = 0,
    val pvCases: Int = 0,
    val indigenousCases: Int = 0,
    val importedCases: Int = 0,
    val testPositivityRatePct: Double = 0.0,
    @SerialName("avg_14d_pq_adherence_pct") val avg14dPqAdherencePct: Double = 0.0,
    @SerialName("treatment_failures_72h") val treatmentFailures72h: Int = 0,
)

@Serializable
data class IhipSummary(
    @SerialName("m1_fever_cases_total") val m1FeverCasesTotal: Int = 0,
    @SerialName("m2_microscopy_slides") val m2MicroscopySlides: Int = 0,
    @SerialName("m3_stock_items") val m3StockItems: Int = 0,
    @SerialName("m3_low_stock_alerts") val m3LowStockAlerts: Int = 0,
    @SerialName("m4_consolidated") val m4Consolidated: M4Consolidated = M4Consolidated(),
)

@Serializable
data class CdssRecommendation(
    val regimenName: String = "",
    val regimenNotes: String = "",
    val primaquineBlocked: Boolean = false,
    val primaquineBlockReason: String = "",
    val pqTotalDays: Int = 0,
    val isEmergencyReferral: Boolean = false,
)

@Serializable
data class RoleInfo(
    val role: String = "",
    val level: Int = 0,
    val levelLabel: String = "",
    val title: String = "",
    val titleHi: String = "",
    val titleTe: String = "",
    val authMethod: String = "",
    val jurisdiction: String = "",
    val demoId: String = "",
    val demoName: String = "",
    val defaultBlock: String = "",
    val accountabilitySummary: String = "",
)

@Serializable
data class RolesResponse(val roles: List<RoleInfo> = emptyList())

@Serializable
data class AuthSession(
    val token: String = "",
    val role: String = "",
    val level: Int = 0,
    val levelLabel: String = "",
    val roleTitle: String = "",
    val userName: String = "",
    val identifier: String = "",
    val district: String = "",
    val block: String = "",
    val subCenter: String = "",
    val defaultScope: String = "asr",
) {
    val isCitizen: Boolean get() = role == "citizen"
    val canManage: Boolean get() = !isCitizen && level >= 1
    val canEditStock: Boolean get() = !isCitizen && level >= 3
    val canClinicalOverride: Boolean get() = !isCitizen && level >= 6
    val scopeDistrict: String? get() = if (defaultScope == "india") null else district.ifBlank { null }
    val firstName: String
        get() = userName.substringBefore("(").trim()
            .removePrefix("Dr. ").removePrefix("ANM ").split(" ").firstOrNull { it.length > 1 } ?: userName
}

@Serializable
data class SendOtpResponse(val status: String = "", val message: String = "", val sandboxOtp: String = "")

@Serializable
data class IntegrationLog(
    val id: Int = 0,
    val caseId: Int = 0,
    val caseUid: String = "",
    val targetSystem: String = "",
    val ackId: String = "",
    val status: String = "",
    val payloadSummary: String = "",
    val createdAt: String = "",
)

@Serializable
data class IhipSyncResponse(
    val ackId: String = "",
    val targetSystem: String = "",
    val status: String = "",
    val createdAt: String = "",
)

@Serializable
data class BundleSummary(
    val bundleId: String = "",
    val resourceCount: Int = 0,
    val resourceTypes: List<String> = emptyList(),
    val abhaId: String = "",
    val profile: String = "",
)

@Serializable
data class AbdmPushResponse(
    val ackId: String = "",
    val targetSystem: String = "",
    val status: String = "",
    val caseId: Int = 0,
    val caseUid: String = "",
    val createdAt: String = "",
    val bundleSummary: BundleSummary? = null,
)

@Serializable
data class PatientReport(
    val id: Int = 0,
    val caseId: Int = 0,
    val reportType: String = "",
    val fileName: String = "",
    val contentType: String = "",
    val clinicalFindings: String = "",
    val uploadedBy: String = "",
    val uploaderRole: String = "",
    val aiRiskLevel: String = "",
    val aiSummary: String = "",
    val createdAt: String = "",
)

@Serializable
data class CarePlanStep(
    val id: Int = 0,
    val caseId: Int = 0,
    val dayLabel: String = "",
    val title: String = "",
    val instructions: String = "",
    val category: String = "",
    val completed: Boolean = false,
    val completedBy: String = "",
    val completedAt: String? = null,
    val createdAt: String = "",
)

@Serializable
data class WeeklyReport(
    val id: Int = 0,
    val caseId: Int = 0,
    val weekNumber: Int = 0,
    val patientState: String = "",
    val feverStatus: String = "",
    val adherencePct: Int = 0,
    val parasiteClearance: String = "",
    val notes: String = "",
    val reportedBy: String = "",
    val uploaderRole: String = "",
    val createdAt: String = "",
)

@Serializable
data class ScheduledVisit(
    val id: Int = 0,
    val caseId: Int = 0,
    val visitType: String = "",
    val scheduledDate: String = "",
    val timeSlot: String = "",
    val facilityOrLocation: String = "",
    val assignedTo: String = "",
    val status: String = "",
    val bookedBy: String = "",
    val notes: String = "",
    val createdAt: String = "",
)

@Serializable
data class ProposedVisit(
    val visitType: String = "",
    val scheduledDate: String = "",
    val timeSlot: String = "",
    val facilityOrLocation: String = "",
    val assignedTo: String = "",
    val notes: String = "",
)

@Serializable
data class AiScanResult(
    val reportId: Int = 0,
    val caseId: Int = 0,
    val engineMode: String = "",
    val confidencePct: Double = 0.0,
    val extractedSpecies: String = "",
    val biomarkers: List<String> = emptyList(),
    val redFlags: List<String> = emptyList(),
    val riskLevel: String = "",
    val recommendedState: String = "",
    val summary: String = "",
    val proposedVisits: List<ProposedVisit> = emptyList(),
)

@Serializable
data class CaseResponse137(
    val id: Int = 0,
    val caseId: Int = 0,
    @SerialName("day1_notified_at") val day1NotifiedAt: String? = null,
    @SerialName("day1_notified_by") val day1NotifiedBy: String = "",
    @SerialName("day1_within_sla") val day1WithinSla: Boolean = true,
    @SerialName("day1_notes") val day1Notes: String = "",
    @SerialName("day3_investigated_at") val day3InvestigatedAt: String? = null,
    @SerialName("day3_investigated_by") val day3InvestigatedBy: String = "",
    @SerialName("day3_travel_history") val day3TravelHistory: String = "",
    @SerialName("day3_likely_source") val day3LikelySource: String = "",
    @SerialName("day3_classification_confirmed") val day3ClassificationConfirmed: String = "",
    @SerialName("day3_within_sla") val day3WithinSla: Boolean = false,
    @SerialName("day3_notes") val day3Notes: String = "",
    @SerialName("day7_completed_at") val day7CompletedAt: String? = null,
    @SerialName("day7_completed_by") val day7CompletedBy: String = "",
    @SerialName("day7_racd_screened_households") val day7RacdScreenedHouseholds: Int = 0,
    @SerialName("day7_racd_slides_or_rdts") val day7RacdSlidesOrRdts: Int = 0,
    @SerialName("day7_vector_control_actions") val day7VectorControlActions: String = "",
    @SerialName("day7_within_sla") val day7WithinSla: Boolean = false,
    @SerialName("day7_notes") val day7Notes: String = "",
    @SerialName("overall_sla_status") val overallSlaStatus: String = "Day 1 Done",
    val updatedAt: String = "",
)

@Serializable
data class CaseResponse137Update(
    @SerialName("day1_notified_at") val day1NotifiedAt: String? = null,
    @SerialName("day1_notified_by") val day1NotifiedBy: String? = null,
    @SerialName("day1_notes") val day1Notes: String? = null,
    @SerialName("day3_investigated_at") val day3InvestigatedAt: String? = null,
    @SerialName("day3_investigated_by") val day3InvestigatedBy: String? = null,
    @SerialName("day3_travel_history") val day3TravelHistory: String? = null,
    @SerialName("day3_likely_source") val day3LikelySource: String? = null,
    @SerialName("day3_classification_confirmed") val day3ClassificationConfirmed: String? = null,
    @SerialName("day3_notes") val day3Notes: String? = null,
    @SerialName("day7_completed_at") val day7CompletedAt: String? = null,
    @SerialName("day7_completed_by") val day7CompletedBy: String? = null,
    @SerialName("day7_racd_screened_households") val day7RacdScreenedHouseholds: Int? = null,
    @SerialName("day7_racd_slides_or_rdts") val day7RacdSlidesOrRdts: Int? = null,
    @SerialName("day7_vector_control_actions") val day7VectorControlActions: String? = null,
    @SerialName("day7_notes") val day7Notes: String? = null,
    @SerialName("mark_day1_done") val markDay1Done: Boolean? = null,
    @SerialName("mark_day3_done") val markDay3Done: Boolean? = null,
    @SerialName("mark_day7_done") val markDay7Done: Boolean? = null,
)

@Serializable
data class PatientDossier(
    val case: MalariaCase = MalariaCase(),
    val carePlan: List<CarePlanStep> = emptyList(),
    val reports: List<PatientReport> = emptyList(),
    val weeklyReports: List<WeeklyReport> = emptyList(),
    val integrationLogs: List<IntegrationLog> = emptyList(),
    val schedules: List<ScheduledVisit> = emptyList(),
    @SerialName("response_137") val response137: CaseResponse137? = null,
)

@Serializable
data class FieldInspection(
    val id: Int = 0,
    val inspectionUid: String = "",
    val district: String = "",
    val block: String = "",
    val phcName: String = "",
    val subCenter: String = "",
    val village: String = "",
    val inspectorRole: String = "",
    val inspectorName: String = "",
    val inspectedStaffRole: String = "",
    val inspectedStaffName: String = "",
    val inspectionDate: String = "",
    val householdCoverageOk: Boolean = false,
    val feverSurveillanceOk: Boolean = false,
    val testingOk: Boolean = false,
    val treatmentOk: Boolean = false,
    val followupOk: Boolean = false,
    val llinOk: Boolean = false,
    val irsOk: Boolean = false,
    val registersOk: Boolean = false,
    val reportingOk: Boolean = false,
    @SerialName("score_out_of_9") val scoreOutOf9: Int = 0,
    val compliancePct: Double = 0.0,
    val observations: String = "",
    val correctiveAction: String = "",
    val status: String = "",
    val createdAt: String = "",
)

@Serializable
data class FieldInspectionCreate(
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val phcName: String = "Paderu PHC",
    val subCenter: String = "",
    val village: String = "",
    val inspectorRole: String,
    val inspectorName: String,
    val inspectedStaffRole: String = "asha",
    val inspectedStaffName: String = "",
    val inspectionDate: String? = null,
    val householdCoverageOk: Boolean = false,
    val feverSurveillanceOk: Boolean = false,
    val testingOk: Boolean = false,
    val treatmentOk: Boolean = false,
    val followupOk: Boolean = false,
    val llinOk: Boolean = false,
    val irsOk: Boolean = false,
    val registersOk: Boolean = false,
    val reportingOk: Boolean = false,
    val observations: String = "",
    val correctiveAction: String = "",
)

@Serializable
data class FieldInspectionUpdate(
    val householdCoverageOk: Boolean? = null,
    val feverSurveillanceOk: Boolean? = null,
    val testingOk: Boolean? = null,
    val treatmentOk: Boolean? = null,
    val followupOk: Boolean? = null,
    val llinOk: Boolean? = null,
    val irsOk: Boolean? = null,
    val registersOk: Boolean? = null,
    val reportingOk: Boolean? = null,
    val observations: String? = null,
    val correctiveAction: String? = null,
    val status: String? = null,
)

@Serializable
data class WorkCalendarTask(
    val id: Int = 0,
    val taskUid: String = "",
    val role: String = "",
    val cadence: String = "",
    val title: String = "",
    val description: String = "",
    val scheduledDayHint: String = "",
    val dueDate: String = "",
    val district: String = "",
    val block: String = "",
    val subCenter: String = "",
    val status: String = "Pending",
    val priority: String = "Normal",
    val completedBy: String = "",
    val completedAt: String? = null,
    val createdAt: String = "",
)

@Serializable
data class WorkCalendarAlert(
    val taskId: Int = 0,
    val taskUid: String = "",
    val role: String = "",
    val cadence: String = "",
    val title: String = "",
    val dueDate: String = "",
    val scheduledDayHint: String = "",
    val status: String = "",
    val priority: String = "",
    val block: String = "",
)

@Serializable
data class WorkCalendarResponse(
    val role: String = "all",
    val pendingAlertsCount: Int = 0,
    val overdueCount: Int = 0,
    val cadenceSummary: Map<String, Int> = emptyMap(),
    val tasks: List<WorkCalendarTask> = emptyList(),
    val alerts: List<WorkCalendarAlert> = emptyList(),
)

@Serializable
data class WorkCalendarTaskCreate(
    val role: String,
    val cadence: String,
    val title: String,
    val description: String = "",
    val scheduledDayHint: String = "",
    val dueDate: String? = null,
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val subCenter: String = "",
    val status: String = "Pending",
    val priority: String = "Normal",
)

@Serializable
data class WorkCalendarTaskUpdate(
    val status: String,
    val completedBy: String = "",
)

@Serializable
data class PhcRankingItem(
    val rank: Int = 0,
    val phcName: String = "",
    val block: String = "",
    val district: String = "",
    val compositeScore: Double = 0.0,
    val surveillanceCoveragePct: Double = 0.0,
    val testingQualityPct: Double = 0.0,
    val treatmentQualityPct: Double = 0.0,
    @SerialName("timeliness_137_pct") val timeliness137Pct: Double = 0.0,
    val vectorControlPct: Double = 0.0,
    val mortalityZeroScore: Double = 0.0,
    val casesTested: Int = 0,
    val positives: Int = 0,
    val tprPct: Double = 0.0,
    val trendLabel: String = "",
    val evaluationNote: String = "",
)

@Serializable
data class PhcRankingResponse(
    val district: String = "",
    val methodologyNote: String = "",
    val phcs: List<PhcRankingItem> = emptyList(),
)

@Serializable
data class StaffKpiMetric(
    val metric: String = "",
    val target: Double = 0.0,
    val actual: Double = 0.0,
    val unit: String = "",
    val status: String = "",
)

@Serializable
data class StaffRoleKpi(
    val role: String = "",
    val level: Int = 0,
    val title: String = "",
    val compositeScore: Double = 0.0,
    @SerialName("sla_137_pct") val sla137Pct: Double = 0.0,
    val inspectionAvgScore: Double = 0.0,
    val pendingTasks: Int = 0,
    val kpis: List<StaffKpiMetric> = emptyList(),
)

@Serializable
data class StaffKpisResponse(
    val district: String = "",
    val evaluationPrinciple: String = "",
    val roles: List<StaffRoleKpi> = emptyList(),
)

@Serializable
data class VectorControlFormatMeta(
    val formatCode: String = "",
    val formatTitle: String = "",
    val frequency: String = "",
    val responsibleRoles: List<String> = emptyList(),
    val description: String = "",
)

@Serializable
data class VectorControlLog(
    val id: Int = 0,
    val recordUid: String = "",
    val formatCode: String = "",
    val formatTitle: String = "",
    val district: String = "",
    val block: String = "",
    val phcName: String = "",
    val village: String = "",
    val reportingPeriod: String = "",
    val targetUnits: Int = 0,
    val coveredUnits: Int = 0,
    val coveragePct: Double = 0.0,
    val dryDayObserved: Boolean = false,
    val larvicideUsed: String = "",
    val llinDistributed: Int = 0,
    val irsRoomsSprayed: Int = 0,
    val submittedBy: String = "",
    val submittedRole: String = "",
    val remarks: String = "",
    val createdAt: String = "",
)

@Serializable
data class VectorControlFormatsResponse(
    val formatsMeta: List<VectorControlFormatMeta> = emptyList(),
    val records: List<VectorControlLog> = emptyList(),
)

@Serializable
data class VectorControlLogCreate(
    val formatCode: String,
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val phcName: String = "",
    val village: String = "",
    val reportingPeriod: String = "",
    val targetUnits: Int = 0,
    val coveredUnits: Int = 0,
    val dryDayObserved: Boolean = false,
    val larvicideUsed: String = "",
    val llinDistributed: Int = 0,
    val irsRoomsSprayed: Int = 0,
    val submittedBy: String = "",
    val submittedRole: String = "mphw",
    val remarks: String = "",
)

@Serializable
data class ChatSource(
    val folder: String = "",
    val file: String = "",
    val section: String = "",
    val score: Double = 0.0,
    val snippet: String = "",
)

@Serializable
data class ChatLiveStats(
    val totalCases: Int = 0,
    val asrCases: Int = 0,
    val pfCases: Int = 0,
    val pvCases: Int = 0,
    val activeRrtAlerts: Int = 0,
    val lowStockItems: Int = 0,
    val openHazardReports: Int = 0,
)

@Serializable
data class RiskMetrics(
    val riskLevel: String = "Low",
    val speciesStatus: String = "Not Applicable",
    val urgency: String = "Routine",
    val biomarkers: List<String> = emptyList(),
    val redFlags: List<String> = emptyList(),
)

@Serializable
data class PrescriptionGuidance(
    val applicable: Boolean = false,
    val regimen: String = "",
    val dosageSummary: String = "",
    val safetyChecks: List<String> = emptyList(),
    val nextSteps: List<String> = emptyList(),
)

@Serializable
data class ClientAction(
    val type: String = "",
    val target: String? = null,
    val docId: Int? = null,
    val langCode: String? = null,
    val number: String? = null,
)

@Serializable
data class GraphTrace(
    val nodesExecuted: List<String> = emptyList(),
    val wiredHops: Int = 0,
    val linkedTopics: List<String> = emptyList(),
)

@Serializable
data class VaultAnalysisDetail(
    val docId: Int = 0,
    val title: String = "",
    val folder: String = "",
    val fileName: String = "",
    val isValidReport: Boolean = true,
    val summary: String = "",
    val riskMetrics: RiskMetrics = RiskMetrics(),
    val prescription: PrescriptionGuidance = PrescriptionGuidance(),
    val whatShouldBeDone: List<String> = emptyList(),
    val linkedKnowledge: List<ChatSource> = emptyList(),
)

@Serializable
data class VoiceHistoryTurn(
    val role: String,
    val text: String,
)

@Serializable
data class VoiceCommandRequest(
    val transcript: String,
    val langCode: String = "te",
    val abhaId: String? = null,
    val patientName: String? = null,
    val role: String = "citizen",
    val level: Int? = null,
    val district: String? = null,
    val block: String? = null,
    val subCenter: String? = null,
    val roleTitle: String? = null,
    val docId: Int? = null,
    val currentScreen: String = "home",
    val includeAudio: Boolean = true,
    val history: List<VoiceHistoryTurn>? = null,
)

@Serializable
data class TtsRequest(
    val text: String,
    val langCode: String = "en",
)

@Serializable
data class VoiceGreetingResponse(
    val greeting: String = "",
    val spokenText: String = "",
    val langCode: String = "te",
    val patientName: String = "",
    val hasActiveCase: Boolean = false,
    val species: String = "",
    val pqProgress: String = "",
    val ttsAudioB64: String? = null,
    val ttsMime: String? = null,
)

typealias VoiceCommandResponse = ChatResponse

@Serializable
data class ChatResponse(
    val answer: String = "",
    val spokenText: String = "",
    val langCode: String = "en",
    val intent: String = "CLINICAL_QA",
    val clientAction: ClientAction? = null,
    val riskMetrics: RiskMetrics? = null,
    val prescription: PrescriptionGuidance? = null,
    val whatShouldBeDone: List<String> = emptyList(),
    val graphTrace: GraphTrace? = null,
    val sources: List<ChatSource> = emptyList(),
    val liveStats: ChatLiveStats? = null,
    val ttsAudioB64: String? = null,
    val ttsMime: String? = null,
    val transcript: String? = null,
)

// ---------- Requests ----------

@Serializable
data class SendOtpRequest(val role: String, val identifier: String)

@Serializable
data class LoginRequest(
    val role: String,
    val identifier: String,
    val otp: String,
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val subCenter: String = "Chintalaveedhi SC",
)

@Serializable
data class CaseCreate(
    val abhaId: String,
    val patientName: String,
    val ageYears: Double,
    val weightKg: Double,
    val sex: String,
    val pregnant: Boolean,
    val pregnancyTrimester: Int,
    val g6pdDeficient: Boolean,
    val severeDangerSigns: Boolean,
    val state: String,
    val district: String,
    val block: String,
    val village: String,
    val latitude: Double,
    val longitude: Double,
    val dpdpConsentGiven: Boolean,
    @SerialName("disease_type") val diseaseType: String = "Malaria",
    val testType: String,
    val species: String,
    val caseClassification: String,
    val reportedBy: String,
)

@Serializable
data class CdssPreviewRequest(
    val ageYears: Double,
    val weightKg: Double,
    val pregnant: Boolean,
    val pregnancyTrimester: Int,
    val g6pdDeficient: Boolean,
    val severeDangerSigns: Boolean,
    val state: String,
    val species: String,
)

@Serializable
data class CarePlanCreate(val dayLabel: String, val title: String, val instructions: String, val category: String)

@Serializable
data class CarePlanToggle(val completed: Boolean, val completedBy: String)

@Serializable
data class WeeklyReportCreate(
    val weekNumber: Int,
    val patientState: String,
    val feverStatus: String,
    val adherencePct: Int,
    val parasiteClearance: String,
    val notes: String,
    val reportedBy: String,
    val uploaderRole: String,
)

@Serializable
data class ClinicalStateUpdate(val clinicalState: String, val microscopySlideStatus: String? = null)

@Serializable
data class ConsentUpdate(val dpdpConsentGiven: Boolean)

@Serializable
data class ScheduleCreate(
    val visitType: String,
    val scheduledDate: String,
    val timeSlot: String,
    val facilityOrLocation: String,
    val assignedTo: String,
    val bookedBy: String,
    val notes: String = "",
)

@Serializable
data class AutoBookRequest(val visits: List<ScheduleCreate>, val recommendedState: String? = null, val bookedBy: String)

@Serializable
data class ScheduleStatusUpdate(val status: String)

@Serializable
data class RrtDispatch(val assignedTeam: String, val status: String)

@Serializable
data class StockUpdate(val quantityAvailable: Int, val irsCoveragePct: Double? = null)

@Serializable
data class ChatRequest(
    val message: String,
    val topK: Int = 4,
    val abhaId: String? = null,
    val patientName: String? = null,
    val docId: Int? = null,
    val langCode: String = "en",
    val role: String = "citizen",
    val currentScreen: String = "",
    val disease: String? = null,
)

@Serializable
data class VaultDocument(
    val id: Int = 0,
    val source: String = "vault",
    val abhaId: String = "",
    val patientName: String = "",
    val caseId: Int? = null,
    val folder: String = "Scan Reports",
    val title: String = "",
    val notes: String = "",
    val fileName: String = "",
    val contentType: String = "",
    val fileUrl: String = "",
    val aiRiskLevel: String = "",
    val aiSummary: String = "",
    val syncedToRag: Boolean = true,
    val createdAt: String = "",
)

@Serializable
data class VaultFolderCount(val name: String = "", val count: Int = 0)

@Serializable
data class VaultResponse(
    val abhaId: String = "",
    val patientName: String = "",
    val folderPath: String = "",
    val folders: List<VaultFolderCount> = emptyList(),
    val documents: List<VaultDocument> = emptyList(),
)

@Serializable
data class HazardReport(
    val id: Int = 0,
    val reportUid: String = "",
    val reporterAbha: String = "",
    val reporterName: String = "",
    val reporterRole: String = "citizen",
    val hazardType: String = "",
    val severity: String = "Medium",
    val description: String = "",
    val district: String = "",
    val block: String = "",
    val village: String = "",
    val addressHint: String = "",
    val latitude: Double = 0.0,
    val longitude: Double = 0.0,
    val photoFileName: String = "",
    val photoUrl: String = "",
    val status: String = "Reported",
    val assignedTeam: String = "",
    val resolutionNotes: String = "",
    val createdAt: String = "",
    val updatedAt: String = "",
)

@Serializable
data class HazardStatusUpdate(
    val status: String,
    val assignedTeam: String? = null,
    val resolutionNotes: String? = null,
)

@Serializable
data class AppUpdateInfo(
    val versionCode: Int = 0,
    val versionName: String = "",
    val apkUrl: String = "",
    val playStoreUrl: String = "",
    val releaseNotes: String = "",
    val forceUpdate: Boolean = false,
    val publishedAt: String = "",
)

// ---------- Extended ASR Malaria Control Models (9 Features) ----------

// 1. Governance: 12-Point Monthly District Review & Corrective-Action Tracker

@Serializable
data class MonthlyReviewAgendaItem(
    @SerialName("point_number") val pointNumber: Int = 0,
    val title: String = "",
    val status: String = "",
    @SerialName("metric_summary") val metricSummary: String = "",
    val details: JsonObject = JsonObject(emptyMap()),
    @SerialName("action_required") val actionRequired: String = "",
)

@Serializable
data class MonthlyReviewResponse(
    val district: String = "",
    @SerialName("review_period") val reviewPeriod: String = "",
    @SerialName("generated_at") val generatedAt: String = "",
    @SerialName("mandate_reference") val mandateReference: String = "",
    @SerialName("total_points") val totalPoints: Int = 12,
    @SerialName("agenda_items") val agendaItems: List<MonthlyReviewAgendaItem> = emptyList(),
    @SerialName("printable_summary") val printableSummary: String = "",
)

@Serializable
data class CorrectiveAction(
    val id: Int = 0,
    @SerialName("action_uid") val actionUid: String = "",
    val district: String = "",
    val phc: String = "",
    val block: String = "",
    val observation: String = "",
    @SerialName("assigned_to") val assignedTo: String = "",
    @SerialName("due_date") val dueDate: String = "",
    val status: String = "Open",
    @SerialName("closure_notes") val closureNotes: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class CorrectiveActionCreate(
    val district: String = "Alluri Sitharama Raju",
    val phc: String = "Paderu PHC",
    val block: String = "Paderu",
    val observation: String,
    @SerialName("assigned_to") val assignedTo: String,
    @SerialName("due_date") val dueDate: String? = null,
    val status: String = "Open",
    @SerialName("closure_notes") val closureNotes: String = "",
)

@Serializable
data class CorrectiveActionUpdate(
    val observation: String? = null,
    @SerialName("assigned_to") val assignedTo: String? = null,
    val phc: String? = null,
    val block: String? = null,
    @SerialName("due_date") val dueDate: String? = null,
    val status: String? = null,
    @SerialName("closure_notes") val closureNotes: String? = null,
)

// 2. Household Fortnightly Register & LLIN Sleeping Verification

@Serializable
data class HouseholdRecord(
    val id: Int = 0,
    @SerialName("household_uid") val householdUid: String = "",
    val district: String = "",
    val block: String = "",
    val village: String = "",
    val habitation: String = "",
    @SerialName("head_of_household") val headOfHousehold: String = "",
    @SerialName("members_count") val membersCount: Int = 0,
    @SerialName("llin_distributed") val llinDistributed: Int = 0,
    @SerialName("llin_sleeping_verified") val llinSleepingVerified: Boolean = false,
    @SerialName("last_fortnightly_survey_date") val lastFortnightlySurveyDate: String = "",
    @SerialName("fever_cases_found") val feverCasesFound: Int = 0,
    @SerialName("missed_habitation") val missedHabitation: Boolean = false,
    @SerialName("surveyed_by") val surveyedBy: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class MissedHabitationItem(
    val id: Int = 0,
    @SerialName("household_uid") val householdUid: String = "",
    val block: String = "",
    val village: String = "",
    val habitation: String = "",
    @SerialName("head_of_household") val headOfHousehold: String = "",
    @SerialName("last_fortnightly_survey_date") val lastFortnightlySurveyDate: String = "",
)

@Serializable
data class HouseholdsSummaryResponse(
    val district: String = "",
    val block: String? = null,
    @SerialName("total_households") val totalHouseholds: Int = 0,
    @SerialName("surveyed_households") val surveyedHouseholds: Int = 0,
    @SerialName("fortnightly_coverage_pct") val fortnightlyCoveragePct: Double = 0.0,
    @SerialName("missed_habitations_count") val missedHabitationsCount: Int = 0,
    @SerialName("missed_habitations") val missedHabitations: List<MissedHabitationItem> = emptyList(),
    @SerialName("total_llin_distributed") val totalLlinDistributed: Int = 0,
    @SerialName("llin_sleeping_verified_count") val llinSleepingVerifiedCount: Int = 0,
    @SerialName("actual_llin_sleeping_pct") val actualLlinSleepingPct: Double = 0.0,
    @SerialName("total_fever_cases_found") val totalFeverCasesFound: Int = 0,
    @SerialName("advisory_reference") val advisoryReference: String = "",
)

@Serializable
data class HouseholdCreate(
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val village: String,
    val habitation: String,
    @SerialName("head_of_household") val headOfHousehold: String,
    @SerialName("members_count") val membersCount: Int = 4,
    @SerialName("llin_distributed") val llinDistributed: Int = 2,
    @SerialName("llin_sleeping_verified") val llinSleepingVerified: Boolean = false,
    @SerialName("last_fortnightly_survey_date") val lastFortnightlySurveyDate: String? = null,
    @SerialName("fever_cases_found") val feverCasesFound: Int = 0,
    @SerialName("missed_habitation") val missedHabitation: Boolean = false,
    @SerialName("surveyed_by") val surveyedBy: String = "",
)

@Serializable
data class HouseholdUpdate(
    val block: String? = null,
    val village: String? = null,
    val habitation: String? = null,
    @SerialName("head_of_household") val headOfHousehold: String? = null,
    @SerialName("members_count") val membersCount: Int? = null,
    @SerialName("llin_distributed") val llinDistributed: Int? = null,
    @SerialName("llin_sleeping_verified") val llinSleepingVerified: Boolean? = null,
    @SerialName("last_fortnightly_survey_date") val lastFortnightlySurveyDate: String? = null,
    @SerialName("fever_cases_found") val feverCasesFound: Int? = null,
    @SerialName("missed_habitation") val missedHabitation: Boolean? = null,
    @SerialName("surveyed_by") val surveyedBy: String? = null,
)

// 3. Urgent Escalations, Severe Malaria & Death Audit

@Serializable
data class UrgentEscalation(
    val id: Int = 0,
    @SerialName("escalation_uid") val escalationUid: String = "",
    val severity: String = "Severe Malaria",
    val district: String = "",
    val block: String = "",
    val phc: String = "",
    val village: String = "",
    @SerialName("patient_name") val patientName: String = "",
    @SerialName("case_uid") val caseUid: String = "",
    @SerialName("danger_signs") val dangerSigns: String = "",
    @SerialName("reported_by") val reportedBy: String = "",
    @SerialName("escalated_to") val escalatedTo: String = "DMO",
    val status: String = "Open",
    @SerialName("audit_findings") val auditFindings: String = "",
    @SerialName("referral_facility") val referralFacility: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class UrgentEscalationCreate(
    val severity: String = "Severe Malaria",
    val district: String = "Alluri Sitharama Raju",
    val block: String = "Paderu",
    val phc: String = "Paderu PHC",
    val village: String = "",
    @SerialName("patient_name") val patientName: String = "",
    @SerialName("case_uid") val caseUid: String = "",
    @SerialName("danger_signs") val dangerSigns: String = "",
    @SerialName("reported_by") val reportedBy: String = "",
    @SerialName("escalated_to") val escalatedTo: String = "DMO",
    val status: String = "Open",
    @SerialName("audit_findings") val auditFindings: String = "",
    @SerialName("referral_facility") val referralFacility: String = "",
)

@Serializable
data class UrgentEscalationUpdate(
    val severity: String? = null,
    @SerialName("escalated_to") val escalatedTo: String? = null,
    val status: String? = null,
    @SerialName("danger_signs") val dangerSigns: String? = null,
    @SerialName("audit_findings") val auditFindings: String? = null,
    @SerialName("referral_facility") val referralFacility: String? = null,
)

// 4. PHC Microplans & 5-Year Seasonal Trends

@Serializable
data class PhcMicroplan(
    val id: Int = 0,
    @SerialName("microplan_uid") val microplanUid: String = "",
    val district: String = "",
    val phc: String = "",
    val subunit: String = "",
    val block: String = "",
    @SerialName("high_risk_villages_count") val highRiskVillagesCount: Int = 0,
    @SerialName("priority_villages") val priorityVillages: String = "",
    @SerialName("monthly_fever_target") val monthlyFeverTarget: Int = 0,
    @SerialName("monthly_rdt_target") val monthlyRdtTarget: Int = 0,
    @SerialName("irs_round1_date") val irsRound1Date: String = "",
    @SerialName("irs_round2_date") val irsRound2Date: String = "",
    @SerialName("llin_target") val llinTarget: Int = 0,
    val status: String = "Active",
    @SerialName("prepared_by") val preparedBy: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class PhcMicroplanCreate(
    val district: String = "Alluri Sitharama Raju",
    val phc: String,
    val subunit: String = "",
    val block: String = "Paderu",
    @SerialName("high_risk_villages_count") val highRiskVillagesCount: Int = 5,
    @SerialName("priority_villages") val priorityVillages: String = "",
    @SerialName("monthly_fever_target") val monthlyFeverTarget: Int = 500,
    @SerialName("monthly_rdt_target") val monthlyRdtTarget: Int = 450,
    @SerialName("irs_round1_date") val irsRound1Date: String = "2026-05-15",
    @SerialName("irs_round2_date") val irsRound2Date: String = "2026-08-15",
    @SerialName("llin_target") val llinTarget: Int = 1200,
    val status: String = "Draft",
    @SerialName("prepared_by") val preparedBy: String = "",
)

@Serializable
data class PhcMicroplanUpdate(
    val subunit: String? = null,
    @SerialName("high_risk_villages_count") val highRiskVillagesCount: Int? = null,
    @SerialName("priority_villages") val priorityVillages: String? = null,
    @SerialName("monthly_fever_target") val monthlyFeverTarget: Int? = null,
    @SerialName("monthly_rdt_target") val monthlyRdtTarget: Int? = null,
    @SerialName("irs_round1_date") val irsRound1Date: String? = null,
    @SerialName("irs_round2_date") val irsRound2Date: String? = null,
    @SerialName("llin_target") val llinTarget: Int? = null,
    val status: String? = null,
)

@Serializable
data class SeasonalMonthlyTrend(
    val month: String = "",
    @SerialName("y2022") val y2022: Int = 0,
    @SerialName("y2023") val y2023: Int = 0,
    @SerialName("y2024") val y2024: Int = 0,
    @SerialName("y2025") val y2025: Int = 0,
    @SerialName("y2026") val y2026: Int = 0,
    val season: String = "",
)

@Serializable
data class MonsoonSurgeSummary(
    @SerialName("peak_months") val peakMonths: List<String> = emptyList(),
    @SerialName("monsoon_share_pct") val monsoonSharePct: Double = 0.0,
    @SerialName("irs_round1_window") val irsRound1Window: String = "",
    @SerialName("irs_round2_window") val irsRound2Window: String = "",
    val advisory: String = "",
)

@Serializable
data class HighRiskVillageTrend(
    val village: String = "",
    val block: String = "",
    val phc: String = "",
    @SerialName("api_per_1000") val apiPer1000: Double = 0.0,
    @SerialName("dominant_vector") val dominantVector: String = "",
    @SerialName("risk_tier") val riskTier: String = "",
    @SerialName("priority_action") val priorityAction: String = "",
)

@Serializable
data class SeasonalTrendsResponse(
    val district: String = "",
    val years: List<Int> = emptyList(),
    @SerialName("annual_totals") val annualTotals: Map<String, Int> = emptyMap(),
    @SerialName("five_year_reduction_pct") val fiveYearReductionPct: Double = 0.0,
    @SerialName("monthly_trends") val monthlyTrends: List<SeasonalMonthlyTrend> = emptyList(),
    @SerialName("monsoon_surge_summary") val monsoonSurgeSummary: MonsoonSurgeSummary = MonsoonSurgeSummary(),
    @SerialName("high_risk_forest_fringe_villages") val highRiskForestFringeVillages: List<HighRiskVillageTrend> = emptyList(),
    @SerialName("active_microplans_count") val activeMicroplansCount: Int = 0,
    @SerialName("total_high_risk_villages_planned") val totalHighRiskVillagesPlanned: Int = 0,
)

// 5. Extended Logistics, PPE & Manpower Indents

@Serializable
data class LogisticsIndent(
    val id: Int = 0,
    @SerialName("indent_uid") val indentUid: String = "",
    val district: String = "",
    val category: String = "",
    @SerialName("item_name") val itemName: String = "",
    val phc: String = "",
    val block: String = "",
    @SerialName("current_qty") val currentQty: Int = 0,
    @SerialName("required_qty") val requiredQty: Int = 0,
    val urgency: String = "Normal",
    @SerialName("escalated_to") val escalatedTo: String = "DMO",
    val status: String = "Pending",
    val remarks: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class LogisticsIndentCreate(
    val district: String = "Alluri Sitharama Raju",
    val category: String,
    @SerialName("item_name") val itemName: String,
    val phc: String = "Paderu PHC",
    val block: String = "Paderu",
    @SerialName("current_qty") val currentQty: Int = 0,
    @SerialName("required_qty") val requiredQty: Int = 1,
    val urgency: String = "Normal",
    @SerialName("escalated_to") val escalatedTo: String = "DMO",
    val status: String = "Pending",
    val remarks: String = "",
)

@Serializable
data class LogisticsIndentUpdate(
    @SerialName("current_qty") val currentQty: Int? = null,
    @SerialName("required_qty") val requiredQty: Int? = null,
    val urgency: String? = null,
    @SerialName("escalated_to") val escalatedTo: String? = null,
    val status: String? = null,
    val remarks: String? = null,
)

// 6. Cross-Notification & Private Clinic Reporting

@Serializable
data class CrossNotification(
    val id: Int = 0,
    @SerialName("notification_uid") val notificationUid: String = "",
    val district: String = "",
    @SerialName("record_type") val recordType: String = "",
    @SerialName("facility_or_source") val facilityOrSource: String = "",
    @SerialName("origin_district_or_state") val originDistrictOrState: String = "",
    @SerialName("current_block") val currentBlock: String = "",
    val village: String = "",
    @SerialName("patient_name") val patientName: String = "",
    val species: String = "P. falciparum",
    @SerialName("test_type") val testType: String = "RDT",
    @SerialName("reported_by") val reportedBy: String = "",
    val status: String = "Pending",
    val notes: String = "",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class CrossNotificationCreate(
    val district: String = "Alluri Sitharama Raju",
    @SerialName("record_type") val recordType: String,
    @SerialName("facility_or_source") val facilityOrSource: String,
    @SerialName("origin_district_or_state") val originDistrictOrState: String = "",
    @SerialName("current_block") val currentBlock: String = "Paderu",
    val village: String = "",
    @SerialName("patient_name") val patientName: String,
    val species: String = "P. falciparum",
    @SerialName("test_type") val testType: String = "RDT",
    @SerialName("reported_by") val reportedBy: String = "",
    val status: String = "Pending",
    val notes: String = "",
)

@Serializable
data class CrossNotificationUpdate(
    @SerialName("origin_district_or_state") val originDistrictOrState: String? = null,
    @SerialName("current_block") val currentBlock: String? = null,
    val village: String? = null,
    val species: String? = null,
    @SerialName("test_type") val testType: String? = null,
    val status: String? = null,
    val notes: String? = null,
)

// 7. Entomological Surveillance & Larval Breeding Sites

@Serializable
data class EntomologySite(
    val id: Int = 0,
    @SerialName("site_uid") val siteUid: String = "",
    val district: String = "",
    val village: String = "",
    val block: String = "",
    @SerialName("habitat_type") val habitatType: String = "",
    val latitude: Double = 0.0,
    val longitude: Double = 0.0,
    @SerialName("vector_species") val vectorSpecies: String = "",
    @SerialName("larval_density") val larvalDensity: String = "Moderate",
    val intervention: String = "Pending",
    @SerialName("insecticide_susceptibility") val insecticideSusceptibility: String = "",
    @SerialName("surveyed_by") val surveyedBy: String = "",
    val status: String = "Active",
    @SerialName("created_at") val createdAt: String = "",
    @SerialName("updated_at") val updatedAt: String = "",
)

@Serializable
data class EntomologySiteCreate(
    val district: String = "Alluri Sitharama Raju",
    val village: String,
    val block: String = "Paderu",
    @SerialName("habitat_type") val habitatType: String,
    val latitude: Double = 18.0816,
    val longitude: Double = 82.6604,
    @SerialName("vector_species") val vectorSpecies: String = "An. fluviatilis",
    @SerialName("larval_density") val larvalDensity: String = "Moderate",
    val intervention: String = "Pending",
    @SerialName("insecticide_susceptibility") val insecticideSusceptibility: String = "Susceptible to Alpha-Cypermethrin 5%",
    @SerialName("surveyed_by") val surveyedBy: String = "",
    val status: String = "Active",
)

@Serializable
data class EntomologySiteUpdate(
    @SerialName("larval_density") val larvalDensity: String? = null,
    val intervention: String? = null,
    @SerialName("insecticide_susceptibility") val insecticideSusceptibility: String? = null,
    val status: String? = null,
)

// 8. Bilingual EN/TE ASHA & MPHW Training & Certification Hub

@Serializable
data class TrainingModule(
    val id: Int = 0,
    @SerialName("module_code") val moduleCode: String = "",
    @SerialName("title_en") val titleEn: String = "",
    @SerialName("title_te") val titleTe: String = "",
    @SerialName("target_roles") val targetRoles: String = "",
    @SerialName("duration_mins") val durationMins: Int = 15,
    @SerialName("summary_en") val summaryEn: String = "",
    @SerialName("summary_te") val summaryTe: String = "",
    @SerialName("key_points_en") val keyPointsEn: String = "",
    @SerialName("key_points_te") val keyPointsTe: String = "",
    @SerialName("guideline_ref") val guidelineRef: String = "",
    @SerialName("created_at") val createdAt: String = "",
)

@Serializable
data class TrainingCompletion(
    val id: Int = 0,
    @SerialName("completion_uid") val completionUid: String = "",
    @SerialName("staff_name") val staffName: String = "",
    val role: String = "",
    val block: String = "",
    val district: String = "",
    @SerialName("module_code") val moduleCode: String = "",
    @SerialName("quiz_score_pct") val quizScorePct: Double = 0.0,
    val certified: Boolean = false,
    @SerialName("completed_at") val completedAt: String = "",
)

@Serializable
data class TrainingSummary(
    @SerialName("total_modules") val totalModules: Int = 0,
    @SerialName("total_completions") val totalCompletions: Int = 0,
    @SerialName("certified_count") val certifiedCount: Int = 0,
    @SerialName("average_quiz_score_pct") val averageQuizScorePct: Double = 0.0,
    @SerialName("passing_threshold_pct") val passingThresholdPct: Double = 70.0,
)

@Serializable
data class TrainingHubResponse(
    val modules: List<TrainingModule> = emptyList(),
    val completions: List<TrainingCompletion> = emptyList(),
    val summary: TrainingSummary = TrainingSummary(),
)

@Serializable
data class TrainingCompletionCreate(
    @SerialName("staff_name") val staffName: String,
    val role: String,
    val block: String = "Paderu",
    val district: String = "Alluri Sitharama Raju",
    @SerialName("module_code") val moduleCode: String,
    @SerialName("quiz_score_pct") val quizScorePct: Double,
)

// 9. Offline-First Batch Sync

@Serializable
data class OfflineSyncItem(
    @SerialName("client_uuid") val clientUuid: String,
    @SerialName("entity_type") val entityType: String,
    val payload: JsonObject,
)

@Serializable
data class OfflineSyncBatchRequest(
    @SerialName("device_id") val deviceId: String,
    val role: String = "asha",
    val items: List<OfflineSyncItem>,
)

@Serializable
data class OfflineSyncItemResult(
    @SerialName("client_uuid") val clientUuid: String = "",
    @SerialName("entity_type") val entityType: String = "",
    val status: String = "",
    @SerialName("server_record_id") val serverRecordId: Int? = null,
    @SerialName("server_uid") val serverUid: String = "",
    val message: String = "",
)

@Serializable
data class OfflineSyncBatchResponse(
    @SerialName("device_id") val deviceId: String = "",
    @SerialName("synced_count") val syncedCount: Int = 0,
    @SerialName("duplicate_count") val duplicateCount: Int = 0,
    @SerialName("failed_count") val failedCount: Int = 0,
    val results: List<OfflineSyncItemResult> = emptyList(),
)

// ---------- Multi-Disease NCVBDC / IDSP Catalog ----------

@Serializable
data class DiseaseInfo(
    val code: String = "",
    val name: String = "",
    val category: String = "",
    val vector: String = "",
    @SerialName("key_symptoms") val keySymptoms: String = "",
    @SerialName("diagnostic_test") val diagnosticTest: String = "",
    @SerialName("primary_treatment") val primaryTreatment: String = "",
    @SerialName("danger_signs") val dangerSigns: String = "",
    val program: String = "",
)

@Serializable
data class DiseaseCatalogResponse(
    val total: Int = 0,
    val diseases: List<DiseaseInfo> = emptyList(),
)

// ---------- Constants ----------

object Options {
    val states = listOf(
        "Andhra Pradesh", "Odisha", "Jharkhand", "Chhattisgarh", "Assam",
        "Meghalaya", "Tripura", "Mizoram", "Maharashtra", "Madhya Pradesh",
    )
    val species = listOf("P. falciparum", "P. vivax", "Mixed", "Negative")
    val diseases = listOf(
        "Malaria",
        "Dengue",
        "Chikungunya",
        "Yellow Fever",
        "Japanese Encephalitis (JE/AES)",
        "Lymphatic Filariasis",
        "Kala-Azar",
        "Zika",
        "Diarrhea (ADD)",
    )

    fun testTypesForDisease(disease: String): List<String> = when (disease) {
        "Malaria" -> listOf("RDT", "Microscopy")
        "Dengue" -> listOf("NS1 ELISA", "IgM ELISA", "RT-PCR", "Clinical")
        "Chikungunya" -> listOf("IgM ELISA", "RT-PCR", "Clinical")
        "Yellow Fever" -> listOf("RT-PCR", "IgM ELISA", "Clinical")
        "Japanese Encephalitis (JE/AES)" -> listOf("IgM ELISA", "RT-PCR", "Clinical")
        "Lymphatic Filariasis" -> listOf("Night Blood Smear", "RDT", "Clinical")
        "Kala-Azar" -> listOf("rK39 RDT", "Microscopy", "Clinical")
        "Zika" -> listOf("RT-PCR", "IgM ELISA", "Clinical")
        "Diarrhea (ADD)" -> listOf("Stool/Clinical", "Clinical")
        else -> listOf("RDT", "Clinical")
    }

    fun speciesForDisease(disease: String): List<String> = when (disease) {
        "Malaria" -> species
        "Dengue" -> listOf("DENV", "Clinical", "Negative")
        "Chikungunya" -> listOf("CHIKV", "Clinical", "Negative")
        "Yellow Fever" -> listOf("Clinical", "Negative")
        "Japanese Encephalitis (JE/AES)" -> listOf("JEV", "Clinical", "Negative")
        "Lymphatic Filariasis" -> listOf("W. bancrofti", "Clinical", "Negative")
        "Kala-Azar" -> listOf("L. donovani", "Clinical", "Negative")
        "Zika" -> listOf("ZIKV", "Clinical", "Negative")
        "Diarrhea (ADD)" -> listOf("ADD/Vibrio", "Clinical", "Negative")
        else -> listOf("Clinical", "Negative")
    }
    val clinicalStates = listOf("Under Treatment", "Improving", "Cured", "Treatment Failure", "Referred")
    val slideStatuses = listOf("Pending", "Confirmed", "Concordant", "Not Required")
    val carePlanCategories = listOf("Medication", "Diagnostic", "Follow-Up", "Referral", "Vector Prevention")
    val feverStatuses = listOf("Afebrile", "Low-Grade Fever", "High Fever")
    val clearance = listOf("Pending", "Cleared", "Persistent")
    val visitTypes = listOf(
        "Follow-up Home Visit", "Day 3 Smear Review", "PQ Adherence Check",
        "Day 28 Parasite Clearance", "PHC Consultation", "Referral to CHC/DH",
    )
    val timeSlots = listOf("09:00 AM - 11:00 AM", "11:00 AM - 01:00 PM", "02:00 PM - 04:00 PM", "04:00 PM - 06:00 PM")
    val reportTypes = listOf("RDT Report", "Microscopy Smear", "CBC / Haemoglobin", "G6PD Test", "Discharge Summary", "Other Lab Report")
    val vaultFolders = listOf("Scan Reports", "Lab & RDT", "Microscopy", "Prescriptions", "CBC / G6PD", "Other")
    val hazardTypes = listOf("Stagnant Water", "Mosquito Breeding", "Garbage Dump", "Blocked Drain", "Overgrown Bush", "Other")
    val hazardSeverities = listOf("Low", "Medium", "High", "Critical")
    val hazardStatuses = listOf("Reported", "Assigned", "In Progress", "Cleaned")

    val asrBlocks = listOf("Paderu", "Chintapalli", "Araku Valley", "G. Madugula", "Rampachodavaram", "Maredumilli")
    val classifications137 = listOf("Indigenous", "Imported", "Relapse")
    val travelHistoryPresets = listOf("None (Local)", "Forest / Podu", "Interstate Migration", "Odisha Border Visit")
    val calendarCadences = listOf("Daily", "Weekly", "Monthly")
    val calendarStatuses = listOf("Pending", "In Progress", "Completed", "Overdue")
    val inspectionStatuses = listOf("Compliant", "Needs Action", "Critical Gap")
    val vcFormatCodes = listOf("VC1", "VC2", "VC3", "VC4", "VC5", "VC6")
    val correctiveActionStatuses = listOf("Open", "In Progress", "Closed")
    val escalationSeverities = listOf("Severe Malaria", "Malaria Death", "Unusual Cluster")
    val escalationStatuses = listOf("Open", "Acknowledged", "Resolved")
    val escalationTargets = listOf("DMO", "DM&HO", "ITDA PO")
    val microplanStatuses = listOf("Draft", "Approved", "Active")
    val indentCategories = listOf("IRS Insecticide", "Spray Pumps & PPE", "IEC/BCC Materials", "Lab & Transport", "Manpower Vacancy")
    val indentUrgencies = listOf("Normal", "Urgent", "Critical")
    val indentStatuses = listOf("Pending", "Approved", "Dispatched")
    val crossNotificationTypes = listOf("Migrant Cross-Notification", "Private Facility Report")
    val crossNotificationStatuses = listOf("Pending", "Verified", "Notified")
    val habitatTypes = listOf("Perennial Stream", "Stagnant Pool", "Check Dam", "Paddy Field", "Domestic Container")
    val vectorSpecies = listOf("An. fluviatilis", "An. culicifacies", "Mixed")
    val larvalDensities = listOf("Low", "Moderate", "High")
    val larvalInterventions = listOf("Temephos Larvicide", "Gambusia Fish", "Source Reduction", "Pending")
    val entomologyStatuses = listOf("Active", "Treated", "Cleared")

    val fallbackRoles = listOf(
        RoleInfo(
            role = "citizen", level = 0, levelLabel = "Citizen (ABHA)",
            title = "Citizen (ABHA Malaria Health Card)",
            titleHi = "नागरिक (ABHA मलेरिया स्वास्थ्य कार्ड)",
            titleTe = "పౌరుడు (ABHA మలేరియా ఆరోగ్య కార్డు)",
            authMethod = "14-Digit ABHA ID + Mobile OTP",
            jurisdiction = "Individual Health Record (ASR District)",
            demoId = "91-2814-6620-1104", demoName = "Killo Raju (Chintalaveedhi, Paderu)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "asha", level = 1, levelLabel = "Level 1 — Village / Habitation",
            title = "ASHA (Accredited Social Health Activist)",
            titleHi = "आशा (मान्यता प्राप्त सामाजिक स्वास्थ्य कार्यकर्ता)",
            titleTe = "ఆశా కార్యకర్త (గ్రామ / ఆవాస స్థాయి)",
            authMethod = "HPR / ASHA ID + Mobile OTP",
            jurisdiction = "Chintalaveedhi Habitation, Paderu Block, ASR",
            demoId = "HPR-AP-ASR-ASHA-101", demoName = "ASHA Satyavati (Chintalaveedhi, Paderu)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "anm", level = 2, levelLabel = "Level 2 — Sub-Centre",
            title = "ANM (Auxiliary Nurse Midwife)",
            titleHi = "एएनएम (सहायक नर्स मिडवाइफ — उप-केंद्र)",
            titleTe = "ఏఎన్ఎం (సబ్-సెంటర్ స్థాయి)",
            authMethod = "HPR / Employee ID + Mobile OTP",
            jurisdiction = "Chintalaveedhi SC, Paderu Block, ASR",
            demoId = "HPR-AP-ASR-ANM-104", demoName = "ANM Padmavathi (Chintalaveedhi SC, Paderu)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "mphw", level = 2, levelLabel = "Level 2 — Sub-Centre",
            title = "MPHW / MPHA(M) (Multi-Purpose Health Worker)",
            titleHi = "एमपीएचडब्ल्यू / एमपीएचए(एम) (बहुउद्देशीय स्वास्थ्य कार्यकर्ता)",
            titleTe = "ఎంపీహెచ్‌డబ్ల్యూ / ఎంపీహెచ్‌ఏ(ఎం) (సబ్-సెంటర్)",
            authMethod = "HPR / Employee ID + Mobile OTP",
            jurisdiction = "Chintalaveedhi SC, Paderu Block, ASR",
            demoId = "HPR-AP-ASR-MPHW-205", demoName = "MPHW Srinivas Rao (Paderu SC)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "health_supervisor", level = 3, levelLabel = "Level 3 — Sector / PHC",
            title = "Health Supervisor (Sector / MPHS)",
            titleHi = "स्वास्थ्य पर्यवेक्षक (सेक्टर / एमपीएचएस)",
            titleTe = "హెల్త్ సూపర్‌వైజర్ (సెక్టార్ / పిహెచ్‌సి)",
            authMethod = "HPR / Employee ID + Mobile OTP",
            jurisdiction = "Paderu Sector, Paderu Block, ASR",
            demoId = "HPR-AP-ASR-HS-301", demoName = "HS K. Narayana (Paderu Sector)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "mts", level = 4, levelLabel = "Level 4 — Mandal / Cluster",
            title = "MTS (Malaria Technical Supervisor)",
            titleHi = "एमटीएस (मलेरिया तकनीकी पर्यवेक्षक)",
            titleTe = "ఎంటిఎస్ (మలేరియా టెక్నికల్ సూపర్‌వైజర్)",
            authMethod = "HPR / Employee ID + Mobile OTP",
            jurisdiction = "Chintapalli & Paderu Cluster, ASR",
            demoId = "HPR-AP-ASR-MTS-401", demoName = "MTS B. Ramakrishna (Chintapalli Cluster)",
            defaultBlock = "Chintapalli",
        ),
        RoleInfo(
            role = "mpheo", level = 5, levelLabel = "Level 5 — Block / Sub-Unit",
            title = "MPHEO / Subunit Officer",
            titleHi = "एमपीएचईओ / सब-यूनिट अधिकारी",
            titleTe = "ఎంపీహెచ్‌ఈఓ / సబ్-యూనిట్ అధికారి",
            authMethod = "e-Pramaan / HPR ID + OTP",
            jurisdiction = "Araku Valley Sub-Unit, ASR",
            demoId = "HPR-AP-ASR-MPHEO-501", demoName = "MPHEO G. Satyanarayana (Araku Valley)",
            defaultBlock = "Araku Valley",
        ),
        RoleInfo(
            role = "phc_mo", level = 6, levelLabel = "Level 6 — PHC Clinical",
            title = "Medical Officer (PHC MO)",
            titleHi = "चिकित्सा अधिकारी (पीएचसी एमओ)",
            titleTe = "మెడికల్ ఆఫీసర్ (పిహెచ్‌సి ఎంఓ)",
            authMethod = "e-Pramaan / HPR ID + OTP",
            jurisdiction = "Paderu PHC, Alluri Sitharama Raju",
            demoId = "HPR-AP-ASR-MO-012", demoName = "Dr. K. Venkata Rao (MO, Paderu PHC)",
            defaultBlock = "Paderu",
        ),
        RoleInfo(
            role = "dvbd_consultant", level = 7, levelLabel = "Level 7 — District Technical",
            title = "DVBD Consultant (District VBD)",
            titleHi = "डीवीबीडी सलाहकार (जिला वेक्टर जनित रोग)",
            titleTe = "డివిబిడి కన్సల్టెంట్ (జిల్లా స్థాయి)",
            authMethod = "NIC e-Pramaan / HPR ID + OTP",
            jurisdiction = "Alluri Sitharama Raju (ASR) District, AP",
            demoId = "NIC-AP-DVBD-ASR-701", demoName = "Dr. P. Sailaja (DVBD Consultant, ASR)",
            defaultBlock = "All Blocks (ASR)",
        ),
        RoleInfo(
            role = "dmo", level = 7, levelLabel = "Level 7 — District Technical",
            title = "DMO (District Malaria Officer)",
            titleHi = "डीएमओ (जिला मलेरिया अधिकारी)",
            titleTe = "డిఎంఓ (జిల్లా మలేరియా అధికారి)",
            authMethod = "NIC e-Pramaan Official ID + OTP",
            jurisdiction = "Alluri Sitharama Raju (ASR) District, AP",
            demoId = "NIC-AP-DMO-ASR-702", demoName = "Dr. M. Suryanarayana (DMO, ASR District)",
            defaultBlock = "All Blocks (ASR)",
        ),
        RoleInfo(
            role = "dmho", level = 8, levelLabel = "Level 8 — District Head",
            title = "DM&HO (District Medical & Health Officer)",
            titleHi = "डीएम एंड एचओ (जिला चिकित्सा एवं स्वास्थ्य अधिकारी)",
            titleTe = "డిఎం అండ్ హెచ్‌ఓ (జిల్లా వైద్య ఆరోగ్య అధికారి)",
            authMethod = "NIC e-Pramaan Official ID + OTP",
            jurisdiction = "Alluri Sitharama Raju (ASR) District, AP",
            demoId = "NIC-AP-DMHO-ASR-01", demoName = "Dr. R. Subba Rao (DM&HO, ASR District)",
            defaultBlock = "All Blocks (ASR)",
        ),
    )
}
