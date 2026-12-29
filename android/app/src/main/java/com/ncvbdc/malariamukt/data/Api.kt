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
    /** Live production backend (Hostinger KVM2). Reachable over any internet connection (mobile data or Wi-Fi). */
    const val DEFAULT_URL = "http://189.31.80.224:8090"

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
    suspend fun cases(district: String? = null, abhaId: String? = null): List<MalariaCase> {
        val qs = buildList {
            if (!district.isNullOrBlank()) add("district=${enc(district)}")
            if (!abhaId.isNullOrBlank()) add("abha_id=${enc(abhaId)}")
        }.joinToString("&")
        return get("/api/cases" + if (qs.isNotEmpty()) "?$qs" else "")
    }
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

    // ---- Surveillance ----
    suspend fun integrationLogs(): List<IntegrationLog> = get("/api/ihip/integration-logs")
    suspend fun ihipSummary(district: String?): IhipSummary = get("/api/ihip/summary" + districtQs(district))
    suspend fun gisFoci(district: String?): GisFoci = get("/api/gis/foci" + districtQs(district))
    suspend fun dispatchRrt(alertId: Int, team: String, status: String): RrtAlert =
        send("PATCH", "/api/gis/rrt/$alertId", RrtDispatch(team, status))
    suspend fun stock(district: String?): List<StockItem> = get("/api/inventory" + districtQs(district))
    suspend fun updateStock(id: Int, qty: Int, irs: Double?): StockItem =
        send("PATCH", "/api/inventory/$id", StockUpdate(qty, irs))

    // ---- Assistant ----
    suspend fun chat(message: String, abhaId: String? = null, patientName: String? = null): ChatResponse =
        send("POST", "/api/chat", ChatRequest(message = message, abhaId = abhaId, patientName = patientName))

    // ---- Citizen Folder / Gallery Vault ----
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
