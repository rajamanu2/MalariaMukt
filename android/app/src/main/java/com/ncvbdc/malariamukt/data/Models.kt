package com.ncvbdc.malariamukt.data

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable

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
    val species: String = "",
    val classification: String = "",
    val regimenName: String = "",
    val severeDangerSigns: Boolean = false,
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
    val title: String = "",
    val titleHi: String = "",
    val titleTe: String = "",
    val authMethod: String = "",
    val jurisdiction: String = "",
    val demoId: String = "",
    val demoName: String = "",
    val defaultBlock: String = "",
)

@Serializable
data class RolesResponse(val roles: List<RoleInfo> = emptyList())

@Serializable
data class AuthSession(
    val token: String = "",
    val role: String = "",
    val level: Int = 0,
    val roleTitle: String = "",
    val userName: String = "",
    val identifier: String = "",
    val district: String = "",
    val block: String = "",
    val subCenter: String = "",
    val defaultScope: String = "asr",
) {
    val isCitizen: Boolean get() = role == "citizen"
    val canManage: Boolean get() = level >= 2
    val canEditStock: Boolean get() = level >= 3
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
data class PatientDossier(
    val case: MalariaCase = MalariaCase(),
    val carePlan: List<CarePlanStep> = emptyList(),
    val reports: List<PatientReport> = emptyList(),
    val weeklyReports: List<WeeklyReport> = emptyList(),
    val integrationLogs: List<IntegrationLog> = emptyList(),
    val schedules: List<ScheduledVisit> = emptyList(),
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
data class ChatResponse(
    val answer: String = "",
    val sources: List<ChatSource> = emptyList(),
    val liveStats: ChatLiveStats? = null,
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

// ---------- Constants ----------

object Options {
    val states = listOf(
        "Andhra Pradesh", "Odisha", "Jharkhand", "Chhattisgarh", "Assam",
        "Meghalaya", "Tripura", "Mizoram", "Maharashtra", "Madhya Pradesh",
    )
    val species = listOf("P. falciparum", "P. vivax", "Mixed", "Negative")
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

    val fallbackRoles = listOf(
        RoleInfo("citizen", 1, "Citizen / Patient (ABHA)", authMethod = "14-Digit ABHA ID + Mobile OTP",
            jurisdiction = "Individual Health Record (ASR District)", demoId = "91-2814-6620-1104",
            demoName = "Killo Raju (Chintalaveedhi, Paderu)", defaultBlock = "Paderu"),
        RoleInfo("anm", 2, "ANM / ASHA / MPW (Sub-Center)", authMethod = "HPR / Employee ID + Mobile OTP",
            jurisdiction = "Chintalaveedhi SC, Paderu Block, ASR", demoId = "HPR-AP-ASR-ANM-104",
            demoName = "ANM Satyavati (Paderu SC)", defaultBlock = "Paderu"),
        RoleInfo("phc_mo", 3, "PHC Medical Officer / Lab Tech", authMethod = "e-Pramaan / HPR ID + OTP",
            jurisdiction = "Paderu PHC, Alluri Sitharama Raju", demoId = "HPR-AP-ASR-MO-012",
            demoName = "Dr. K. Venkata Rao (MO, Paderu PHC)", defaultBlock = "Paderu"),
        RoleInfo("dmho", 4, "DMHO / District Malaria Officer (ASR)", authMethod = "NIC e-Pramaan Official ID + OTP",
            jurisdiction = "Alluri Sitharama Raju (ASR) District, AP", demoId = "NIC-AP-DMHO-ASR-01",
            demoName = "Dr. R. Subba Rao (DMHO, ASR District)", defaultBlock = "All Blocks (ASR)"),
        RoleInfo("state_ncvbdc", 5, "State / National NCVBDC Officer", authMethod = "NIC Gov.in SSO / e-Pramaan",
            jurisdiction = "Andhra Pradesh & All-India NCVBDC", demoId = "NIC-GOI-NCVBDC-01",
            demoName = "Joint Director (NCVBDC / AP State)", defaultBlock = "All India"),
    )
}
