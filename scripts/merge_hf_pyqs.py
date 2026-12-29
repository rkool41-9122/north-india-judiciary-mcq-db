#!/usr/bin/env python3
"""Merge gated Hugging Face real PYQ datasets into judiciary_db once HF_TOKEN is configured.

Supports:
  1. bharatgenai/BhashaBench-Legal (CC BY 4.0) — 17,047 English + 7,318 Hindi real exam MCQs
  2. adalat-ai/indian-legal-exam-benchmark (MIT) — 2,250 real DJS/DHJS PYQs + CLAT UG/PG

Prerequisites:
  - Accept dataset terms on Hugging Face:
      https://huggingface.co/datasets/bharatgenai/BhashaBench-Legal
      https://huggingface.co/datasets/adalat-ai/indian-legal-exam-benchmark
  - Export read-only HF_TOKEN environment variable
  - Install: pip install datasets huggingface_hub pyarrow pandas
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SUBJECTS_DIR = DATA_DIR / "subjects"
PYQ_DIR = DATA_DIR / "pyqs"
PYQ_DIR.mkdir(parents=True, exist_ok=True)

STATES = ["UP", "BR", "MP", "RJ", "DL", "HR", "JH", "UK", "CG", "HP"]
EXAM_TAGS = ["UP_PCS_J", "BJS", "MPCJ", "RJS", "DJS", "HJS", "JJS", "UK_PCS_J", "CG_PCS_J", "HPJS"]

SUBJECT_META = {
    "constitution": ("Constitution of India", "भारत का संविधान"),
    "ipc_bns": ("IPC 1860 & BNS 2023 (Criminal Law)", "भारतीय दंड संहिता 1860 एवं भारतीय न्याय संहिता 2023"),
    "crpc_bnss": ("CrPC 1973 & BNSS 2023 (Criminal Procedure)", "दंड प्रक्रिया संहिता 1973 एवं भारतीय नागरिक सुरक्षा संहिता 2023"),
    "iea_bsa": ("Indian Evidence Act 1872 & BSA 2023", "भारतीय साक्ष्य अधिनियम 1872 एवं भारतीय साक्ष्य अधिनियम 2023"),
    "cpc": ("Code of Civil Procedure, 1908 (CPC)", "सिविल प्रक्रिया संहिता, 1908"),
    "contract_commercial": ("Contract & Commercial Laws", "संविदा एवं वाणिज्यिक विधियां"),
    "property_relief_limitation": ("Property, Specific Relief & Limitation", "संपत्ति अंतरण, विनिर्दिष्ट अनुतोष एवं परिसीमा विधि"),
    "family_personal_law": ("Family & Personal Laws", "पारिवारिक एवं व्यक्तिगत विधियां"),
    "minor_criminal_acts": ("Minor Criminal & Special Acts", "लघु आपराधिक एवं विशेष अधिनियम"),
    "adr_commercial_courts": ("ADR, Commercial Courts & Allied Acts", "माध्यस्थम, वाणिज्यिक न्यायालय एवं संबद्ध अधिनियम"),
    "general_legal": ("Jurisprudence, International Law & Allied Legal GK", "विधिशास्त्र, अंतर्राष्ट्रीय विधि एवं संबद्ध सामान्य विधिक ज्ञान"),
}


def classify_subject(text: str, domain: str = "") -> str:
    s = f"{domain} {text}".lower()
    if any(k in s for k in ["constitution", "fundamental right", "article ", "writ ", "directive principle", "parliament", "governor", "president", "संविधान", "मौलिक अधिकार", "अनुच्छेद"]):
        return "constitution"
    if any(k in s for k in ["bns", "bharatiya nyaya", "ipc", "indian penal code", "murder", "culpable homicide", "theft", "robbery", "defamation", "दंड संहिता", "न्याय संहिता"]):
        return "ipc_bns"
    if any(k in s for k in ["bnss", "nagarik suraksha", "crpc", "criminal procedure", "bail", "fir", "charge sheet", "magistrate", "arrest", "दंड प्रक्रिया", "नागरिक सुरक्षा"]):
        return "crpc_bnss"
    if any(k in s for k in ["bsa", "sakshya", "evidence act", "dying declaration", "estoppel", "confession", "hearsay", "burden of proof", "साक्ष्य"]):
        return "iea_bsa"
    if any(k in s for k in ["cpc", "civil procedure", "res judicata", "decree", "plaint", "written statement", "order vii", "execution", "injunction", "सिविल प्रक्रिया", "डिग्री", "वादपत्र"]):
        return "cpc"
    if any(k in s for k in ["contract", "sale of goods", "partnership", "negotiable instrument", "promissory note", "cheque", "indemnity", "guarantee", "bailment", "संविदा", "साझेदारी"]):
        return "contract_commercial"
    if any(k in s for k in ["transfer of property", "specific relief", "limitation act", "registration act", "easement", "mortgage", "lease", "gift", "संपत्ति अंतरण", "परिसीमा"]):
        return "property_relief_limitation"
    if any(k in s for k in ["hindu marriage", "hindu succession", "hindu adoption", "muslim law", "talaq", "dower", "mahr", "special marriage", "family court", "guardians", "हिंदू विवाह", "मुस्लिम विधि", "तलाक"]):
        return "family_personal_law"
    if any(k in s for k in ["pocso", "domestic violence", "dowry", "juvenile justice", "sc/st", "atrocities", "arms act", "ndps", "corruption", "contempt of court", "advocates act", "legal services"]):
        return "minor_criminal_acts"
    if any(k in s for k in ["arbitration", "conciliation", "commercial court", "consumer protection", "stamp act", "human rights", "rti", "information technology"]):
        return "adr_commercial_courts"
    return "general_legal"


def parse_year(label: str):
    m = re.search(r"(19|20)\d{2}", str(label or ""))
    return int(m.group(0)) if m else None


def normalize_options_and_answer(row):
    opts = row.get("options") or row.get("choices")
    if isinstance(opts, dict):
        opts = [opts.get(k, "") for k in ["A", "B", "C", "D"]]
    if not isinstance(opts, (list, tuple)) or len(opts) < 4:
        return None, None
    opts = [str(o).strip() for o in opts[:4]]
    if len(set(o.lower() for o in opts if o)) < 4:
        return None, None
    ans = str(row.get("answer") or row.get("correct_answer") or row.get("label") or "").strip().upper()
    if ans in ("A", "B", "C", "D"):
        idx = "ABCD".index(ans)
    elif ans in ("0", "1", "2", "3"):
        idx = int(ans)
    elif ans in ("1", "2", "3", "4") and "0" not in ans:
        idx = int(ans) - 1
    else:
        return None, None
    return opts, idx


def merge_adalat(token: str) -> list:
    from datasets import load_dataset
    out = []
    print("Loading adalat-ai/indian-legal-exam-benchmark (djs_dhjs & clat_pg)...")
    for cfg in ["djs_dhjs", "clat_pg"]:
        try:
            ds = load_dataset("adalat-ai/indian-legal-exam-benchmark", cfg, token=token)
        except Exception as e:
            print(f"  WARN: could not load {cfg}: {e}")
            continue
        split = "train" if "train" in ds else list(ds.keys())[0]
        for i, row in enumerate(ds[split]):
            q_text = str(row.get("question_text") or "").strip()
            opts, idx = normalize_options_and_answer(row)
            if not q_text or not opts:
                continue
            paper = str(row.get("source_paper") or cfg)
            subj = classify_subject(q_text)
            en_name, hi_name = SUBJECT_META[subj]
            exam_name = "DHJS Prelims" if "dhjs" in paper.lower() or "djhs" in paper.lower() else ("DJS Prelims" if "djs" in paper.lower() else "CLAT PG")
            out.append({
                "id": f"adalat_{cfg}-{i+1:05d}",
                "subject": subj,
                "subject_name_en": en_name,
                "subject_name_hi": hi_name,
                "act_code": None,
                "act_name_en": None,
                "act_name_hi": None,
                "era": "current",
                "equivalent_ref": None,
                "section_or_article": None,
                "chapter_or_part": None,
                "question_type": "pyq_mcq",
                "question_en": q_text,
                "question_hi": None,
                "options_en": opts,
                "options_hi": None,
                "correct_index": idx,
                "correct_answer_label": "ABCD"[idx],
                "explanation_en": f"Previous-year question from {exam_name} ({paper}).",
                "explanation_hi": f"{exam_name} ({paper}) का विगत वर्ष का प्रश्न।",
                "difficulty": "medium",
                "states": ["DL"] if "djs" in paper.lower() or "dhjs" in paper.lower() or "djhs" in paper.lower() else STATES,
                "exam_tags": ["DJS"] if "djs" in paper.lower() or "dhjs" in paper.lower() or "djhs" in paper.lower() else EXAM_TAGS,
                "is_pyq": True,
                "source_type": "pyq",
                "exam_name": exam_name,
                "exam_year": parse_year(paper),
                "source": "adalat-ai/indian-legal-exam-benchmark (MIT)",
                "hi_translation_status": "english_only",
            })
    print(f"  Loaded {len(out)} PYQs from adalat-ai.")
    return out


def merge_bhashabench(token: str) -> list:
    from datasets import load_dataset
    out = []
    for lang in ["English", "Hindi"]:
        print(f"Loading bharatgenai/BhashaBench-Legal ({lang})...")
        try:
            ds = load_dataset("bharatgenai/BhashaBench-Legal", data_dir=lang, split="test", token=token)
        except Exception as e:
            print(f"  WARN: could not load {lang}: {e}")
            continue
        for i, row in enumerate(ds):
            q_text = str(row.get("question") or row.get("question_text") or "").strip()
            opts, idx = normalize_options_and_answer(row)
            if not q_text or not opts:
                continue
            domain = str(row.get("domain") or row.get("subject_domain") or row.get("subject") or "")
            subj = classify_subject(q_text, domain)
            en_name, hi_name = SUBJECT_META[subj]
            is_hi = lang == "Hindi"
            out.append({
                "id": f"bbl_{'hi' if is_hi else 'en'}-{i+1:05d}",
                "subject": subj,
                "subject_name_en": en_name,
                "subject_name_hi": hi_name,
                "act_code": None,
                "act_name_en": domain or None,
                "act_name_hi": domain or None,
                "era": "current",
                "equivalent_ref": None,
                "section_or_article": None,
                "chapter_or_part": row.get("topic"),
                "question_type": "pyq_mcq",
                "question_en": None if is_hi else q_text,
                "question_hi": q_text if is_hi else None,
                "options_en": None if is_hi else opts,
                "options_hi": opts if is_hi else None,
                "correct_index": idx,
                "correct_answer_label": "ABCD"[idx],
                "explanation_en": str(row.get("explanation") or f"Verified Indian legal exam MCQ from BhashaBench-Legal ({domain})."),
                "explanation_hi": str(row.get("explanation") or f"BhashaBench-Legal ({domain}) का सत्यापित भारतीय विधिक परीक्षा प्रश्न।"),
                "difficulty": str(row.get("difficulty") or "medium").lower(),
                "states": STATES,
                "exam_tags": EXAM_TAGS,
                "is_pyq": True,
                "source_type": "pyq",
                "exam_name": row.get("exam_name") or "BhashaBench-Legal Verified Exam",
                "exam_year": parse_year(row.get("year") or row.get("exam_name")),
                "source": "bharatgenai/BhashaBench-Legal (CC BY 4.0)",
                "hi_translation_status": "full" if is_hi else "english_only",
            })
    print(f"  Loaded {len(out)} PYQs from BhashaBench-Legal.")
    return out


def main():
    token = os.environ.get("HF_TOKEN", "").strip()
    if not token:
        print("ERROR: HF_TOKEN is not set. Accept terms on Hugging Face and set HF_TOKEN first.", file=sys.stderr)
        sys.exit(1)

    pyqs = []
    pyqs.extend(merge_adalat(token))
    pyqs.extend(merge_bhashabench(token))
    if not pyqs:
        print("No PYQs loaded. Exiting.")
        sys.exit(1)

    # Save standalone PYQs
    (PYQ_DIR / "verified_pyqs.json").write_text(json.dumps(pyqs, ensure_ascii=False, indent=2), encoding="utf-8")

    # Merge into subject files (putting real PYQs first, preserving practice MCQs)
    by_subj = defaultdict(list)
    for q in pyqs:
        by_subj[q["subject"]].append(q)

    counts = Counter()
    for subj, new_items in by_subj.items():
        path = SUBJECTS_DIR / f"{subj}.json"
        existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        seen = set()
        merged = []
        for item in new_items + existing:
            key = (item.get("question_en") or item.get("question_hi") or "").strip().lower()
            if key and key not in seen:
                seen.add(key)
                merged.append(item)
        path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
        counts[subj] = len(merged)
        print(f"  Merged {subj}: {len(new_items)} PYQs + {len(existing)} existing -> {len(merged)} unique")

    # Rebuild combined files
    all_q = []
    for p in sorted(SUBJECTS_DIR.glob("*.json")):
        all_q.extend(json.loads(p.read_text(encoding="utf-8")))
    (DATA_DIR / "all_questions.json").write_text(json.dumps(all_q, ensure_ascii=False), encoding="utf-8")
    with (DATA_DIR / "all_questions.jsonl").open("w", encoding="utf-8") as f:
        for q in all_q:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")
    print(f"Total merged database size: {len(all_q)} questions.")


if __name__ == "__main__":
    main()
