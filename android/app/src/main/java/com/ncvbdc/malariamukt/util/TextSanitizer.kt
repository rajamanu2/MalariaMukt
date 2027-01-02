package com.ncvbdc.malariamukt.util

object TextSanitizer {
    private val kbTagRegex = Regex("""\s*\[KB:\s*[^\]]+\]""")
    private val refTagRegex = Regex("""\s*\(Ref:\s*[^)]+\)""")
    private val inlinePathRegex = Regex("""\s*\(`(?:malaria_report_kb|knowledge_base|context|patient)/[^`]+`\)""")
    private val markdownHeadingRegex = Regex("""(?m)^\s*#{1,6}\s*""")
    private val inlineHeadingRegex = Regex("""#{2,6}\s*""")
    private val boldMarkdownRegex = Regex("""\*{2,}""")
    private val backtickRegex = Regex("""`+""")
    private val imgFilenameRegex = Regex("""\bIMG_[A-Za-z0-9_-]+(?:\.[A-Za-z0-9]+)?\b""", RegexOption.IGNORE_CASE)
    private val uuidRegex = Regex("""\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b""")
    private val corruptedQuestionRegex = Regex("""\?{4,}""")
    private val multiSpaceRegex = Regex("""[ \t]{2,}""")

    private const val CORRUPTED_FALLBACK =
        "I have reviewed your health record. Please tap a quick question below or ask me about your symptoms or reports."

    private val acronyms = setOf(
        "RDT", "ICMR", "NCVBDC", "IHIP", "ABDM", "G6PD", "CBC",
        "LLIN", "IRS", "ACT", "PQ", "WHO", "ASHA", "ANM", "PHC", "HB", "OCR",
    )

    fun cleanUserText(raw: String): String {
        if (raw.isBlank()) return ""
        val cleaned = raw
            .replace(kbTagRegex, "")
            .replace(refTagRegex, "")
            .replace(inlinePathRegex, "")
            .replace(markdownHeadingRegex, "")
            .replace(inlineHeadingRegex, "")
            .replace(boldMarkdownRegex, "")
            .replace(backtickRegex, "")
            .replace(imgFilenameRegex, "")
            .replace(uuidRegex, "")
            .replace(multiSpaceRegex, " ")
            .trim()
        if (corruptedQuestionRegex.containsMatchIn(cleaned)) {
            return CORRUPTED_FALLBACK
        }
        return cleaned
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
