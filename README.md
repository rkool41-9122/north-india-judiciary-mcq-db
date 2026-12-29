# North Indian Hindi-Speaking States Judiciary Question Bank (`.json` / `.jsonl`)

A structured, bilingual-framed, statute-verified MCQ database built for Judicial Services Prelims preparation across North Indian Hindi-speaking states:
**UP (UP PCS-J), Bihar (BJS), Madhya Pradesh (MPCJ), Rajasthan (RJS), Delhi (DJS/DHJS), Haryana (HJS), Jharkhand (JJS), Uttarakhand (UK PCS-J), Chhattisgarh (CG PCS-J), and Himachal Pradesh (HPJS).**

## Key Features
- **10 core judiciary subjects** with **1,500+ unique, verified MCQs** in every subject (see `data/manifest.json` for exact counts).
- **Both old and new criminal laws**: IPC 1860 ↔ BNS 2023, CrPC 1973 ↔ BNSS 2023, IEA 1872 ↔ BSA 2023 — including a standalone `data/mappings/criminal_law_crosswalk.json`.
- **Honest provenance tagging**: Statute-derived questions are tagged `"is_pyq": false, "source_type": "practice"`. No fabricated exam years or fake PYQ attributions.
- **Bilingual framing**: Official Hindi & English Act names, Hindi & English question stems, and citations (`hi_translation_status: "bilingual_stem"`).
- **Diverse question types**: `section_to_title`, `title_to_section`, `article_to_title`, `title_to_article`, `chapter_identification`, `part_identification`, `schedule_identification`, `old_to_new_mapping`, `new_to_old_mapping`, `mapping_status`, `cloze_period_or_amount`, `cloze_authority`, `definition_clause`, `provision_recognition`, `act_identification`, `enactment_year`, `legal_qa_recall`.

## Adding Verified Real PYQs (24,365 BhashaBench-Legal EN+HI + 2,250 DJS/DHJS)

Both major open Indian legal exam PYQ datasets on Hugging Face are **free but gated**:
1. Accept terms on [bharatgenai/BhashaBench-Legal](https://huggingface.co/datasets/bharatgenai/BhashaBench-Legal) (CC BY 4.0 — **17,047 English + 7,318 Hindi** real exam MCQs)
2. Accept terms on [adalat-ai/indian-legal-exam-benchmark](https://huggingface.co/datasets/adalat-ai/indian-legal-exam-benchmark) (MIT — **2,250 DJS/DHJS PYQs** + CLAT UG/PG)
3. Run:
   ```bash
   pip install datasets huggingface_hub pyarrow pandas
   export HF_TOKEN=your_read_only_hf_token
   python3 scripts/merge_hf_pyqs.py
   python3 scripts/validate_database.py
   ```
   This prepends all verified real PYQs (`"is_pyq": true, "source_type": "pyq"`, with native Hindi items marked `"hi_translation_status": "full"`) and deduplicates everything cleanly.

## Importing into Your Judiciary App
- **Single JSON array**: `data/all_questions.json`
- **Streaming JSONL** (best for Firestore / PostgreSQL / MongoDB bulk scripts): `data/all_questions.jsonl`
- **Per-subject JSON files**: `data/subjects/<subject>.json`
- **Schema reference**: `SCHEMA.md`
- **Criminal law crosswalk**: `data/mappings/criminal_law_crosswalk.json`

## Data Sources & Licenses
- **GSMS-B Indian Bare Acts JSON** (Apache-2.0) — 44 major central Indian Acts
- **GSMS-B Constitution of India JSON — 2026 Edition** (CC BY 4.0)
- **GSMS-B IPC↔BNS / CrPC↔BNSS / IEA↔BSA Mapping** (Apache-2.0)
- **GSMS-B Indian-Legal-QA-BNS-BNSS-BSA** (Apache-2.0) — 6,354 grounded Q&A pairs
- **civictech-India/Indian-Law-Penal-Code-Json** (MIT) — Code of Civil Procedure, 1908
