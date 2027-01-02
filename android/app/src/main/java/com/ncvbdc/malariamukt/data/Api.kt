package com.ncvbdc.malariamukt.data

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonNamingStrategy
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.serializer
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import java.io.File
import java.io.IOException
import java.net.URLEncoder
import java.util.concurrent.TimeUnit

class ApiException(message: String) : Exception(message)

/** Thin client for the NCVBDC FastAPI backend (same endpoints as the web portal). */
object Api {
    /** Live production backend (Hostinger KVM2 HTTPS). Reachable over any internet connection. */
    const val DEFAULT_URL = "https://malaria.mapasoftec.com"

    @Volatile
    var baseUrl: String = DEFAULT_URL

    @OptIn(ExperimentalSerializationApi::class)
    val json = Json {
        ignoreUnknownKeys = true
        coerceInputValues = true
        explicitNulls = false
        encodeDefaults = true
        isLenient = true
        namingStrategy = JsonNamingStrategy.SnakeCase
    }

    @PublishedApi
    internal val client: OkHttpClient = OkHttpClient.Builder()
        .connectTimeout(12, TimeUnit.SECONDS)
        .readTimeout(90, TimeUnit.SECONDS)
        .writeTimeout(60, TimeUnit.SECONDS)
        .build()

    @PublishedApi
    internal val jsonType = "application/json; charset=utf-8".toMediaType()

    @PublishedApi
    internal fun url(path: String) = baseUrl.trimEnd('/') + path

    private fun enc(v: String) = URLEncoder.encode(v, "UTF-8")

    @PublishedApi
    internal suspend fun execute(request: Request): String = withContext(Dispatchers.IO) {
        val response = try {
            client.newCall(request).execute()
        } catch (e: IOException) {
            throw ApiException("Unable to connect. Please check your internet connection and try again.")
        }
        response.use { resp ->
            val body = try { resp.body?.string().orEmpty() } catch (e: IOException) { "" }
            if (!resp.isSuccessful) throw ApiException(parseError(body, resp.code))
            body
        }
    }

    private fun parseError(body: String, code: Int): String = try {
        when (val detail = json.parseToJsonElement(body).jsonObject["detail"]) {
            is JsonPrimitive -> detail.content
            is JsonArray -> detail.joinToString("\n") { item ->
                val obj = item as? JsonObject
                val field = (obj?.get("loc") as? JsonArray)?.lastOrNull()?.jsonPrimitive?.content
                val msg = obj?.get("msg")?.jsonPrimitive?.content ?: item.toString()
                if (field != null) "$field: $msg" else msg
            }
            else -> "Service temporarily unavailable. Please try again."
        }
    } catch (e: Exception) {
        "Service temporarily unavailable. Please try again."
    }

    @PublishedApi
    internal suspend inline fun <reified T> get(path: String): T {
        val body = execute(Request.Builder().url(url(path)).get().build())
        return json.decodeFromString(serializer<T>(), body)
    }

    @PublishedApi
    internal suspend inline fun <reified B, reified T> send(method: String, path: String, payload: B): T {
        val rb = json.encodeToString(serializer<B>(), payload).toRequestBody(jsonType)
        val body = execute(Request.Builder().url(url(path)).method(method, rb).build())
        return json.decodeFromString(serializer<T>(), body)
    }

    @PublishedApi
    internal suspend inline fun <reified T> postEmpty(path: String): T {
        val body = execute(Request.Builder().url(url(path)).post(ByteArray(0).toRequestBody(null)).build())
        return json.decodeFromString(serializer<T>(), body)
    }

    private fun districtQs(district: String?) = if (district.isNullOrBlank()) "" else "?district=${enc(district)}"

    // ---- Health / auth ----
    suspend fun health(): String = execute(Request.Builder().url(url("/api/health")).get().build())
    suspend fun roles(): List<RoleInfo> = get<RolesResponse>("/api/auth/roles").roles
    suspend fun sendOtp(role: String, identifier: String): SendOtpResponse =
        send("POST", "/api/auth/send-otp", SendOtpRequest(role, identifier))
    suspend fun login(req: LoginRequest): AuthSession = send("POST", "/api/auth/login", req)

