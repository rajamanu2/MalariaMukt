package com.ncvbdc.malariamukt

import com.ncvbdc.malariamukt.data.Api
import com.ncvbdc.malariamukt.data.CdssPreviewRequest
import com.ncvbdc.malariamukt.data.LoginRequest
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * Exercises the real app networking + JSON parsing layer against the LIVE backend.
 * Read-only / non-persistent calls only, so production data is never modified.
 * Run: gradlew :app:testDebugUnitTest
 */
class LiveApiTest {
    private val district = "Alluri Sitharama Raju"

    init { Api.baseUrl = Api.DEFAULT_URL }

    @Test fun defaultUrlIsHttpsProduction() {
        assertEquals("https://malaria.mapasoftec.com", Api.DEFAULT_URL)
    }

    @Test fun health() = runBlocking {
        assertTrue(Api.health().contains("ok"))
    }

    @Test fun rolesAndLoginForEveryRole() = runBlocking {
        val roles = Api.roles()
        assertEquals(11, roles.size)
        roles.forEach { r ->
            val otp = Api.sendOtp(r.role, r.demoId)
            val s = Api.login(LoginRequest(r.role, r.demoId, otp.sandboxOtp))
            assertEquals(r.role, s.role)
            assertTrue(s.token.isNotBlank())
            println("login ${r.role} (L${s.level}) -> ${s.userName} scope=${s.scopeDistrict}")
        }
    }

    @Test fun dashboardData() = runBlocking {
        val summary = Api.ihipSummary(district)
        val cases = Api.cases(district)
        val foci = Api.gisFoci(district)
        val stock = Api.stock(district)
        println("summary=$summary")
        println("cases=${cases.size} pins=${foci.pins.size} alerts=${foci.rrtAlerts.size} stock=${stock.size}")
        assertTrue(cases.isNotEmpty())
        assertEquals(summary.m1FeverCasesTotal, cases.size)
        assertTrue(cases.all { it.caseUid.isNotBlank() && it.patientName.isNotBlank() })
    }

    @Test fun nationalScope() = runBlocking {
        val all = Api.cases(null)
        val s = Api.ihipSummary(null)
        println("national cases=${all.size} tpr=${s.m4Consolidated.testPositivityRatePct}")
        assertTrue(all.size >= Api.cases(district).size)
    }

    @Test fun dossierForEveryCase() = runBlocking {
        Api.cases(null).forEach { c ->
            val d = Api.dossier(c.id)
            assertEquals(c.id, d.case.id)
            assertTrue(d.response137 != null)
            val r137 = Api.caseResponse137(c.id)
            assertEquals(c.id, r137.caseId)
            println("${c.caseUid}: care=${d.carePlan.size} reports=${d.reports.size} weekly=${d.weeklyReports.size} visits=${d.schedules.size} logs=${d.integrationLogs.size} sla=${r137.overallSlaStatus}")
        }
    }

    @Test fun citizenRecords() = runBlocking {
        val mine = Api.cases(abhaId = "91-2814-6620-1104")
        assertTrue(mine.isNotEmpty())
        assertTrue(mine.all { it.abhaId == "91-2814-6620-1104" })
    }

    @Test fun cdssAndLogs() = runBlocking {
        val rec = Api.cdssPreview(CdssPreviewRequest(26.0, 55.0, false, 0, true, false, "Andhra Pradesh", "P. vivax"))
        println("cdss=$rec")
        assertTrue(rec.regimenName.isNotBlank())
        assertTrue(rec.primaquineBlocked) // G6PD deficient must block PQ
        println("logs=${Api.integrationLogs().size}")
    }

    @Test fun assistant() = runBlocking {
        val r = Api.chat("What is the treatment for P. falciparum?")
        println("answer chars=${r.answer.length} sources=${r.sources.size} stats=${r.liveStats}")
        assertTrue(r.answer.isNotBlank())
    }

    @Test fun citizenVaultAndPatientRag() = runBlocking {
        val v = Api.vaultDocuments("91-2814-6620-1104")
        println("vault path=${v.folderPath} docs=${v.documents.size}")
        assertTrue(v.documents.isNotEmpty())
        val r = Api.chat(
            message = "Summarize my uploaded reports and treatment",
            abhaId = "91-2814-6620-1104",
            patientName = "Killo Raju",
        )
        println("patient rag answer=${r.answer.take(160)}")
        assertTrue(r.answer.isNotBlank() && (r.answer.contains("91-2814-6620-1104") || r.answer.contains("Killo Raju", ignoreCase = true) || r.sources.isNotEmpty()))
    }

    @Test fun hazardReports() = runBlocking {
        val h = Api.hazards(district = district)
        println("hazards=${h.size}")
        assertTrue(h.isNotEmpty())
    }

    @Test fun appUpdateManifest() = runBlocking {
        val u = Api.checkAppUpdate()
        println("ota=${u.versionCode} ${u.versionName} ${u.apkUrl}")
        assertTrue(u.versionCode >= 1)
    }

    @Test fun friendlyErrors() = runBlocking {
        val msg = runCatching { Api.login(LoginRequest("anm", "X", "000000")) }.exceptionOrNull()?.message
        println("bad otp -> $msg")
        assertTrue(msg!!.contains("OTP"))
    }

    @Test fun asrInspectionsCalendarAnalyticsAndVectorControl() = runBlocking {
        val insps = Api.inspections(district = district)
        assertTrue(insps.isNotEmpty())
        assertTrue(insps.all { it.scoreOutOf9 in 0..9 })

        val cal = Api.workCalendar(role = "asha", district = district)
        assertTrue(cal.tasks.isNotEmpty())

        val ranking = Api.phcRanking(district)
        assertTrue(ranking.phcs.isNotEmpty())
        assertTrue(ranking.phcs.all { it.timeliness137Pct >= 0.0 })

        val kpis = Api.staffKpis(district = district)
        assertEquals(10, kpis.roles.size)
        assertTrue(kpis.roles.all { it.sla137Pct >= 0.0 })

        val vc = Api.vectorControlFormats(district = district)
        assertEquals(6, vc.formatsMeta.size)
        assertTrue(vc.records.isNotEmpty())
    }
}
