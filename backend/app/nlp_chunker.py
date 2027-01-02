"""Sentence- and Markdown-table-safe sliding-window chunker + multilingual clinical NLP normalizer."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has",
    "he", "in", "is", "it", "its", "of", "on", "or", "that", "the", "to",
    "was", "were", "will", "with", "what", "how", "when", "where", "who",
    "which", "can", "do", "does", "about", "this", "these", "those", "tell",
    "me", "please", "give", "show", "i", "we", "you", "your", "my",
}

# Multilingual (English + Telugu + Hindi) & clinical synonym map -> canonical token(s)
CLINICAL_SYNONYMS: dict[str, tuple[str, ...]] = {
    # Fever / chills / rigors
    "జ్వరం": ("fever", "symptom_fever"),
    "jvaram": ("fever", "symptom_fever"),
    "బుఖార్": ("fever", "symptom_fever"),
    "बुखार": ("fever", "symptom_fever"),
    "bukhar": ("fever", "symptom_fever"),
    "fever": ("fever", "symptom_fever"),
    "pyrexia": ("fever", "symptom_fever"),
    "chills": ("fever", "chills", "symptom_fever"),
    "rigors": ("fever", "chills", "symptom_fever"),
    "చలి": ("fever", "chills", "symptom_fever"),
    "వణుకు": ("fever", "chills", "symptom_fever"),
    "ठंड": ("fever", "chills", "symptom_fever"),
    "कंपकंपी": ("fever", "chills", "symptom_fever"),
    "thand": ("fever", "chills", "symptom_fever"),
    "vanuku": ("fever", "chills", "symptom_fever"),
    # Species
    "pf": ("falciparum", "plasmodium_falciparum"),
    "p.f": ("falciparum", "plasmodium_falciparum"),
    "falciparum": ("falciparum", "plasmodium_falciparum"),
    "ఫాల్సిపారమ్": ("falciparum", "plasmodium_falciparum"),
    "pv": ("vivax", "plasmodium_vivax"),
    "p.v": ("vivax", "plasmodium_vivax"),
    "vivax": ("vivax", "plasmodium_vivax"),
    "వైవాక్స్": ("vivax", "plasmodium_vivax"),
    # Standards & registries
    "hl7": ("hl7", "fhir", "fhir_r4"),
    "hr7": ("hl7", "fhir", "fhir_r4"),
    "fhir": ("hl7", "fhir", "fhir_r4"),
    "hpr": ("hpr", "practitioner", "abdm"),
    "abdm": ("abdm", "hie_cm", "abha"),
    "hie": ("abdm", "hie_cm"),
    "abha": ("abha", "abdm"),
    "ihip": ("ihip", "ncvbdc"),
    "loinc": ("loinc", "fhir"),
    "snomed": ("snomed", "fhir"),
    "icd10": ("icd10", "fhir"),
    # Biomarkers & safety
    "g6pd": ("g6pd", "primaquine_safety"),
    "hb": ("hb", "hemoglobin"),
    "hemoglobin": ("hb", "hemoglobin"),
    "haemoglobin": ("hb", "hemoglobin"),
    "plt": ("plt", "platelets"),
    "platelet": ("plt", "platelets"),
    "platelets": ("plt", "platelets"),
    "bilirubin": ("bilirubin", "jaundice"),
    "creatinine": ("creatinine", "kidney"),
    "కామెర్లు": ("bilirubin", "jaundice"),
    "పీలియా": ("bilirubin", "jaundice"),
    "पीलिया": ("bilirubin", "jaundice"),
    # Drugs & regimens
    "artesunate": ("artesunate", "act"),
    "artemether": ("artemether", "act"),
    "lumefantrine": ("lumefantrine", "act"),
    "act": ("act", "artesunate"),
    "assp": ("act", "artesunate", "sp"),
    "chloroquine": ("chloroquine", "cq"),
    "cq": ("chloroquine", "cq"),
    "primaquine": ("primaquine", "pq"),
    "pq": ("primaquine", "pq"),
    "quinine": ("quinine", "pregnancy_malaria"),
    # Diagnostics & vector control
    "rdt": ("rdt", "rapid_diagnostic"),
    "microscopy": ("microscopy", "blood_smear"),
    "smear": ("microscopy", "blood_smear"),
    "llin": ("llin", "vector_control"),
    "irs": ("irs", "vector_control"),
    "icmr": ("icmr", "ncvbdc"),
    "nimr": ("icmr", "nimr"),
    "dpdp": ("dpdp", "privacy_consent"),
}

CANONICAL_ENTITY_KEYS = {
    "plasmodium_falciparum",
    "plasmodium_vivax",
    "symptom_fever",
    "fhir_r4",
    "hpr",
    "abdm",
    "ihip",
    "g6pd",
    "hemoglobin",
    "platelets",
    "bilirubin",
    "creatinine",
    "artesunate",
    "chloroquine",
    "primaquine",
    "quinine",
    "rdt",
    "microscopy",
    "vector_control",
    "icmr",
    "dpdp",
    "pregnancy_malaria",
}

PHRASE_REPLACEMENTS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bp\.?\s*falciparum\b", re.IGNORECASE), " falciparum "),
    (re.compile(r"\bp\.?\s*vivax\b", re.IGNORECASE), " vivax "),
    (re.compile(r"\bh[lr]7\s*fhir\b", re.IGNORECASE), " hl7 fhir "),
    (re.compile(r"\bhie[- ]?cm\b", re.IGNORECASE), " abdm hie "),
    (re.compile(r"\bicd[- ]?10\b", re.IGNORECASE), " icd10 "),
    (re.compile(r"\bas[- ]?sp\b", re.IGNORECASE), " assp artesunate "),
    (re.compile(r"\bact[- ]?al\b", re.IGNORECASE), " act artemether lumefantrine "),
    (re.compile(r"మలేరియా", re.IGNORECASE), " malaria "),
    (re.compile(r"मलेरिया", re.IGNORECASE), " malaria "),
    (re.compile(r"దగ్గు|జ్వరం|చలి", re.IGNORECASE), lambda m: f" {m.group(0)} "),
]


@dataclass
class SemanticChunk:
    chunk_id: str
    folder: str
    file: str
    section: str
    doc_title: str
    chunk_index: int
    text: str
    tokens: list[str] = field(default_factory=list)
    entities: set[str] = field(default_factory=set)


def normalize_clinical_text(text: str) -> str:
    """Normalize multilingual (EN/TE/HI) clinical abbreviations and phrases."""
    out = text or ""
    for pat, repl in PHRASE_REPLACEMENTS:
        out = pat.sub(repl, out)
    return out


def _stem_token(word: str) -> str:
    """Lightweight suffix normalization for English clinical/portal terms."""
    if not word.isascii():
        return word
    if word.endswith("tion") and len(word) > 6:
        return word[:-3]
    if word.endswith("ment") and len(word) > 6:
        return word[:-4]
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("ed") and len(word) > 4:
        return word[:-2]
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        return word[:-1]
    return word


def tokenize_clinical(text: str) -> list[str]:
    """Tokenize text with multilingual clinical synonym expansion."""
    normalized = normalize_clinical_text(text).lower()
    # Match ASCII words/numbers as well as Telugu (\u0C00-\u0C7F) and Devanagari (\u0900-\u097F) tokens
    raw_tokens = re.findall(r"[a-z0-9]+|[\u0c00-\u0c7f]+|[\u0900-\u097f]+", normalized)
    tokens: list[str] = []
    for tok in raw_tokens:
        if tok in STOPWORDS or (tok.isascii() and len(tok) <= 1):
            continue
        stemmed = _stem_token(tok)
        tokens.append(stemmed)
        for alias in (tok, stemmed):
            if alias in CLINICAL_SYNONYMS:
                for canonical in CLINICAL_SYNONYMS[alias]:
                    if canonical not in tokens[-3:]:
                        tokens.append(canonical)
    return tokens


def extract_clinical_entities(text: str) -> set[str]:
    """Extract canonical clinical entity tags from text for graph wiring."""
    tokens = tokenize_clinical(text)
    entities = {t for t in tokens if t in CANONICAL_ENTITY_KEYS}
    # Also check raw synonym keys that map to canonical entities
    for t in tokens:
        if t in CLINICAL_SYNONYMS:
            for c in CLINICAL_SYNONYMS[t]:
                if c in CANONICAL_ENTITY_KEYS:
                    entities.add(c)
    return entities


def _split_blocks(body: str) -> list[tuple[bool, list[str]]]:
    """Group body lines into prose blocks and contiguous Markdown table blocks."""
    blocks: list[tuple[bool, list[str]]] = []
    cur_lines: list[str] = []
    cur_is_table: bool | None = None

    for line in body.splitlines():
        stripped = line.strip()
        is_table_line = stripped.startswith("|") and "|" in stripped[1:]
        if not stripped:
            if cur_lines:
                blocks.append((bool(cur_is_table), cur_lines))
                cur_lines = []
                cur_is_table = None
            continue
        if cur_is_table is None:
            cur_is_table = is_table_line
            cur_lines.append(line)
        elif cur_is_table == is_table_line:
            cur_lines.append(line)
        else:
            blocks.append((cur_is_table, cur_lines))
            cur_is_table = is_table_line
            cur_lines = [line]
    if cur_lines:
        blocks.append((bool(cur_is_table), cur_lines))
    return blocks


def _split_sentences(text: str) -> list[str]:
    """Split prose into sentences without breaking decimal numbers or abbreviations."""
    parts = re.split(r"(?<=[.!?।])\s+(?=[A-Z0-9\u0c00-\u0c7f\u0900-\u097f\-*#`])", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _chunk_prose_sliding_window(
    text: str,
    target_min: int = 480,
    target_max: int = 650,
    overlap_chars: int = 100,
) -> list[str]:
    """Sentence-safe sliding-window chunker targeting 480-650 chars with ~100-char overlap."""
    text = text.strip()
    if not text:
        return []
    if len(text) <= target_max:
        return [text]

    sentences = _split_sentences(text)
    if len(sentences) <= 1:
        # Fallback: word-boundary sliding window
        chunks: list[str] = []
        start = 0
        while start < len(text):
            end = min(len(text), start + target_max)
            if end < len(text):
                ws = text.rfind(" ", start + target_min, end)
                if ws > start:
                    end = ws
            chunks.append(text[start:end].strip())
            if end >= len(text):
                break
            start = max(start + 1, end - overlap_chars)
        return chunks

    chunks = []
    cur: list[str] = []
    cur_len = 0

    for sent in sentences:
        sent_len = len(sent)
        if cur and cur_len + 1 + sent_len > target_max:
            chunks.append(" ".join(cur).strip())
            # Build overlap tail up to overlap_chars
            overlap_buf: list[str] = []
            ov_len = 0
            for prev_s in reversed(cur):
                if ov_len + len(prev_s) + 1 <= overlap_chars or not overlap_buf:
                    overlap_buf.insert(0, prev_s)
                    ov_len += len(prev_s) + 1
                    if ov_len >= overlap_chars:
                        break
                else:
                    break
            cur = overlap_buf + [sent]
            cur_len = sum(len(s) for s in cur) + max(0, len(cur) - 1)
        else:
            cur.append(sent)
            cur_len += sent_len + (1 if len(cur) > 1 else 0)

    if cur:
        tail = " ".join(cur).strip()
        if chunks and len(tail) < 120 and len(chunks[-1]) + 1 + len(tail) <= target_max + 80:
            chunks[-1] = f"{chunks[-1]} {tail}".strip()
        else:
            chunks.append(tail)
    return chunks


def _chunk_table_safe(lines: list[str], target_max: int = 650) -> list[str]:
    """Keep Markdown tables intact or split cleanly at row boundaries preserving header."""
    full = "\n".join(lines).strip()
    if len(full) <= target_max:
        return [full]

    has_sep = len(lines) >= 2 and re.match(r"^\|\s*[-:]+", lines[1].strip())
    header = lines[:2] if has_sep else lines[:1]
    rows = lines[len(header):]
    if not rows:
        return [full]

    chunks: list[str] = []
    cur_rows: list[str] = list(header)
    cur_len = sum(len(r) + 1 for r in cur_rows)

    for row in rows:
        if len(cur_rows) > len(header) and cur_len + len(row) + 1 > target_max:
            chunks.append("\n".join(cur_rows).strip())
            cur_rows = list(header) + [row]
            cur_len = sum(len(r) + 1 for r in cur_rows)
        else:
            cur_rows.append(row)
            cur_len += len(row) + 1

    if len(cur_rows) > len(header):
        chunks.append("\n".join(cur_rows).strip())
    return chunks


def chunk_markdown_document(
    folder: str,
    rel_file: str,
    raw_text: str,
    target_min: int = 480,
    target_max: int = 650,
    overlap_chars: int = 100,
) -> list[SemanticChunk]:
    """Split a Markdown/text document into sentence- and table-safe SemanticChunks."""
    chunks: list[SemanticChunk] = []
    doc_title = ""
    current_section = "Overview"
    buffer: list[str] = []
    idx_counter = 0

    def flush() -> None:
        nonlocal idx_counter
        body = "\n".join(buffer).strip()
        if not body:
            return
        blocks = _split_blocks(body)
        section_pieces: list[str] = []
        pending_prose: list[str] = []

        def flush_prose() -> None:
            if not pending_prose:
                return
            prose_text = "\n\n".join(pending_prose).strip()
            pending_prose.clear()
            section_pieces.extend(
                _chunk_prose_sliding_window(
                    prose_text,
                    target_min=target_min,
                    target_max=target_max,
                    overlap_chars=overlap_chars,
                )
            )

        for is_table, lines in blocks:
            if is_table:
                flush_prose()
                section_pieces.extend(_chunk_table_safe(lines, target_max=target_max))
            else:
                pending_prose.append("\n".join(lines).strip())
        flush_prose()

        # Merge tiny consecutive prose pieces if safe
        merged_pieces: list[str] = []
        for piece in section_pieces:
            if (
                merged_pieces
                and not piece.lstrip().startswith("|")
                and not merged_pieces[-1].lstrip().startswith("|")
                and len(merged_pieces[-1]) < target_min
                and len(merged_pieces[-1]) + 2 + len(piece) <= target_max
            ):
                merged_pieces[-1] = f"{merged_pieces[-1]}\n\n{piece}".strip()
            else:
                merged_pieces.append(piece)

        prefix = f"{rel_file} {doc_title} {current_section}".strip()
        for piece in merged_pieces:
            chunk_id = f"{folder}/{rel_file}#{idx_counter}"
            idx_counter += 1
            combined_for_tokens = f"{prefix} {piece}"
            chunks.append(
                SemanticChunk(
                    chunk_id=chunk_id,
                    folder=folder,
                    file=rel_file,
                    section=current_section,
                    doc_title=doc_title or rel_file,
                    chunk_index=idx_counter - 1,
                    text=piece,
                    tokens=tokenize_clinical(combined_for_tokens),
                    entities=extract_clinical_entities(combined_for_tokens),
                )
            )

    for line in raw_text.splitlines():
        heading = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
        if heading:
            flush()
            buffer.clear()
            level = len(heading.group(1))
            title_text = heading.group(2).strip()
            if level == 1 and not doc_title:
                doc_title = title_text
            current_section = title_text
        else:
            buffer.append(line)
    flush()
    return chunks
