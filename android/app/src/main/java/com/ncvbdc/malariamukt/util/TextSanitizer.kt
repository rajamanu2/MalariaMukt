package com.ncvbdc.malariamukt.util

object TextSanitizer {
    private val kbTagRegex = Regex("""\s*\[KB:\s*[^\]]+\]""")
    private val refTagRegex = Regex("""\s*\(Ref:\s*[^)]+\)""")
    private val inlinePathRegex = Regex("""\s*\(`(?:malaria_report_kb|knowledge_base|context|patient)/[^`]+`\)""")
    private val multiSpaceRegex = Regex("""[ \t]{2,}""")

    private val acronyms = setOf(
        "RDT", "ICMR", "NCVBDC", "IHIP", "ABDM", "G6PD", "CBC",
        "LLIN", "IRS", "ACT", "PQ", "WHO", "ASHA", "ANM", "PHC", "HB", "OCR",
    )

    fun cleanUserText(raw: String): String {
        if (raw.isBlank()) return ""
        return raw
            .replace(kbTagRegex, "")
            .replace(refTagRegex, "")
            .replace(inlinePathRegex, "")
            .replace(multiSpaceRegex, " ")
            .trim()
    }

    fun friendlySourceTitle(folder: String, file: String, section: String = ""): String {
        if (folder.startsWith("patient/")) {
            return section.ifBlank { "Your Health Record" }
        }
        val base = file
            .substringAfterLast('/')
            .substringBeforeLast('.')
            .replace(Regex("""^\d+[_-]+"""), "")
            .replace('_', ' ')
            .replace('-', ' ')
            .trim()
        if (base.isBlank()) {
            return section.ifBlank { "Malaria Health Guide" }
        }
        return base.split(Regex("""\s+""")).joinToString(" ") { word ->
            val upper = word.uppercase()
            if (upper in acronyms) upper
            else word.lowercase().replaceFirstChar { it.uppercase() }
        }
    }
}
