#!/usr/bin/env python3
"""Strict quality and integrity validator for judiciary_db."""
import json
import sys
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SUBJECTS_DIR = DATA_DIR / "subjects"

REQUIRED_KEYS = {
    "id", "subject", "subject_name_en", "subject_name_hi",
    "act_code", "act_name_en", "act_name_hi", "era",
    "section_or_article", "question_type",
    "question_en", "question_hi", "options_en", "options_hi",
    "correct_index", "correct_answer_label",
    "explanation_en", "explanation_hi",
    "difficulty", "states", "exam_tags",
    "is_pyq", "source_type", "source", "hi_translation_status",
}


def main():
    errors = []
    manifest = json.loads((DATA_DIR / "manifest.json").read_text(encoding="utf-8"))
    global_ids = set()
    total = 0

    print("=== VALIDATING JUDICIARY QUESTION DATABASE ===")
    for p in sorted(SUBJECTS_DIR.glob("*.json")):
        subj = p.stem
        items = json.loads(p.read_text(encoding="utf-8"))
        q_texts = set()
        label_dist = Counter()
        type_dist = Counter()

        if len(items) < 1500:
            errors.append(f"{subj}: count {len(items)} < 1500 target")

        for i, q in enumerate(items):
            missing = REQUIRED_KEYS - set(q.keys())
            if missing:
                errors.append(f"{subj}[{i}]: missing keys {sorted(missing)}")
                continue
            qid = q["id"]
            if qid in global_ids:
                errors.append(f"{subj}[{i}]: duplicate id {qid}")
            global_ids.add(qid)

            qen = (q.get("question_en") or "").strip()
            if not qen:
                errors.append(f"{qid}: empty question_en")
            else:
                norm_q = " ".join(qen.lower().split())
                if norm_q in q_texts:
                    errors.append(f"{qid}: duplicate question_en in {subj}")
                q_texts.add(norm_q)

            opts = q.get("options_en")
            if not isinstance(opts, list) or len(opts) != 4:
                errors.append(f"{qid}: options_en must have length 4")
            elif len(set(" ".join(str(o).lower().split()) for o in opts)) != 4:
                errors.append(f"{qid}: duplicate options_en: {opts}")

            ci = q.get("correct_index")
            if ci not in (0, 1, 2, 3):
                errors.append(f"{qid}: invalid correct_index {ci}")
            elif q.get("correct_answer_label") != "ABCD"[ci]:
                errors.append(f"{qid}: label mismatch ({q.get('correct_answer_label')} vs {'ABCD'[ci]})")
            else:
                label_dist["ABCD"[ci]] += 1

            type_dist[q["question_type"]] += 1

        total += len(items)
        print(f"  {subj:28s}: {len(items):5d} | keys={dict(sorted(label_dist.items()))} | types={len(type_dist)}")

    print(f"\nManifest total_questions : {manifest['total_questions']:,}")
    print(f"Actual scanned total     : {total:,}")
    if total != manifest["total_questions"]:
        errors.append(f"Total mismatch: manifest={manifest['total_questions']} vs actual={total}")

    # Verify JSONL line count
    jsonl_lines = sum(1 for _ in (DATA_DIR / "all_questions.jsonl").open(encoding="utf-8"))
    print(f"all_questions.jsonl lines: {jsonl_lines:,}")
    if jsonl_lines != total:
        errors.append(f"JSONL mismatch: {jsonl_lines} vs {total}")

    if errors:
        print(f"\nFAILED with {len(errors)} error(s):")
        for e in errors[:25]:
            print("  -", e)
        sys.exit(1)

    print("\nALL VALIDATION CHECKS PASSED!")


if __name__ == "__main__":
    main()