    // ---- Cases ----
    suspend fun cases(
        district: String? = null,
        abhaId: String? = null,
        diseaseType: String? = null,
    ): List<MalariaCase> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!abhaId.isNullOrBlank()) add("abha_id=${enc(abhaId)}")
            if (!diseaseType.isNullOrBlank() && !diseaseType.equals("All", ignoreCase = true) && !diseaseType.equals("All Diseases", ignoreCase = true)) {
                add("disease_type=${enc(diseaseType)}")
            }
        }.joinToString("&")
        return get("/api/cases" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    // ---- Multi-Disease Catalog ----
    suspend fun listDiseases(): DiseaseCatalogResponse = get("/api/diseases")
    suspend fun cdssPreview(req: CdssPreviewRequest): CdssRecommendation = send("POST", "/api/cases/cdss-preview", req)
    suspend fun createCase(req: CaseCreate): MalariaCase = send("POST", "/api/cases", req)
    suspend fun logFollowup(caseId: Int, feverPresent: Boolean): MalariaCase =
        postEmpty("/api/cases/$caseId/followup?dose_taken=true&fever_present=$feverPresent")
    suspend fun dossier(caseId: Int): PatientDossier = get("/api/cases/$caseId/dossier")

    suspend fun uploadReport(
        caseId: Int, reportType: String, findings: String, uploadedBy: String, uploaderRole: String,
        fileName: String, mime: String, bytes: ByteArray,
    ): PatientReport {
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("report_type", reportType)
            .addFormDataPart("clinical_findings", findings)
            .addFormDataPart("uploaded_by", uploadedBy)
            .addFormDataPart("uploader_role", uploaderRole)
            .addFormDataPart("file", fileName, bytes.toRequestBody(mime.toMediaTypeOrNull()))
            .build()
        val res = execute(Request.Builder().url(url("/api/cases/$caseId/reports")).post(body).build())
        return json.decodeFromString(serializer<PatientReport>(), res)
    }

    suspend fun addCarePlanStep(caseId: Int, req: CarePlanCreate): CarePlanStep =
        send("POST", "/api/cases/$caseId/care-plan", req)
    suspend fun toggleCarePlanStep(caseId: Int, stepId: Int, completed: Boolean, by: String): CarePlanStep =
        send("PATCH", "/api/cases/$caseId/care-plan/$stepId", CarePlanToggle(completed, by))
    suspend fun addWeeklyReport(caseId: Int, req: WeeklyReportCreate): WeeklyReport =
        send("POST", "/api/cases/$caseId/weekly-reports", req)
    suspend fun updateClinicalState(caseId: Int, state: String, slide: String? = null): MalariaCase =
        send("PATCH", "/api/cases/$caseId/clinical-state", ClinicalStateUpdate(state, slide))
    suspend fun updateConsent(caseId: Int, given: Boolean): MalariaCase =
        send("PATCH", "/api/cases/$caseId/consent", ConsentUpdate(given))
    suspend fun scanReport(caseId: Int, reportId: Int): AiScanResult =
        postEmpty("/api/cases/$caseId/reports/$reportId/ai-scan")
    suspend fun bookSchedule(caseId: Int, req: ScheduleCreate): ScheduledVisit =
        send("POST", "/api/cases/$caseId/schedules", req)
    suspend fun autoBook(caseId: Int, req: AutoBookRequest): List<ScheduledVisit> =
        send("POST", "/api/cases/$caseId/schedules/auto-book", req)
    suspend fun updateScheduleStatus(caseId: Int, visitId: Int, status: String): ScheduledVisit =
        send("PATCH", "/api/cases/$caseId/schedules/$visitId", ScheduleStatusUpdate(status))
    suspend fun syncIhip(caseId: Int): IhipSyncResponse = postEmpty("/api/cases/$caseId/sync-ihip")
    suspend fun pushAbdm(caseId: Int): AbdmPushResponse = postEmpty("/api/cases/$caseId/push-abdm")
    suspend fun caseResponse137(caseId: Int): CaseResponse137 = get("/api/cases/$caseId/response-137")
    suspend fun updateCaseResponse137(caseId: Int, req: CaseResponse137Update): CaseResponse137 =
        send("PATCH", "/api/cases/$caseId/response-137", req)

    // ---- ASR Accountability Framework: 9-Point Inspections, Calendar, Analytics & VC1-VC6 ----
    suspend fun inspections(
        district: String? = null,
        block: String? = null,
        inspectorRole: String? = null,
        status: String? = null,
    ): List<FieldInspection> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!inspectorRole.isNullOrBlank()) add("inspector_role=${enc(inspectorRole)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/inspections" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createInspection(req: FieldInspectionCreate): FieldInspection =
        send("POST", "/api/inspections", req)

    suspend fun updateInspection(inspectionId: Int, req: FieldInspectionUpdate): FieldInspection =
        send("PATCH", "/api/inspections/$inspectionId", req)

    suspend fun workCalendar(
        role: String? = null,
        cadence: String? = null,
        district: String? = null,
        block: String? = null,
        status: String? = null,
    ): WorkCalendarResponse {
        val qs = buildList {
            if (!role.isNullOrBlank()) add("role=${enc(role)}")
            if (!cadence.isNullOrBlank()) add("cadence=${enc(cadence)}")
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/tasks/calendar" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createCalendarTask(req: WorkCalendarTaskCreate): WorkCalendarTask =
        send("POST", "/api/tasks/calendar", req)

    suspend fun updateCalendarTask(taskId: Int, req: WorkCalendarTaskUpdate): WorkCalendarTask =
        send("PATCH", "/api/tasks/calendar/$taskId", req)

    suspend fun phcRanking(district: String? = null): PhcRankingResponse =
        get("/api/analytics/phc-ranking" + districtQs(district))

    suspend fun staffKpis(
        role: String? = null,
        district: String? = null,
        block: String? = null,
    ): StaffKpisResponse {
        val qs = buildList {
            if (!role.isNullOrBlank()) add("role=${enc(role)}")
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
        }.joinToString("&")
        return get("/api/analytics/staff-kpis" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun vectorControlFormats(
        formatCode: String? = null,
        district: String? = null,
        block: String? = null,
    ): VectorControlFormatsResponse {
        val qs = buildList {
            if (!formatCode.isNullOrBlank()) add("format_code=${enc(formatCode)}")
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
        }.joinToString("&")
        return get("/api/vector-control/formats" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createVectorControlLog(req: VectorControlLogCreate): VectorControlLog =
        send("POST", "/api/vector-control/formats", req)

    // ---- Extended ASR Features (9 Routers) ----

    // 1. Governance: Monthly Review & Corrective Actions
    suspend fun monthlyReview(district: String? = "Alluri Sitharama Raju"): MonthlyReviewResponse =
        get("/api/governance/monthly-review" + districtQs(district))

    suspend fun correctiveActions(
        district: String? = null,
        phc: String? = null,
        status: String? = null,
    ): List<CorrectiveAction> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!phc.isNullOrBlank()) add("phc=${enc(phc)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/governance/corrective-actions" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createCorrectiveAction(req: CorrectiveActionCreate): CorrectiveAction =
        send("POST", "/api/governance/corrective-actions", req)

    suspend fun updateCorrectiveAction(id: Int, req: CorrectiveActionUpdate): CorrectiveAction =
        send("PATCH", "/api/governance/corrective-actions/$id", req)

    // 2. Households Fortnightly Register & LLIN Summary
    suspend fun households(
        district: String? = null,
        block: String? = null,
        village: String? = null,
        missedOnly: Boolean = false,
    ): List<HouseholdRecord> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!village.isNullOrBlank()) add("village=${enc(village)}")
            if (missedOnly) add("missed_only=true")
        }.joinToString("&")
        return get("/api/households" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun householdsSummary(
        district: String? = null,
        block: String? = null,
    ): HouseholdsSummaryResponse {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
        }.joinToString("&")
        return get("/api/households/summary" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createHousehold(req: HouseholdCreate): HouseholdRecord =
        send("POST", "/api/households", req)

    suspend fun updateHousehold(id: Int, req: HouseholdUpdate): HouseholdRecord =
        send("PATCH", "/api/households/$id", req)

    // 3. Urgent Escalations
    suspend fun escalations(
        district: String? = null,
        block: String? = null,
        phc: String? = null,
        severity: String? = null,
        status: String? = null,
    ): List<UrgentEscalation> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!phc.isNullOrBlank()) add("phc=${enc(phc)}")
            if (!severity.isNullOrBlank()) add("severity=${enc(severity)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/escalations" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createEscalation(req: UrgentEscalationCreate): UrgentEscalation =
        send("POST", "/api/escalations", req)

    suspend fun updateEscalation(id: Int, req: UrgentEscalationUpdate): UrgentEscalation =
        send("PATCH", "/api/escalations/$id", req)

    // 4. PHC Microplans & 5-Year Seasonal Trends
    suspend fun microplans(
        district: String? = null,
        block: String? = null,
        phc: String? = null,
        status: String? = null,
    ): List<PhcMicroplan> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!phc.isNullOrBlank()) add("phc=${enc(phc)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/microplans" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createMicroplan(req: PhcMicroplanCreate): PhcMicroplan =
        send("POST", "/api/microplans", req)

    suspend fun updateMicroplan(id: Int, req: PhcMicroplanUpdate): PhcMicroplan =
        send("PATCH", "/api/microplans/$id", req)

    suspend fun seasonalTrends(district: String? = "Alluri Sitharama Raju"): SeasonalTrendsResponse =
        get("/api/microplans/seasonal-trends" + districtQs(district))

    // 5. Extended Logistics, PPE & Manpower Indents
    suspend fun indents(
        district: String? = null,
        category: String? = null,
        block: String? = null,
        phc: String? = null,
        urgency: String? = null,
        escalatedTo: String? = null,
        status: String? = null,
    ): List<LogisticsIndent> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!category.isNullOrBlank()) add("category=${enc(category)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!phc.isNullOrBlank()) add("phc=${enc(phc)}")
            if (!urgency.isNullOrBlank()) add("urgency=${enc(urgency)}")
            if (!escalatedTo.isNullOrBlank()) add("escalated_to=${enc(escalatedTo)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/indents" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createIndent(req: LogisticsIndentCreate): LogisticsIndent =
        send("POST", "/api/indents", req)

    suspend fun updateIndent(id: Int, req: LogisticsIndentUpdate): LogisticsIndent =
        send("PATCH", "/api/indents/$id", req)

    // 6. Cross-Notification & Private Clinic Reporting
    suspend fun crossNotifications(
        district: String? = null,
        recordType: String? = null,
        currentBlock: String? = null,
        species: String? = null,
        status: String? = null,
    ): List<CrossNotification> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!recordType.isNullOrBlank()) add("record_type=${enc(recordType)}")
            if (!currentBlock.isNullOrBlank() && !currentBlock.startsWith("All")) add("current_block=${enc(currentBlock)}")
            if (!species.isNullOrBlank()) add("species=${enc(species)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/cross-notifications" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createCrossNotification(req: CrossNotificationCreate): CrossNotification =
        send("POST", "/api/cross-notifications", req)

    suspend fun updateCrossNotification(id: Int, req: CrossNotificationUpdate): CrossNotification =
        send("PATCH", "/api/cross-notifications/$id", req)

    // 7. Entomological Surveillance & Larval Breeding Sites
    suspend fun entomology(
        district: String? = null,
        block: String? = null,
        habitatType: String? = null,
        vectorSpecies: String? = null,
        larvalDensity: String? = null,
        status: String? = null,
    ): List<EntomologySite> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
            if (!habitatType.isNullOrBlank()) add("habitat_type=${enc(habitatType)}")
            if (!vectorSpecies.isNullOrBlank()) add("vector_species=${enc(vectorSpecies)}")
            if (!larvalDensity.isNullOrBlank()) add("larval_density=${enc(larvalDensity)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/entomology" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createEntomologySite(req: EntomologySiteCreate): EntomologySite =
        send("POST", "/api/entomology", req)

    suspend fun updateEntomologySite(id: Int, req: EntomologySiteUpdate): EntomologySite =
        send("PATCH", "/api/entomology/$id", req)

    // 8. Bilingual Training & Certification Hub
    suspend fun training(
        role: String? = null,
        block: String? = null,
    ): TrainingHubResponse {
        val qs = buildList {
            if (!role.isNullOrBlank()) add("role=${enc(role)}")
            if (!block.isNullOrBlank() && !block.startsWith("All")) add("block=${enc(block)}")
        }.joinToString("&")
        return get("/api/training" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun completeTraining(req: TrainingCompletionCreate): TrainingCompletion =
        send("POST", "/api/training/complete", req)

    // 9. Offline-First Batch Sync
    suspend fun syncBatch(req: OfflineSyncBatchRequest): OfflineSyncBatchResponse =
        send("POST", "/api/sync/batch", req)

    // ---- Surveillance ----
    suspend fun integrationLogs(): List<IntegrationLog> = get("/api/ihip/integration-logs")
    suspend fun ihipSummary(district: String?): IhipSummary = get("/api/ihip/summary" + districtQs(district))
    suspend fun gisFoci(district: String?): GisFoci = get("/api/gis/foci" + districtQs(district))
    suspend fun getPatientLocation(abhaId: String): PatientLocationResponse =
        get("/api/gis/patient-location?abha_id=${enc(abhaId)}")
    suspend fun updatePatientLocation(req: PatientLocationRequest): PatientLocationResponse =
        send("POST", "/api/gis/patient-location", req)
    suspend fun dispatchRrt(alertId: Int, team: String, status: String): RrtAlert =
        send("PATCH", "/api/gis/rrt/$alertId", RrtDispatch(team, status))
    suspend fun stock(district: String?): List<StockItem> = get("/api/inventory" + districtQs(district))
    suspend fun updateStock(id: Int, qty: Int, irs: Double?): StockItem =
        send("PATCH", "/api/inventory/$id", StockUpdate(qty, irs))

    // ---- Assistant & Sovereign Voice ----
    suspend fun chat(
        message: String,
        abhaId: String? = null,
        patientName: String? = null,
        docId: Int? = null,
        langCode: String = "en",
        role: String = "citizen",
        currentScreen: String = "",
        disease: String? = null,
    ): ChatResponse = send(
        "POST",
        "/api/chat",
        ChatRequest(
            message = message,
            abhaId = abhaId,
            patientName = patientName,
            docId = docId,
            langCode = langCode,
            role = role,
            currentScreen = currentScreen,
            disease = disease?.takeIf { it.isNotBlank() && !it.equals("All Diseases", ignoreCase = true) },
        ),
    )

    suspend fun voiceCommand(req: VoiceCommandRequest): VoiceCommandResponse =
        send("POST", "/api/voice/command", req)

    suspend fun voiceGreeting(
        abhaId: String? = null,
        patientName: String? = null,
        langCode: String = "te",
        includeAudio: Boolean = true,
        role: String = "citizen",
        level: Int? = null,
        district: String? = null,
        block: String? = null,
        subCenter: String? = null,
        roleTitle: String? = null,
    ): VoiceGreetingResponse {
        val qs = buildList {
            if (!abhaId.isNullOrBlank()) add("abha_id=${enc(abhaId)}")
            if (!patientName.isNullOrBlank()) add("patient_name=${enc(patientName)}")
            add("lang_code=${enc(langCode)}")
            add("include_audio=$includeAudio")
            if (role.isNotBlank()) add("role=${enc(role)}")
            if (level != null) add("level=$level")
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!block.isNullOrBlank()) add("block=${enc(block)}")
            if (!subCenter.isNullOrBlank()) add("sub_center=${enc(subCenter)}")
            if (!roleTitle.isNullOrBlank()) add("role_title=${enc(roleTitle)}")
        }.joinToString("&")
        return get("/api/voice/greeting?$qs")
    }

    suspend fun voiceAudioCommand(
        audioBytes: ByteArray,
        fileName: String = "voice.wav",
        mime: String = "audio/wav",
        lang: String = "te",
        patientId: String? = null,
        patientName: String? = null,
        sessionId: String? = null,
        role: String = "citizen",
        level: Int? = null,
        district: String? = null,
        block: String? = null,
        subCenter: String? = null,
        roleTitle: String? = null,
        currentScreen: String = "home",
        historyJson: String? = null,
    ): VoiceCommandResponse {
        val mb = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("audio", fileName, audioBytes.toRequestBody(mime.toMediaTypeOrNull()))
            .addFormDataPart("lang", lang)
            .addFormDataPart("role", role)
            .addFormDataPart("current_screen", currentScreen)
        if (!patientId.isNullOrBlank()) {
            mb.addFormDataPart("patient_id", patientId)
            mb.addFormDataPart("abha_id", patientId)
        }
        if (!patientName.isNullOrBlank()) mb.addFormDataPart("patient_name", patientName)
        if (level != null) mb.addFormDataPart("level", level.toString())
        if (!district.isNullOrBlank()) mb.addFormDataPart("district", district)
        if (!block.isNullOrBlank()) mb.addFormDataPart("block", block)
        if (!subCenter.isNullOrBlank()) mb.addFormDataPart("sub_center", subCenter)
        if (!roleTitle.isNullOrBlank()) mb.addFormDataPart("role_title", roleTitle)
        if (!sessionId.isNullOrBlank()) mb.addFormDataPart("session_id", sessionId)
        if (!historyJson.isNullOrBlank()) mb.addFormDataPart("history", historyJson)
        val res = execute(Request.Builder().url(url("/api/voice/audio-command")).post(mb.build()).build())
        return json.decodeFromString(serializer<VoiceCommandResponse>(), res)
    }

    suspend fun voiceTts(text: String, lang: String = "en"): ByteArray? = withContext(Dispatchers.IO) {
        try {
            val rb = json.encodeToString(serializer<TtsRequest>(), TtsRequest(text, lang)).toRequestBody(jsonType)
            val req = Request.Builder().url(url("/api/voice/tts")).post(rb).build()
            client.newCall(req).execute().use { resp ->
                if (!resp.isSuccessful) return@withContext null
                val bytes = resp.body?.bytes()
                if (bytes != null && bytes.isNotEmpty()) bytes else null
            }
        } catch (_: Exception) {
            null
        }
    }

    // ---- Citizen Folder / Gallery Vault ----
    suspend fun vaultDocumentAnalysis(docId: Int): VaultAnalysisDetail =
        get("/api/vault/documents/$docId/analysis")
    suspend fun vaultDocuments(abhaId: String, folder: String? = null): VaultResponse {
        val qs = buildList {
            add("abha_id=${enc(abhaId)}")
            if (!folder.isNullOrBlank()) add("folder=${enc(folder)}")
        }.joinToString("&")
        return get("/api/vault/documents?$qs")
    }

    suspend fun uploadVaultDocument(
        abhaId: String,
        patientName: String,
        folder: String,
        title: String,
        notes: String,
        fileName: String,
        mime: String,
        bytes: ByteArray,
    ): VaultDocument {
        val body = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("abha_id", abhaId)
            .addFormDataPart("patient_name", patientName)
            .addFormDataPart("folder", folder)
            .addFormDataPart("title", title)
            .addFormDataPart("notes", notes)
            .addFormDataPart("file", fileName, bytes.toRequestBody(mime.toMediaTypeOrNull()))
            .build()
        val res = execute(Request.Builder().url(url("/api/vault/documents")).post(body).build())
        return json.decodeFromString(serializer<VaultDocument>(), res)
    }

    suspend fun deleteVaultDocument(docId: Int) {
        execute(Request.Builder().url(url("/api/vault/documents/$docId")).delete().build())
    }

    // ---- Environmental Danger / Cleanup Reports ----
    suspend fun hazards(district: String? = null, abhaId: String? = null, status: String? = null): List<HazardReport> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!abhaId.isNullOrBlank()) add("abha_id=${enc(abhaId)}")
            if (!status.isNullOrBlank()) add("status=${enc(status)}")
        }.joinToString("&")
        return get("/api/hazards" + if (qs.isNotEmpty()) "?$qs" else "")
    }

    suspend fun createHazard(
        reporterAbha: String,
        reporterName: String,
        reporterRole: String,
        hazardType: String,
        severity: String,
        description: String,
        district: String,
        block: String,
        village: String,
        addressHint: String,
        latitude: Double,
        longitude: Double,
        photoName: String?,
        photoMime: String?,
        photoBytes: ByteArray?,
    ): HazardReport {
        val mb = MultipartBody.Builder().setType(MultipartBody.FORM)
            .addFormDataPart("reporter_abha", reporterAbha)
            .addFormDataPart("reporter_name", reporterName)
            .addFormDataPart("reporter_role", reporterRole)
            .addFormDataPart("hazard_type", hazardType)
            .addFormDataPart("severity", severity)
            .addFormDataPart("description", description)
            .addFormDataPart("district", district)
            .addFormDataPart("block", block)
            .addFormDataPart("village", village)
            .addFormDataPart("address_hint", addressHint)
            .addFormDataPart("latitude", latitude.toString())
            .addFormDataPart("longitude", longitude.toString())
        if (photoName != null && photoBytes != null && photoBytes.isNotEmpty()) {
            mb.addFormDataPart(
                "photo",
                photoName,
                photoBytes.toRequestBody((photoMime ?: "image/jpeg").toMediaTypeOrNull()),
            )
        }
        val res = execute(Request.Builder().url(url("/api/hazards")).post(mb.build()).build())
        return json.decodeFromString(serializer<HazardReport>(), res)
    }

    suspend fun updateHazard(id: Int, update: HazardStatusUpdate): HazardReport =
        send("PATCH", "/api/hazards/$id", update)

    // ---- OTA App Update ----
    suspend fun checkAppUpdate(): AppUpdateInfo = get("/api/app-update")

    suspend fun downloadFile(pathOrUrl: String, dest: File, onProgress: (Float) -> Unit) = withContext(Dispatchers.IO) {
        val fullUrl = if (pathOrUrl.startsWith("http", ignoreCase = true)) pathOrUrl else url(pathOrUrl)
        val req = Request.Builder().url(fullUrl).get().build()
        val resp = try {
            client.newCall(req).execute()
        } catch (e: IOException) {
            throw ApiException("Download failed: check your internet connection.")
        }
        resp.use { r ->
            if (!r.isSuccessful) throw ApiException("Download failed (HTTP ${r.code})")
            val body = r.body ?: throw ApiException("Empty response body")
            val total = body.contentLength()
            dest.parentFile?.mkdirs()
            body.byteStream().use { input ->
                dest.outputStream().use { output ->
                    val buf = ByteArray(16 * 1024)
                    var readTotal = 0L
                    while (true) {
                        val n = input.read(buf)
                        if (n <= 0) break
                        output.write(buf, 0, n)
                        readTotal += n
                        if (total > 0) onProgress((readTotal.toFloat() / total.toFloat()).coerceIn(0f, 1f))
                    }
                    onProgress(1f)
                }
            }
        }
    }
}
