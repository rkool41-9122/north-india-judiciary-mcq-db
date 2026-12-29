# Judiciary Question Bank — JSON Database Schema

Designed for seamless import into **Firestore**, **PostgreSQL / Supabase**, **MongoDB**, **SQLite**, or client-side **JSON** stores in North Indian Hindi-speaking state judiciary prep apps:
- Uttar Pradesh (`UP_PCS_J`)
- Bihar (`BJS`)
- Madhya Pradesh (`MPCJ`)
- Rajasthan (`RJS`)
- Delhi (`DJS` / `DHJS`)
- Haryana (`HJS`)
- Jharkhand (`JJS`)
- Uttarakhand (`UK_PCS_J`)
- Chhattisgarh (`CG_PCS_J`)
- Himachal Pradesh (`HPJS`)

## Directory Layout

```text
judiciary_db/
├── data/
│   ├── manifest.json                   # Exact counts, checksums, sources, subjects
│   ├── all_questions.json              # Combined array (15,000+ MCQs)
│   ├── all_questions.jsonl             # Streaming JSONL format (ideal for DB bulk import)
│   ├── subjects/
│   │   ├── constitution.json           # Constitution of India
│   │   ├── ipc_bns.json                # IPC 1860 & BNS 2023 (+ mappings)
│   │   ├── crpc_bnss.json              # CrPC 1973 & BNSS 2023 (+ mappings)
│   │   ├── iea_bsa.json                # IEA 1872 & BSA 2023 (+ mappings)
│   │   ├── cpc.json                    # Code of Civil Procedure, 1908
│   │   ├── contract_commercial.json    # Contract, Sale of Goods, Partnership, NIA
│   │   ├── property_relief_limitation.json # TPA, Specific Relief, Limitation, Registration, Easements
│   │   ├── family_personal_law.json    # HMA, HSA, HAMA, SMA, ISA, Muslim Women Acts, Guardians, Family Courts
│   │   ├── minor_criminal_acts.json    # POCSO, DV, Dowry, JJ, SC/ST, Arms, NDPS, PC, Contempt, Advocates, LSA
│   │   └── adr_commercial_courts.json  # Arbitration, Commercial Courts, Consumer, Stamp, HR, RTI, IT, PCR
│   └── mappings/
│       └── criminal_law_crosswalk.json # Structured IPC<->BNS, CrPC<->BNSS, IEA<->BSA table
├── scripts/
│   ├── download_sources.py             # Fetches open-licensed bare acts & mappings
│   ├── build_database.py               # Builds & deduplicates 15,000+ bilingual MCQs
│   ├── validate_database.py            # Verifies counts, uniqueness, schema, answer integrity
│   └── merge_hf_pyqs.py                # Merges gated Hugging Face PYQs once HF_TOKEN is set
├── SCHEMA.md
└── README.md
```

## Question Object Schema

| Field | Type | Description |
|---|---|---|
| `id` | `string` | Globally unique stable ID (e.g., `ipc_bns-00001`, `djs-00123`, `bbl_hi-00456`) |
| `subject` | `string` | Canonical subject slug (matches filename under `data/subjects/`) |
| `subject_name_en` | `string` | Human-readable subject name in English |
| `subject_name_hi` | `string` | Human-readable subject name in Hindi |
| `act_code` | `string` | Short Act code (`COI`, `IPC`, `BNS`, `CrPC`, `BNSS`, `IEA`, `BSA`, `CPC`, `ICA`, `TPA`, etc.) |
| `act_name_en` | `string` | Full Act name in English |
| `act_name_hi` | `string` | Official Act name in Hindi |
| `era` | `string` | One of: `"old"` (IPC/CrPC/IEA), `"new"` (BNS/BNSS/BSA), `"mapping"` (old↔new), `"current"` (all continuing Acts/Constitution) |
| `equivalent_ref` | `string \| null` | Corresponding old/new section when applicable (e.g., `"IPC 1860, Section 302"`) |
| `section_or_article` | `string \| null` | Exact statutory citation (e.g., `"Section 103"`, `"Article 21"`) |
| `chapter_or_part` | `string \| null` | Chapter or Part heading |
| `question_type` | `string` | e.g., `section_to_title`, `title_to_section`, `old_to_new_mapping`, `new_to_old_mapping`, `mapping_status`, `chapter_identification`, `cloze_period_or_amount`, `cloze_penalty`, `provision_recognition`, `definition_clause`, `legal_qa_recall`, `article_to_title`, `title_to_article`, `part_identification`, `schedule_identification`, `pyq_mcq` |
| `question_en` | `string \| null` | Question text in English |
| `question_hi` | `string \| null` | Question text in Hindi |
| `options_en` | `string[4] \| null` | Four distinct answer choices in English |
| `options_hi` | `string[4] \| null` | Four distinct answer choices in Hindi |
| `correct_index` | `int` | 0-based index (`0`, `1`, `2`, or `3`) |
| `correct_answer_label` | `string` | `"A"`, `"B"`, `"C"`, or `"D"` |
| `explanation_en` | `string` | Grounded statutory explanation with citation |
| `explanation_hi` | `string` | Grounded Hindi explanation with official Act name & citation |
| `difficulty` | `string` | `"easy"`, `"medium"`, or `"hard"` |
| `states` | `string[]` | Relevant North Indian Hindi-speaking state codes |
| `exam_tags` | `string[]` | Relevant exam tags (`UP_PCS_J`, `BJS`, `MPCJ`, `RJS`, `DJS`, `HJS`, `JJS`, `UK_PCS_J`, `CG_PCS_J`, `HPJS`) |
| `is_pyq` | `boolean` | `true` **only** for verified previous-year exam questions; `false` for statute-grounded practice MCQs |
| `source_type` | `string` | `"pyq"` or `"practice"` |
| `exam_name` | `string \| null` | Official exam name for PYQs (e.g., `"DJS Prelims"`), `null` for practice questions |
| `exam_year` | `int \| null` | Year of exam for PYQs, `null` for practice questions |
| `source` | `string` | Attribution string & license |
| `hi_translation_status` | `string` | `"full"` (full native Hindi question/options, e.g., BhashaBench Hindi) or `"bilingual_stem"` (accurate Hindi framing with verbatim statutory English title/excerpt to prevent legal mistranslation) |
