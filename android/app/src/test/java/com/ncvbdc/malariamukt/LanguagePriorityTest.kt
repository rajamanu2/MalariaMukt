package com.ncvbdc.malariamukt

import com.ncvbdc.malariamukt.i18n.LanguageCatalog
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class LanguagePriorityTest {
    @Test
    fun catalogHasAll23LanguagesWithTeluguFirstByDefault() {
        assertEquals(23, LanguageCatalog.all.size)
        assertEquals("te", LanguageCatalog.all.first().code)
        val defaultOrdered = LanguageCatalog.orderedLanguages("te")
        assertEquals("te", defaultOrdered.first().code)
        assertEquals("en", defaultOrdered[1].code)
        assertEquals("hi", defaultOrdered[2].code)
    }

    @Test
    fun govIdPlacesMatchingRegionalLanguageAtFirstPriority() {
        val cases = listOf(
            "HPR-AP-ASR-ANM-104" to "te",
            "91-2814-6620-1104" to "te",
            "HPR-TN-CHN-MO-012" to "ta",
            "HPR-KA-BLR-01" to "kn",
            "HPR-KL-TVM-02" to "ml",
            "NIC-MH-GAD-01" to "mr",
            "NIC-OD-KRP-05" to "or",
            "HPR-WB-KOL-03" to "bn",
            "NIC-GJ-AMD-01" to "gu",
            "HPR-PB-ASR-09" to "pa",
            "HPR-AS-GHY-04" to "as",
            "NIC-UP-LKO-01" to "hi",
            "NIC-GA-PNJ-01" to "kok",
            "HPR-MN-IMP-01" to "mni",
            "HPR-JK-SGR-01" to "ks",
            "HPR-SK-GTK-01" to "ne",
        )
        for ((govId, expectedCode) in cases) {
            val (detected, reason) = LanguageCatalog.detectPriorityLanguage(govId)
            assertEquals("Failed for $govId", expectedCode, detected)
            assertTrue("Missing reason for $govId", reason.isNotBlank())
            val ordered = LanguageCatalog.orderedLanguages(detected)
            assertEquals("1st priority mismatch for $govId", expectedCode, ordered.first().code)
            assertEquals(23, ordered.size)
        }
    }

    @Test
    fun stringsExistForAll23Languages() {
        LanguageCatalog.all.forEach { lang ->
            val s = LanguageCatalog.stringsFor(lang.code)
            assertTrue(s.appTitle.isNotBlank())
            assertTrue(s.signIn.isNotBlank())
            assertTrue(s.tabHome.isNotBlank())
        }
    }
}
