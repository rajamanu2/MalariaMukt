package com.ncvbdc.malariamukt

import com.ncvbdc.malariamukt.util.TextSanitizer
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class TextSanitizerTest {
    @Test
    fun cleanUserTextStripsInternalKbTags() {
        val raw = "Malaria test result: NEGATIVE. [KB: malaria_report_kb/01_rdt.md] (Ref: malaria_report_kb/06_non_medical.md)"
        val cleaned = TextSanitizer.cleanUserText(raw)
        assertTrue(cleaned.contains("NEGATIVE"))
        assertFalse(cleaned.contains("malaria_report_kb"))
        assertFalse(cleaned.contains("[KB:"))
        assertFalse(cleaned.contains("(Ref:"))
    }

    @Test
    fun friendlySourceTitleFormatsCleanly() {
        assertEquals("Your Health Record", TextSanitizer.friendlySourceTitle("patient/91-2814-6620-1104", "case.txt", ""))
        assertEquals("RDT Interpretation", TextSanitizer.friendlySourceTitle("malaria_report_kb", "01_rdt_interpretation.md"))
        assertEquals("ICMR Drug Policy", TextSanitizer.friendlySourceTitle("knowledge_base", "02_icmr_drug_policy.md"))
    }
}
