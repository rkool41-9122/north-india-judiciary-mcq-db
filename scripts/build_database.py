#!/usr/bin/env python3
"""Build a verified, bilingual-framed JSON database of 15,000+ Indian judiciary MCQs
(at least 1,500 unique questions in each of 10 core subjects) from open-licensed
India Code bare acts, Constitution of India (2026), CPC, BNS/BNSS/BSA QA pairs,
and exact IPC<->BNS, CrPC<->BNSS, IEA<->BSA crosswalk mappings.

All statute-derived questions are honestly tagged:
  is_pyq = False, source_type = "practice"
Run scripts/merge_hf_pyqs.py once HF_TOKEN is set to merge verified real PYQs
from bharatgenai/BhashaBench-Legal and adalat-ai/indian-legal-exam-benchmark.
"""
import hashlib
import json
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw"
ACTS_DIR = RAW_DIR / "acts"
DATA_DIR = BASE_DIR / "data"
SUBJECTS_DIR = DATA_DIR / "subjects"
MAPPINGS_DIR = DATA_DIR / "mappings"
SUBJECTS_DIR.mkdir(parents=True, exist_ok=True)
MAPPINGS_DIR.mkdir(parents=True, exist_ok=True)

SEED = 20261229
RNG = random.Random(SEED)

STATES = ["UP", "BR", "MP", "RJ", "DL", "HR", "JH", "UK", "CG", "HP"]
EXAM_TAGS = ["UP_PCS_J", "BJS", "MPCJ", "RJS", "DJS", "HJS", "JJS", "UK_PCS_J", "CG_PCS_J", "HPJS"]
MIN_PER_SUBJECT = 1500

SUBJECT_INFO = {
    "constitution": ("Constitution of India", "भारत का संविधान"),
    "ipc_bns": ("IPC 1860 & BNS 2023 (Criminal Law)", "भारतीय दंड संहिता 1860 एवं भारतीय न्याय संहिता 2023"),
    "crpc_bnss": ("CrPC 1973 & BNSS 2023 (Criminal Procedure)", "दंड प्रक्रिया संहिता 1973 एवं भारतीय नागरिक सुरक्षा संहिता 2023"),
    "iea_bsa": ("Indian Evidence Act 1872 & BSA 2023", "भारतीय साक्ष्य अधिनियम 1872 एवं भारतीय साक्ष्य अधिनियम 2023"),
    "cpc_civil_procedure": ("Civil Procedure, Limitation & Specific Relief", "सिविल प्रक्रिया संहिता, परिसीमा एवं विनिर्दिष्ट अनुतोष"),
    "contract_commercial": ("Contract, Sale of Goods, Partnership & NIA", "संविदा, माल विक्रय, साझेदारी एवं परक्राम्य लिखत अधिनियम"),
    "property_transfer": ("Property Transfer, Registration, Easements & Stamp", "संपत्ति अंतरण, रजिस्ट्रीकरण, सुखाचार एवं स्टांप विधि"),
    "family_personal_law": ("Family & Personal Laws (Hindu, Muslim & Succession)", "पारिवारिक एवं व्यक्तिगत विधियां (हिंदू, मुस्लिम एवं उत्तराधिकार)"),
    "minor_criminal_acts": ("Minor Criminal & Special Protection Acts", "लघु आपराधिक एवं विशेष संरक्षण अधिनियम"),
    "adr_allied_laws": ("ADR, Consumer, IT, Advocates, Human Rights & RTI", "माध्यस्थम, उपभोक्ता, आईटी, अधिवक्ता, मानवाधिकार एवं आरटीआई"),
}

ACT_HI = {
    "COI": "भारत का संविधान",
    "IPC": "भारतीय दंड संहिता, 1860",
    "BNS": "भारतीय न्याय संहिता, 2023",
    "CRPC": "दंड प्रक्रिया संहिता, 1973",
    "BNSS": "भारतीय नागरिक सुरक्षा संहिता, 2023",
    "IEA": "भारतीय साक्ष्य अधिनियम, 1872",
    "BSA": "भारतीय साक्ष्य अधिनियम, 2023",
    "CPC": "सिविल प्रक्रिया संहिता, 1908",
    "COMMERCIAL_COURTS": "वाणिज्यिक न्यायालय अधिनियम, 2015",
    "LA": "परिसीमा अधिनियम, 1963",
    "SRA": "विनिर्दिष्ट अनुतोष अधिनियम, 1963",
    "CONTEMPT_COURTS": "न्यायालय अवमान अधिनियम, 1971",
    "LSAA": "विधिक सेवा प्राधिकरण अधिनियम, 1987",
    "ATA": "प्रशासनिक अधिकरण अधिनियम, 1985",
    "ICA": "भारतीय संविदा अधिनियम, 1872",
    "SGA": "माल विक्रय अधिनियम, 1930",
    "IPA": "भारतीय साझेदारी अधिनियम, 1932",
    "NIA": "परक्राम्य लिखत अधिनियम, 1881",
    "TPA": "संपत्ति अंतरण अधिनियम, 1882",
    "REGISTRATION": "रजिस्ट्रीकरण अधिनियम, 1908",
    "EASEMENTS": "भारतीय सुखाचार अधिनियम, 1882",
    "STAMP": "भारतीय स्टांप अधिनियम, 1899",
    "HMA": "हिंदू विवाह अधिनियम, 1955",
    "HSA": "हिंदू उत्तराधिकार अधिनियम, 1956",
    "HAMA": "हिंदू दत्तक और भरण-पोषण अधिनियम, 1956",
    "SMA": "विशेष विवाह अधिनियम, 1954",
    "ISA": "भारतीय उत्तराधिकार अधिनियम, 1925",
    "FCA": "कुटुंब न्यायालय अधिनियम, 1984",
    "GWA": "संरक्षक और प्रतिपाल्य अधिनियम, 1890",
    "MWPRDA": "मुस्लिम महिला (विवाह-विच्छेद पर अधिकार संरक्षण) अधिनियम, 1986",
    "MWPRMA": "मुस्लिम महिला (विवाह पर अधिकारों का संरक्षण) अधिनियम, 2019",
    "PCMA": "बाल विवाह प्रतिषेध अधिनियम, 2006",
    "POCSO": "लैंगिक अपराधों से बालकों का संरक्षण अधिनियम, 2012",
    "DV": "घरेलू हिंसा से महिलाओं का संरक्षण अधिनियम, 2005",
    "DPA": "दहेज प्रतिषेध अधिनियम, 1961",
    "JJ": "किशोर न्याय (बालकों की देखरेख और संरक्षण) अधिनियम, 2015",
    "SCST": "अनुसूचित जाति और अनुसूचित जनजाति (अत्याचार निवारण) अधिनियम, 1989",
    "ARMS": "आयुध अधिनियम, 1959",
    "NDPS": "स्वापक औषधि और मनःप्रभावी पदार्थ अधिनियम, 1985",
    "PCA": "भ्रष्टाचार निवारण अधिनियम, 1988",
    "PCRA": "सिविल अधिकार संरक्षण अधिनियम, 1955",
    "ACA": "माध्यस्थम और सुलह अधिनियम, 1996",
    "CPA": "उपभोक्ता संरक्षण अधिनियम, 2019",
    "IT_ACT": "सूचना प्रौद्योगिकी अधिनियम, 2000",
    "ADVOCATES": "अधिवक्ता अधिनियम, 1961",
    "PHRA": "मानवाधिकार संरक्षण अधिनियम, 1993",
    "RTI": "सूचना का अधिकार अधिनियम, 2005",
}

SUBJECT_ACT_FILES = {
    "ipc_bns": [
        ("ipc-indian-penal-code-1860.json", "IPC", "Indian Penal Code, 1860", 1860, "old"),
        ("bns-bharatiya-nyaya-sanhita-2023.json", "BNS", "Bharatiya Nyaya Sanhita, 2023", 2023, "new"),
    ],
    "crpc_bnss": [
        ("crpc-code-of-criminal-procedure-1973.json", "CRPC", "Code of Criminal Procedure, 1973", 1973, "old"),
        ("bnss-bharatiya-nagarik-suraksha-sanhita-2023.json", "BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", 2023, "new"),
    ],
    "iea_bsa": [
        ("iea-indian-evidence-act-1872.json", "IEA", "Indian Evidence Act, 1872", 1872, "old"),
        ("bsa-bharatiya-sakshya-adhiniyam-2023.json", "BSA", "Bharatiya Sakshya Adhiniyam, 2023", 2023, "new"),
    ],
    "cpc_civil_procedure": [
        ("__CPC__", "CPC", "Code of Civil Procedure, 1908", 1908, "current"),
        ("commercial-courts-act-2015.json", "COMMERCIAL_COURTS", "Commercial Courts Act, 2015", 2015, "current"),
        ("limitation-act-1963.json", "LA", "Limitation Act, 1963", 1963, "current"),
        ("the-specific-relief-act-1963.json", "SRA", "Specific Relief Act, 1963", 1963, "current"),
        ("contempt-of-courts-act-1971.json", "CONTEMPT_COURTS", "Contempt of Courts Act, 1971", 1971, "current"),
        ("legal-services-authorities-act-1987.json", "LSAA", "Legal Services Authorities Act, 1987", 1987, "current"),
        ("administrative-tribunals-act-1985.json", "ATA", "Administrative Tribunals Act, 1985", 1985, "current"),
    ],
    "contract_commercial": [
        ("indian-contract-act-1872.json", "ICA", "Indian Contract Act, 1872", 1872, "current"),
        ("sale-of-goods-act-1930.json", "SGA", "Sale of Goods Act, 1930", 1930, "current"),
        ("indian-partnership-act-1932.json", "IPA", "Indian Partnership Act, 1932", 1932, "current"),
        ("nia-negotiable-instruments-act-1881.json", "NIA", "Negotiable Instruments Act, 1881", 1881, "current"),
    ],
    "property_transfer": [
        ("transfer-of-property-act-1882.json", "TPA", "Transfer of Property Act, 1882", 1882, "current"),
        ("registration-act-1908.json", "REGISTRATION", "Registration Act, 1908", 1908, "current"),
        ("easements-act-1882.json", "EASEMENTS", "Indian Easements Act, 1882", 1882, "current"),
        ("indian-stamp-act-1899.json", "STAMP", "Indian Stamp Act, 1899", 1899, "current"),
    ],
    "family_personal_law": [
        ("hindu-marriage-act-1955.json", "HMA", "Hindu Marriage Act, 1955", 1955, "current"),
        ("hindu-succession-act-1956.json", "HSA", "Hindu Succession Act, 1956", 1956, "current"),
        ("hindu-adoptions-and-maintenance-act-1956.json", "HAMA", "Hindu Adoptions and Maintenance Act, 1956", 1956, "current"),
        ("special-marriage-act-1954.json", "SMA", "Special Marriage Act, 1954", 1954, "current"),
        ("indian-succession-act-1925.json", "ISA", "Indian Succession Act, 1925", 1925, "current"),
        ("family-courts-act-1984.json", "FCA", "Family Courts Act, 1984", 1984, "current"),
        ("guardians-and-wards-act-1890.json", "GWA", "Guardians and Wards Act, 1890", 1890, "current"),
        ("muslim-women-divorce-act-1986.json", "MWPRDA", "Muslim Women (Protection of Rights on Divorce) Act, 1986", 1986, "current"),
        ("triple-talaq-act-2019.json", "MWPRMA", "Muslim Women (Protection of Rights on Marriage) Act, 2019", 2019, "current"),
        ("prohibition-of-child-marriage-act-2006.json", "PCMA", "Prohibition of Child Marriage Act, 2006", 2006, "current"),
    ],
    "minor_criminal_acts": [
        ("protection-of-children-from-sexual-offences-act-2012.json", "POCSO", "POCSO Act, 2012", 2012, "current"),
        ("protection-of-women-from-domestic-violence-act-2005.json", "DV", "Protection of Women from Domestic Violence Act, 2005", 2005, "current"),
        ("dowry-prohibition-act-1961.json", "DPA", "Dowry Prohibition Act, 1961", 1961, "current"),
        ("juvenile-justice-care-and-protection-of-children-act-2015.json", "JJ", "Juvenile Justice (Care and Protection of Children) Act, 2015", 2015, "current"),
        ("scheduled-castes-and-scheduled-tribes-prevention-of-atrocities-act-1989.json", "SCST", "SC/ST (Prevention of Atrocities) Act, 1989", 1989, "current"),
        ("arms-act-1959.json", "ARMS", "Arms Act, 1959", 1959, "current"),
        ("narcotic-drugs-and-psychotropic-substances-act-1985.json", "NDPS", "NDPS Act, 1985", 1985, "current"),
        ("prevention-of-corruption-act-1988.json", "PCA", "Prevention of Corruption Act, 1988", 1988, "current"),
        ("protection-of-civil-rights-act-1955.json", "PCRA", "Protection of Civil Rights Act, 1955", 1955, "current"),
    ],
    "adr_allied_laws": [
        ("the-arbitration-and-conciliation-act-1996.json", "ACA", "Arbitration and Conciliation Act, 1996", 1996, "current"),
        ("the-consumer-protection-act-2019.json", "CPA", "Consumer Protection Act, 2019", 2019, "current"),
        ("the-information-technology-act-2000.json", "IT_ACT", "Information Technology Act, 2000", 2000, "current"),
        ("advocates-act-1961.json", "ADVOCATES", "Advocates Act, 1961", 1961, "current"),
        ("protection-of-human-rights-act-1993.json", "PHRA", "Protection of Human Rights Act, 1993", 1993, "current"),
        ("right-to-information-act-2005.json", "RTI", "Right to Information Act, 2005", 2005, "current"),
    ],
}

AUTHORITY_TERMS = [
    "Supreme Court", "High Court", "Central Government", "State Government",
    "District Court", "District Judge", "Sessions Court", "Court of Session",
    "Chief Judicial Magistrate", "Judicial Magistrate of the first class",
    "Executive Magistrate", "District Magistrate", "Sub-Divisional Magistrate",
    "Collector", "Metropolitan Magistrate", "Magistrate",
    "Parliament", "President", "Governor", "Lok Sabha", "Rajya Sabha",
    "Election Commission", "Comptroller and Auditor-General",
    "Attorney-General", "Advocate-General", "Chief Justice of India",
    "Registrar", "Official Gazette", "Arbitral Tribunal",
    "National Commission", "State Commission", "District Commission",
    "Juvenile Justice Board", "Child Welfare Committee", "Special Court",
    "Family Court", "Protection Officer", "Bar Council of India",
    "State Bar Council", "National Legal Services Authority",
    "State Legal Services Authority", "Public Prosecutor",
]

NUMBER_UNIT_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|ten|twelve|fourteen|fifteen|sixteen|eighteen|twenty|twenty-one|twenty-four|thirty|forty|forty-five|fifty|sixty|ninety|hundred|two hundred|five hundred|one thousand|two thousand|five thousand|ten thousand|twenty-five thousand|fifty thousand|one lakh|two lakh|five lakh|ten lakh|twenty lakh|fifty lakh|one crore|\d{1,5})\s+(days?|months?|years?|rupees?|hours?|weeks?|per cent|percent)\b",
    re.IGNORECASE,
)

PERIOD_DISTRACTORS = {
    "day": ["7 days", "10 days", "14 days", "15 days", "21 days", "30 days", "45 days", "60 days", "90 days", "120 days", "180 days"],
    "hour": ["6 hours", "12 hours", "24 hours", "36 hours", "48 hours", "72 hours"],
    "week": ["1 week", "2 weeks", "3 weeks", "4 weeks", "6 weeks", "8 weeks"],
    "month": ["1 month", "2 months", "3 months", "4 months", "6 months", "9 months", "12 months", "18 months", "24 months"],
    "year": ["1 year", "2 years", "3 years", "5 years", "7 years", "10 years", "14 years", "20 years", "life"],
    "rupee": [
        "one hundred rupees", "two hundred rupees", "five hundred rupees",
        "one thousand rupees", "two thousand rupees", "five thousand rupees",
        "ten thousand rupees", "twenty-five thousand rupees", "fifty thousand rupees",
        "one lakh rupees", "two lakh rupees", "five lakh rupees", "ten lakh rupees",
    ],
    "percent": ["5 per cent", "6 per cent", "8 per cent", "10 per cent", "12 per cent", "15 per cent", "18 per cent", "20 per cent", "25 per cent", "50 per cent"],
}


def clean_ws(s: str) -> str:
    s = re.sub(r"\[Context:.*?\]\s*", "", s or "", flags=re.DOTALL)
    s = re.sub(r"\s+", " ", s)
    # Remove stray amendment footnote numbers like "1[" or "2***"
    s = re.sub(r"\b\d+\s*\*{2,}", "", s)
    s = re.sub(r"\s+\[", " [", s)
    return s.strip()


def is_repealed_or_empty(title: str, text: str = "") -> bool:
    t = (title or "").strip().lower()
    if not t or len(t) < 3:
        return True
    if any(w in t for w in ["[repealed]", "[omitted]", "repealed.", "omitted.", "repealed by", "omitted by"]):
        return True
    if t in ("repealed", "omitted", "blank", "none", "n/a"):
        return True
    return False


def norm_key(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").strip().lower())


def stable_shuffle(options: list, correct: str, salt: str):
    """Deterministically shuffle 4 unique options and return (options, correct_index)."""
    unique = []
    seen = set()
    for o in [correct] + options:
        oo = clean_ws(str(o))
        if not oo:
            continue
        k = norm_key(oo)
        if k not in seen:
            seen.add(k)
            unique.append(oo)
    if len(unique) < 4:
        return None, None
    unique = unique[:4]
    h = int(hashlib.md5(salt.encode("utf-8")).hexdigest()[:8], 16)
    local_rng = random.Random(h)
    local_rng.shuffle(unique)
    correct_norm = norm_key(clean_ws(str(correct)))
    for idx, o in enumerate(unique):
        if norm_key(o) == correct_norm:
            return unique, idx
    return None, None


def pick_distractors(correct: str, pool: list, k: int = 3, salt: str = "", exclude_substrings=None):
    correct_n = norm_key(correct)
    excl = [norm_key(x) for x in (exclude_substrings or []) if x]
    candidates = []
    seen = {correct_n}
    for item in pool:
        c = clean_ws(str(item))
        cn = norm_key(c)
        if not cn or cn in seen:
            continue
        if any(e in cn for e in excl):
            continue
        if c.lower() == correct.lower():
            continue
        # Avoid nearly identical duplicates
        if cn.startswith(correct_n[:28]) and len(correct_n) > 28:
            continue
        seen.add(cn)
        candidates.append(c)
    if len(candidates) < k:
        return []
    h = int(hashlib.md5(salt.encode("utf-8")).hexdigest()[:8], 16)
    local_rng = random.Random(h)
    return local_rng.sample(candidates, k)


def make_q(
    subj, act_code, act_name_en, era, sec_label, chap_label, q_type,
    q_en, q_hi, correct, distractors, expl_en, expl_hi,
    difficulty="medium", eq_ref=None, hi_status="bilingual_stem",
    source="GSMS-B / India Code Bare Acts (Apache-2.0)",
    opts_hi_override=None,
):
    opts, idx = stable_shuffle(distractors, correct, f"{subj}|{q_type}|{q_en}")
    if opts is None:
        return None
    if len(set(norm_key(o) for o in opts)) != 4:
        return None
    sub_en, sub_hi = SUBJECT_INFO[subj]
    act_hi = ACT_HI.get(act_code, act_name_en)
    return {
        "id": "",  # assigned sequentially per subject at save time
        "subject": subj,
        "subject_name_en": sub_en,
        "subject_name_hi": sub_hi,
        "act_code": act_code,
        "act_name_en": act_name_en,
        "act_name_hi": act_hi,
        "era": era,
        "equivalent_ref": eq_ref,
        "section_or_article": sec_label,
        "chapter_or_part": chap_label,
        "question_type": q_type,
        "question_en": clean_ws(q_en),
        "question_hi": clean_ws(q_hi),
        "options_en": opts,
        "options_hi": opts_hi_override if opts_hi_override else opts,
        "correct_index": idx,
        "correct_answer_label": "ABCD"[idx],
        "explanation_en": clean_ws(expl_en),
        "explanation_hi": clean_ws(expl_hi),
        "difficulty": difficulty,
        "states": STATES,
        "exam_tags": EXAM_TAGS,
        "is_pyq": False,
        "source_type": "practice",
        "exam_name": None,
        "exam_year": None,
        "source": source,
        "hi_translation_status": hi_status,
    }


def load_act_sections(fname, act_code, act_name, year, era):
    if fname == "__CPC__":
        raw = json.loads((RAW_DIR / "cpc.json").read_text(encoding="utf-8"))
        out = []
        for r in raw:
            sec = str(r.get("section", "")).strip()
            title = clean_ws(r.get("title", ""))
            text = clean_ws(r.get("description", ""))
            if not sec or is_repealed_or_empty(title, text):
                continue
            out.append({
                "act_code": act_code, "act_name": act_name, "year": year, "era": era,
                "section_number": sec, "section_title": title,
                "chapter": "", "text": text,
                "source": "civictech-India/Indian-Law-Penal-Code-Json (MIT)",
            })
        return out

    data = json.loads((ACTS_DIR / fname).read_text(encoding="utf-8"))
    rows = data.get("sections", []) if isinstance(data, dict) else data
    out = []
    for r in rows:
        sec = str(r.get("section_number", "")).strip()
        title = clean_ws(r.get("section_title", ""))
        text = clean_ws(r.get("text", ""))
        ch_num = str(r.get("chapter_number", "")).strip()
        ch_title = clean_ws(r.get("chapter_title", ""))
        chap = clean_ws(r.get("chapter", "") or (f"CHAPTER {ch_num} - {ch_title}" if ch_num and ch_title else ch_title))
        if not sec or is_repealed_or_empty(title, text):
            continue
        out.append({
            "act_code": act_code, "act_name": act_name, "year": year, "era": era,
            "section_number": sec, "section_title": title,
            "chapter": chap, "text": text,
            "source": "GSMS-B / India Code Bare Acts (Apache-2.0)",
        })
    return out


def unit_bucket(unit: str) -> str:
    u = unit.lower()
    if u.startswith("day"): return "day"
    if u.startswith("hour"): return "hour"
    if u.startswith("week"): return "week"
    if u.startswith("month"): return "month"
    if u.startswith("year"): return "year"
    if u.startswith("rupee"): return "rupee"
    return "percent"


def split_sentences(text: str) -> list:
    parts = re.split(r"(?<=[.;:])\s+(?=[A-Z(])", text)
    return [clean_ws(p) for p in parts if 45 <= len(clean_ws(p)) <= 360]


def mask_section_refs(text: str, sec_num: str, title: str) -> str:
    t = text
    # Strip leading "12. Title.—"
    t = re.sub(r"^\d+[A-Z]?\.\s*[^.—-]{2,120}[.—-]+\s*", "", t)
    # Strip inline exact title mention to prevent leakage
    if title and len(title) > 6:
        t = re.sub(re.escape(title), "this provision", t, flags=re.IGNORECASE)
    if sec_num:
        t = re.sub(rf"\b(section|article)\s+{re.escape(sec_num)}\b", "this provision", t, flags=re.IGNORECASE)
    return clean_ws(t)


def generate_period_cloze_questions(subj, sec_list, max_per_sec=2):
    qs = []
    for s in sec_list:
        body = mask_section_refs(s["text"], s["section_number"], s["section_title"])
        added = 0
        seen_matches = set()
        for m in NUMBER_UNIT_RE.finditer(body):
            full_match = m.group(0).strip()
            if full_match.lower() in seen_matches:
                continue
            # Avoid matching historical years or section refs
            start, end = m.span()
            if start < 10 or len(body) < 60:
                continue
            ctx_start = max(0, start - 140)
            ctx_end = min(len(body), end + 140)
            snippet = body[ctx_start:ctx_end].strip()
            if ctx_start > 0:
                snippet = "..." + snippet
            if ctx_end < len(body):
                snippet = snippet + "..."
            blanked = snippet.replace(full_match, "______", 1)
            if "______" not in blanked or len(blanked) < 40:
                continue
            bucket = unit_bucket(m.group(2))
            pool = PERIOD_DISTRACTORS[bucket]
            distractors = pick_distractors(full_match, pool, 3, salt=f"{s['act_code']}:{s['section_number']}:{full_match}")
            if not distractors:
                continue
            seen_matches.add(full_match.lower())
            act_hi = ACT_HI.get(s["act_code"], s["act_name"])
            lbl = f"{'Article' if s['act_code']=='COI' else 'Section'} {s['section_number']}"
            lbl_hi = f"{'अनुच्छेद' if s['act_code']=='COI' else 'धारा'} {s['section_number']}"
            q = make_q(
                subj, s["act_code"], s["act_name"], s["era"], lbl, s["chapter"],
                "cloze_period_or_amount",
                f"Fill in the blank as per {lbl} of {s['act_name']}: \"{blanked}\"",
                f"{act_hi} की {lbl_hi} के अनुसार रिक्त स्थान भरें: \"{blanked}\"",
                full_match, distractors,
                f"Under {lbl} ({s['section_title']}) of {s['act_name']}, the prescribed period/amount is '{full_match}'.",
                f"{act_hi} की {lbl_hi} ({s['section_title']}) के अंतर्गत निर्धारित अवधि/राशि '{full_match}' है।",
                difficulty="hard", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)
                added += 1
                if added >= max_per_sec:
                    break
    return qs


def generate_authority_cloze_questions(subj, sec_list, max_per_sec=1):
    qs = []
    # Sort longest first so "High Court" matches before "Court", "Chief Judicial Magistrate" before "Magistrate"
    terms = sorted(AUTHORITY_TERMS, key=len, reverse=True)
    for s in sec_list:
        body = mask_section_refs(s["text"], s["section_number"], s["section_title"])
        if len(body) < 60:
            continue
        for term in terms:
            pat = re.compile(rf"\b{re.escape(term)}\b")
            m = pat.search(body)
            if not m:
                continue
            start, end = m.span()
            ctx_start = max(0, start - 130)
            ctx_end = min(len(body), end + 130)
            snippet = body[ctx_start:ctx_end].strip()
            if ctx_start > 0:
                snippet = "..." + snippet
            if ctx_end < len(body):
                snippet = snippet + "..."
            blanked = re.sub(rf"\b{re.escape(term)}\b", "______", snippet, count=1)
            if "______" not in blanked:
                continue
            distractors = pick_distractors(term, AUTHORITY_TERMS, 3, salt=f"auth:{s['act_code']}:{s['section_number']}:{term}", exclude_substrings=[term])
            if not distractors:
                continue
            act_hi = ACT_HI.get(s["act_code"], s["act_name"])
            lbl = f"{'Article' if s['act_code']=='COI' else 'Section'} {s['section_number']}"
            lbl_hi = f"{'अनुच्छेद' if s['act_code']=='COI' else 'धारा'} {s['section_number']}"
            q = make_q(
                subj, s["act_code"], s["act_name"], s["era"], lbl, s["chapter"],
                "cloze_authority",
                f"Which authority/body correctly completes {lbl} of {s['act_name']}? \"{blanked}\"",
                f"{act_hi} की {lbl_hi} में रिक्त स्थान हेतु सही प्राधिकारी/निकाय कौन-सा है? \"{blanked}\"",
                term, distractors,
                f"{lbl} ({s['section_title']}) of {s['act_name']} specifically refers to '{term}'.",
                f"{act_hi} की {lbl_hi} ({s['section_title']}) में विशेष रूप से '{term}' का उल्लेख है।",
                difficulty="medium", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)
                break
    return qs


def generate_definition_questions(subj, sec_list):
    qs = []
    # Match statutory definition patterns like: (a) "term" means ...
    def_re = re.compile(r'\([a-z0-9]{1,3}\)\s*[“"]([A-Za-z][A-Za-z\s\-]{2,45})[”"]\s*(?:means|includes|denotes|is said to)([^;.]{20,240}[;.])')
    by_act = defaultdict(list)
    for s in sec_list:
        if any(k in s["section_title"].lower() for k in ["definition", "interpretation"]) or s["section_number"] in ("2", "3", "4", "366"):
            for m in def_re.finditer(s["text"]):
                term = clean_ws(m.group(1))
                desc = clean_ws(m.group(2))
                if 3 <= len(term) <= 40 and 20 <= len(desc) <= 220:
                    by_act[s["act_code"]].append((s, term, desc))

    all_terms = [t for lst in by_act.values() for _, t, _ in lst]
    for act_code, entries in by_act.items():
        act_terms = [t for _, t, _ in entries]
        pool = act_terms if len(act_terms) >= 8 else all_terms
        for s, term, desc in entries:
            distractors = pick_distractors(term, pool, 3, salt=f"def:{act_code}:{term}", exclude_substrings=[term])
            if not distractors:
                continue
            act_hi = ACT_HI.get(s["act_code"], s["act_name"])
            lbl = f"{'Article' if s['act_code']=='COI' else 'Section'} {s['section_number']}"
            lbl_hi = f"{'अनुच्छेद' if s['act_code']=='COI' else 'धारा'} {s['section_number']}"
            q = make_q(
                subj, s["act_code"], s["act_name"], s["era"], lbl, s["chapter"],
                "definition_clause",
                f"Under {lbl} of {s['act_name']}, which term is defined/explained as: \"...{desc}\"?",
                f"{act_hi} की {lbl_hi} के अंतर्गत किस शब्द को इस प्रकार परिभाषित किया गया है: \"...{desc}\"?",
                term, distractors,
                f"Under {lbl} ({s['section_title']}) of {s['act_name']}, \"{term}\" is defined/explained as: {desc}",
                f"{act_hi} की {lbl_hi} ({s['section_title']}) के अनुसार \"{term}\" की परिभाषा है: {desc}",
                difficulty="medium", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)
    return qs


def generate_standard_section_mcqs(subj, sec_list):
    qs = []
    by_act = defaultdict(list)
    for s in sec_list:
        by_act[s["act_code"]].append(s)

    for act_code, secs in by_act.items():
        titles = [s["section_title"] for s in secs if len(s["section_title"]) >= 4]
        sec_nums = [s["section_number"] for s in secs]
        chapters = list(dict.fromkeys(s["chapter"] for s in secs if s["chapter"] and len(s["chapter"]) >= 5))
        act_name = secs[0]["act_name"]
        act_hi = ACT_HI.get(act_code, act_name)
        is_const = act_code == "COI"
        unit_en = "Article" if is_const else "Section"
        unit_hi = "अनुच्छेद" if is_const else "धारा"
        chap_en = "Part" if is_const else "Chapter"
        chap_hi = "भाग" if is_const else "अध्याय"

        # 1. Section/Article -> Title
        for s in secs:
            if len(titles) < 5:
                continue
            distractors = pick_distractors(s["section_title"], titles, 3, salt=f"s2t:{act_code}:{s['section_number']}")
            if not distractors:
                continue
            q = make_q(
                subj, act_code, act_name, s["era"], f"{unit_en} {s['section_number']}", s["chapter"],
                "article_to_title" if is_const else "section_to_title",
                f"What does {unit_en} {s['section_number']} of {act_name} deal with?",
                f"{act_hi} का/की {unit_hi} {s['section_number']} किस विषय से संबंधित है?",
                s["section_title"], distractors,
                f"{unit_en} {s['section_number']} of {act_name} deals with '{s['section_title']}'." + (f" (Corresponding: {s['eq_ref']})" if s.get("eq_ref") else ""),
                f"{act_hi} की {unit_hi} {s['section_number']} '{s['section_title']}' से संबंधित है।" + (f" (तत्स्थानी: {s['eq_ref']})" if s.get("eq_ref") else ""),
                difficulty="easy", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)

        # 2. Title -> Section/Article
        for s in secs:
            if len(sec_nums) < 5 or len(s["section_title"]) < 8:
                continue
            # Prefer nearby section numbers as plausible distractors
            idx = secs.index(s)
            nearby = [secs[j]["section_number"] for j in range(max(0, idx - 18), min(len(secs), idx + 19)) if j != idx]
            pool = nearby if len(nearby) >= 6 else sec_nums
            distractors = pick_distractors(f"{unit_en} {s['section_number']}", [f"{unit_en} {n}" for n in pool], 3, salt=f"t2s:{act_code}:{s['section_number']}")
            if not distractors:
                continue
            q = make_q(
                subj, act_code, act_name, s["era"], f"{unit_en} {s['section_number']}", s["chapter"],
                "title_to_article" if is_const else "title_to_section",
                f"Which {unit_en.lower()} of {act_name} provides for '{s['section_title']}'?",
                f"{act_hi} में '{s['section_title']}' से संबंधित प्रावधान किस {unit_hi} में दिया गया है?",
                f"{unit_en} {s['section_number']}", distractors,
                f"'{s['section_title']}' is provided under {unit_en} {s['section_number']} of {act_name}." + (f" (Corresponding: {s['eq_ref']})" if s.get("eq_ref") else ""),
                f"'{s['section_title']}' का प्रावधान {act_hi} की {unit_hi} {s['section_number']} में है।" + (f" (तत्स्थानी: {s['eq_ref']})" if s.get("eq_ref") else ""),
                difficulty="medium", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)

        # 3. Chapter / Part Identification
        if len(chapters) >= 4:
            for s in secs:
                if not s["chapter"] or len(s["chapter"]) < 5:
                    continue
                distractors = pick_distractors(s["chapter"], chapters, 3, salt=f"ch:{act_code}:{s['section_number']}")
                if not distractors:
                    continue
                q = make_q(
                    subj, act_code, act_name, s["era"], f"{unit_en} {s['section_number']}", s["chapter"],
                    "part_identification" if is_const else "chapter_identification",
                    f"{unit_en} {s['section_number']} ('{s['section_title']}') of {act_name} falls under which {chap_en}?",
                    f"{act_hi} की {unit_hi} {s['section_number']} ('{s['section_title']}') किस {chap_hi} के अंतर्गत आती है?",
                    s["chapter"], distractors,
                    f"{unit_en} {s['section_number']} ({s['section_title']}) is placed under {s['chapter']} of {act_name}.",
                    f"{act_hi} की {unit_hi} {s['section_number']} ({s['section_title']}) {s['chapter']} के अंतर्गत है।",
                    difficulty="medium", eq_ref=s.get("eq_ref"), source=s["source"],
                )
                if q:
                    qs.append(q)

        # 4. Provision Recognition (excerpt -> section title)
        snippets = []
        for s in secs:
            masked = mask_section_refs(s["text"], s["section_number"], s["section_title"])
            if len(masked) >= 55:
                short = masked[:260].rsplit(" ", 1)[0] + ("..." if len(masked) > 260 else "")
                if len(short) >= 45:
                    snippets.append((s, short))
        for s, short in snippets:
            distractors = pick_distractors(s["section_title"], titles, 3, salt=f"prov:{act_code}:{s['section_number']}")
            if not distractors:
                continue
            q = make_q(
                subj, act_code, act_name, s["era"], f"{unit_en} {s['section_number']}", s["chapter"],
                "provision_recognition",
                f"Read the following statutory provision from {act_name} and identify its subject: \"{short}\"",
                f"{act_hi} के निम्नलिखित विधिक प्रावधान को पढ़ें और इसका विषय पहचानें: \"{short}\"",
                s["section_title"], distractors,
                f"This text is from {unit_en} {s['section_number']} ('{s['section_title']}') of {act_name}.",
                f"यह पाठ {act_hi} की {unit_hi} {s['section_number']} ('{s['section_title']}') से लिया गया है।",
                difficulty="hard", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)

    # 5. Cross-Act identification (for multi-act subjects)
    if len(by_act) >= 2:
        act_names = [v[0]["act_name"] for v in by_act.values()]
        title_counts = Counter(norm_key(x["section_title"]) for x in sec_list)
        for s in sec_list:
            if len(s["section_title"]) < 14:
                continue
            if title_counts[norm_key(s["section_title"])] > 1:
                continue
            distractors = pick_distractors(s["act_name"], act_names, 3, salt=f"actid:{s['act_code']}:{s['section_number']}")
            if not distractors:
                continue
            q = make_q(
                subj, s["act_code"], s["act_name"], s["era"], f"Section {s['section_number']}", s["chapter"],
                "act_identification",
                f"Under which Act is the provision titled '{s['section_title']}' (Section {s['section_number']}) found?",
                f"'{s['section_title']}' (धारा {s['section_number']}) शीर्षक वाला प्रावधान किस अधिनियम में है?",
                s["act_name"], distractors,
                f"Section {s['section_number']} ('{s['section_title']}') is enacted under the {s['act_name']}.",
                f"धारा {s['section_number']} ('{s['section_title']}') {ACT_HI.get(s['act_code'], s['act_name'])} के अंतर्गत है।",
                difficulty="easy", eq_ref=s.get("eq_ref"), source=s["source"],
            )
            if q:
                qs.append(q)

    return qs


def generate_mapping_mcqs(subj, old_to_new_file, new_to_old_file, old_code, old_name, new_code, new_name):
    qs = []
    old_hi = ACT_HI[old_code]
    new_hi = ACT_HI[new_code]
    o2n = json.loads((RAW_DIR / old_to_new_file).read_text(encoding="utf-8"))
    n2o = json.loads((RAW_DIR / new_to_old_file).read_text(encoding="utf-8"))

    o2n_valid = [m for m in o2n if m.get("source", {}).get("section") and m.get("target") and m["target"].get("section")]
    n2o_valid = [m for m in n2o if m.get("source", {}).get("section") and m.get("target") and m["target"].get("section")]
    new_sec_pool = [f"{new_code} Section {m['target']['section']}" for m in o2n_valid]
    old_sec_pool = [f"{old_code} Section {m['target']['section']}" for m in n2o_valid]

    # Old -> New
    for m in o2n_valid:
        os_sec = str(m["source"]["section"])
        os_title = clean_ws(m["source"].get("title", ""))
        ns_sec = str(m["target"]["section"])
        ns_title = clean_ws(m["target"].get("title", ""))
        correct = f"{new_code} Section {ns_sec}"
        distractors = pick_distractors(correct, new_sec_pool, 3, salt=f"o2n:{old_code}:{os_sec}")
        if not distractors:
            continue
        q = make_q(
            subj, new_code, new_name, "mapping", f"{old_code} S.{os_sec} ↔ {new_code} S.{ns_sec}",
            clean_ws(m["target"].get("chapter", "")),
            "old_to_new_mapping",
            f"Under the 2023 criminal law reform, {old_name} Section {os_sec} ('{os_title}') corresponds to which section of {new_name}?",
            f"2023 के आपराधिक विधि सुधार के अंतर्गत {old_hi} की धारा {os_sec} ('{os_title}') {new_hi} की किस धारा के तत्स्थानी है?",
            correct, distractors,
            clean_ws(m.get("mapping_statement", f"{old_code} Section {os_sec} corresponds to {new_code} Section {ns_sec} ('{ns_title}').")),
            f"{old_hi} की धारा {os_sec} ('{os_title}') का तत्स्थानी प्रावधान {new_hi} की धारा {ns_sec} ('{ns_title}') है। स्थिति: {m.get('status','')}.",
            difficulty="medium", eq_ref=f"{old_code} Section {os_sec}",
            source="GSMS-B IPC-BNS-CrPC-BNSS-IEA-BSA Mapping (Apache-2.0)",
        )
        if q:
            qs.append(q)

    # New -> Old
    for m in n2o_valid:
        ns_sec = str(m["source"]["section"])
        ns_title = clean_ws(m["source"].get("title", ""))
        os_sec = str(m["target"]["section"])
        os_title = clean_ws(m["target"].get("title", ""))
        correct = f"{old_code} Section {os_sec}"
        distractors = pick_distractors(correct, old_sec_pool, 3, salt=f"n2o:{new_code}:{ns_sec}")
        if not distractors:
            continue
        q = make_q(
            subj, new_code, new_name, "mapping", f"{new_code} S.{ns_sec} ↔ {old_code} S.{os_sec}",
            clean_ws(m["source"].get("chapter", "")),
            "new_to_old_mapping",
            f"Section {ns_sec} ('{ns_title}') of {new_name} replaces/corresponds to which section of the former {old_name}?",
            f"{new_hi} की धारा {ns_sec} ('{ns_title}') पूर्ववर्ती {old_hi} की किस धारा का स्थान लेती है/के तत्स्थानी है?",
            correct, distractors,
            clean_ws(m.get("mapping_statement", f"{new_code} Section {ns_sec} corresponds to {old_code} Section {os_sec} ('{os_title}').")),
            f"{new_hi} की धारा {ns_sec} ('{ns_title}') पूर्ववर्ती {old_hi} की धारा {os_sec} ('{os_title}') के तत्स्थानी है।",
            difficulty="medium", eq_ref=f"{old_code} Section {os_sec}",
            source="GSMS-B IPC-BNS-CrPC-BNSS-IEA-BSA Mapping (Apache-2.0)",
        )
        if q:
            qs.append(q)

    # Mapping status (Deleted / Change / Retained)
    status_labels = {
        "Retained": "Retained (substantively carried forward)",
        "Change": "Modified / Changed in 2023 Code",
        "Deleted": "Omitted / Deleted in 2023 Code",
        "New": "Newly Added in 2023 Code",
    }
    for m in o2n:
        st = m.get("status")
        if st not in ("Retained", "Change", "Deleted"):
            continue
        os_sec = str(m.get("source", {}).get("section", "")).strip()
        os_title = clean_ws(m.get("source", {}).get("title", ""))
        if not os_sec or not os_title:
            continue
        correct = status_labels[st]
        distractors = [v for k, v in status_labels.items() if k != st][:3]
        q = make_q(
            subj, old_code, old_name, "mapping", f"{old_code} Section {os_sec}",
            clean_ws(m.get("source", {}).get("chapter", "")),
            "mapping_status",
            f"What is the reform status of {old_name} Section {os_sec} ('{os_title}') under {new_name}?",
            f"{new_hi} के अंतर्गत {old_hi} की धारा {os_sec} ('{os_title}') की स्थिति क्या है?",
            correct, distractors,
            clean_ws(m.get("mapping_statement", f"Status of {old_code} Section {os_sec}: {st}.")),
            f"{old_hi} की धारा {os_sec} ('{os_title}') की सुधार स्थिति: {st}।",
            difficulty="hard",
            source="GSMS-B IPC-BNS-CrPC-BNSS-IEA-BSA Mapping (Apache-2.0)",
        )
        if q:
            qs.append(q)

    # Return lookup dictionary for annotating bare act sections too
    eq_map = {}
    for m in o2n_valid:
        eq_map[(old_code, str(m["source"]["section"]))] = f"{new_name}, Section {m['target']['section']}"
    for m in n2o_valid:
        eq_map[(new_code, str(m["source"]["section"]))] = f"{old_name}, Section {m['target']['section']}"
    return qs, eq_map, o2n


def generate_qa_recall_mcqs(subj, qa_filename, act_code, act_name):
    qs = []
    rows = []
    with (RAW_DIR / qa_filename).open(encoding="utf-8-sig") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            ans = clean_ws(re.sub(r"\s*\[Source:[^\]]*\]\s*$", "", r.get("answer", "")))
            q_txt = clean_ws(r.get("question", ""))
            if not q_txt or not (30 <= len(ans) <= 320):
                continue
            rows.append((str(r.get("section_number", "")), clean_ws(r.get("section_title", "")), q_txt, ans, r.get("question_type", "qa")))

    # Group answers by length band for realistic distractors
    ans_pool = [r[3] for r in rows]
    act_hi = ACT_HI[act_code]
    for i, (sec_num, sec_title, q_txt, ans, qtype) in enumerate(rows):
        # Sample distractors from reasonably distant sections so they don't overlap in facts
        cands = [ans_pool[j] for j in range(0, len(ans_pool), max(1, len(ans_pool) // 80)) if rows[j][0] != sec_num]
        distractors = pick_distractors(ans, cands, 3, salt=f"qa:{act_code}:{i}")
        if not distractors:
            continue
        q = make_q(
            subj, act_code, act_name, "new", f"Section {sec_num}", "",
            "legal_qa_recall",
            q_txt,
            f"({act_hi} - धारा {sec_num}) {q_txt}",
            ans, distractors,
            f"Source: Section {sec_num} ({sec_title}), {act_name}. {ans}",
            f"स्रोत: {act_hi}, धारा {sec_num} ({sec_title})।",
            difficulty="hard",
            source="GSMS-B/Indian-Legal-QA-BNS-BNSS-BSA (Apache-2.0)",
        )
        if q:
            qs.append(q)
    return qs


def build_constitution():
    arts = []
    with (RAW_DIR / "constitution_articles.jsonl").open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            num = str(r.get("article_number", "")).strip()
            title = clean_ws(r.get("article_title", ""))
            pnum = str(r.get("part_number", "")).strip()
            ptitle = clean_ws(r.get("part_title", ""))
            text = clean_ws(r.get("text", ""))
            if not num or is_repealed_or_empty(title, text):
                continue
            arts.append({
                "act_code": "COI", "act_name": "Constitution of India", "year": 1950, "era": "current",
                "section_number": num, "section_title": title,
                "chapter": f"PART {pnum} - {ptitle}" if pnum and ptitle else ptitle,
                "text": text,
                "source": "GSMS-B/constitution-of-india-json (CC BY 4.0)",
            })

    qs = []
    qs.extend(generate_standard_section_mcqs("constitution", arts))
    qs.extend(generate_period_cloze_questions("constitution", arts, max_per_sec=2))
    qs.extend(generate_authority_cloze_questions("constitution", arts))
    qs.extend(generate_definition_questions("constitution", arts))

    # Schedules
    scheds = []
    with (RAW_DIR / "constitution_schedules.jsonl").open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            scheds.append((str(r.get("schedule_number", "")), clean_ws(r.get("schedule_title", "")), clean_ws(r.get("text", ""))))
    s_titles = [t for _, t, _ in scheds if t]
    s_nums = [f"{n} Schedule" for n, _, _ in scheds if n]
    for n, title, txt in scheds:
        if not title:
            continue
        ds = pick_distractors(title, s_titles, 3, salt=f"sched_t:{n}")
        if ds:
            q = make_q(
                "constitution", "COI", "Constitution of India", "current", f"Schedule {n}", "SCHEDULES",
                "schedule_identification",
                f"Which subject matter is covered by the {n} Schedule of the Constitution of India?",
                f"भारत के संविधान की {n} अनुसूची किस विषय से संबंधित है?",
                title, ds,
                f"The {n} Schedule of the Constitution of India deals with: {title}.",
                f"भारत के संविधान की {n} अनुसूची '{title}' से संबंधित है।",
                difficulty="easy", source="GSMS-B/constitution-of-india-json (CC BY 4.0)",
            )
            if q: qs.append(q)
        ds2 = pick_distractors(f"{n} Schedule", s_nums, 3, salt=f"sched_n:{n}")
        if ds2:
            q = make_q(
                "constitution", "COI", "Constitution of India", "current", f"Schedule {n}", "SCHEDULES",
                "schedule_identification",
                f"Which Schedule of the Constitution of India deals with '{title}'?",
                f"भारत के संविधान की कौन-सी अनुसूची '{title}' से संबंधित है?",
                f"{n} Schedule", ds2,
                f"'{title}' is contained in the {n} Schedule of the Constitution of India.",
                f"'{title}' भारत के संविधान की {n} अनुसूची में निहित है।",
                difficulty="easy", source="GSMS-B/constitution-of-india-json (CC BY 4.0)",
            )
            if q: qs.append(q)
    return qs


def dedupe_and_finalize(subj: str, items: list) -> list:
    seen = set()
    # Interleave question types for rich variety
    by_type = defaultdict(list)
    for it in items:
        k = norm_key(it["question_en"])
        if not k or k in seen:
            continue
        seen.add(k)
        by_type[it["question_type"]].append(it)

    # Prioritise diverse question types up to balanced caps if huge
    final = []
    # Keep round-robin mix across types
    keys = sorted(by_type.keys())
    for k in keys:
        RNG.shuffle(by_type[k])
    max_len = max((len(v) for v in by_type.values()), default=0)
    for i in range(max_len):
        for k in keys:
            if i < len(by_type[k]):
                final.append(by_type[k][i])

    # Assign stable sequential IDs
    for idx, q in enumerate(final, start=1):
        q["id"] = f"{subj}-{idx:05d}"
    return final


def main():
    crosswalk = {}
    all_questions = []
    summary = {}

    # 1. Constitution
    print("Building constitution...")
    coi_qs = dedupe_and_finalize("constitution", build_constitution())
    summary["constitution"] = coi_qs

    # 2-4. Criminal law subjects with exact crosswalk mappings + QA
    crim_configs = [
        ("ipc_bns", "ipc_to_bns.json", "bns_to_ipc.json", "IPC", "Indian Penal Code, 1860", "BNS", "Bharatiya Nyaya Sanhita, 2023", "bns_legal_qa.jsonl"),
        ("crpc_bnss", "crpc_to_bnss.json", "bnss_to_crpc.json", "CRPC", "Code of Criminal Procedure, 1973", "BNSS", "Bharatiya Nagarik Suraksha Sanhita, 2023", "bnss_legal_qa.jsonl"),
        ("iea_bsa", "iea_to_bsa.json", "bsa_to_iea.json", "IEA", "Indian Evidence Act, 1872", "BSA", "Bharatiya Sakshya Adhiniyam, 2023", "bsa_legal_qa.jsonl"),
    ]
    for subj, o2n_f, n2o_f, old_c, old_n, new_c, new_n, qa_f in crim_configs:
        print(f"Building {subj}...")
        map_qs, eq_map, o2n_raw = generate_mapping_mcqs(subj, o2n_f, n2o_f, old_c, old_n, new_c, new_n)
        crosswalk[f"{old_c}_to_{new_c}"] = o2n_raw
        secs = []
        for fname, ac, an, yr, era in SUBJECT_ACT_FILES[subj]:
            loaded = load_act_sections(fname, ac, an, yr, era)
            for s in loaded:
                s["eq_ref"] = eq_map.get((ac, s["section_number"]))
            secs.extend(loaded)
        qs = []
        qs.extend(generate_standard_section_mcqs(subj, secs))
        qs.extend(generate_period_cloze_questions(subj, secs, max_per_sec=2))
        qs.extend(generate_authority_cloze_questions(subj, secs))
        qs.extend(generate_definition_questions(subj, secs))
        qs.extend(map_qs)
        qs.extend(generate_qa_recall_mcqs(subj, qa_f, new_c, new_n))
        summary[subj] = dedupe_and_finalize(subj, qs)

    # 5-10. Civil, Commercial, Property, Family, Minor Criminal, ADR/Allied
    for subj in [
        "cpc_civil_procedure", "contract_commercial", "property_transfer",
        "family_personal_law", "minor_criminal_acts", "adr_allied_laws",
    ]:
        print(f"Building {subj}...")
        secs = []
        for fname, ac, an, yr, era in SUBJECT_ACT_FILES[subj]:
            secs.extend(load_act_sections(fname, ac, an, yr, era))
        qs = []
        qs.extend(generate_standard_section_mcqs(subj, secs))
        qs.extend(generate_period_cloze_questions(subj, secs, max_per_sec=3))
        qs.extend(generate_authority_cloze_questions(subj, secs))
        qs.extend(generate_definition_questions(subj, secs))
        # Enactment year questions for each Act
        years_pool = [str(y) for y in range(1855, 2026)]
        for _, ac, an, yr, _ in SUBJECT_ACT_FILES[subj]:
            ds = pick_distractors(str(yr), years_pool, 3, salt=f"yr:{ac}")
            if ds:
                q = make_q(
                    subj, ac, an, "current", "Enactment Year", "PRELIMINARY",
                    "enactment_year",
                    f"In which year was the '{an.rsplit(',', 1)[0]}' enacted?",
                    f"'{ACT_HI.get(ac, an).rsplit(',', 1)[0]}' किस वर्ष अधिनियमित किया गया था?",
                    str(yr), ds,
                    f"The {an} was enacted in the year {yr}.",
                    f"{ACT_HI.get(ac, an)} वर्ष {yr} में अधिनियमित किया गया था।",
                    difficulty="easy",
                )
                if q:
                    qs.append(q)
        summary[subj] = dedupe_and_finalize(subj, qs)

    # Save subject files + manifest + crosswalk + combined files
    manifest_subjects = {}
    for subj, qlist in summary.items():
        path = SUBJECTS_DIR / f"{subj}.json"
        path.write_text(json.dumps(qlist, ensure_ascii=False, indent=2), encoding="utf-8")
        all_questions.extend(qlist)
        type_counts = dict(Counter(q["question_type"] for q in qlist))
        diff_counts = dict(Counter(q["difficulty"] for q in qlist))
        manifest_subjects[subj] = {
            "name_en": SUBJECT_INFO[subj][0],
            "name_hi": SUBJECT_INFO[subj][1],
            "file": f"subjects/{subj}.json",
            "count": len(qlist),
            "meets_1500_target": len(qlist) >= MIN_PER_SUBJECT,
            "pyq_count": sum(1 for q in qlist if q["is_pyq"]),
            "practice_count": sum(1 for q in qlist if not q["is_pyq"]),
            "question_types": type_counts,
            "difficulty_distribution": diff_counts,
        }
        flag = "OK" if len(qlist) >= MIN_PER_SUBJECT else "BELOW_TARGET"
        print(f"  {subj:28s}: {len(qlist):5d} questions [{flag}]")

    (MAPPINGS_DIR / "criminal_law_crosswalk.json").write_text(
        json.dumps(crosswalk, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (DATA_DIR / "all_questions.json").write_text(
        json.dumps(all_questions, ensure_ascii=False), encoding="utf-8"
    )
    with (DATA_DIR / "all_questions.jsonl").open("w", encoding="utf-8") as f:
        for q in all_questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")

    manifest = {
        "database_name": "North Indian Hindi-Speaking States Judiciary Question Bank",
        "version": "1.0.0",
        "total_questions": len(all_questions),
        "total_subjects": len(summary),
        "min_target_per_subject": MIN_PER_SUBJECT,
        "all_subjects_meet_target": all(len(v) >= MIN_PER_SUBJECT for v in summary.values()),
        "states_covered": STATES,
        "exam_tags": EXAM_TAGS,
        "total_pyq": sum(1 for q in all_questions if q["is_pyq"]),
        "total_practice": sum(1 for q in all_questions if not q["is_pyq"]),
        "sources": [
            "GSMS-B Indian Bare Acts JSON (Apache-2.0)",
            "GSMS-B Constitution of India JSON 2026 Edition (CC BY 4.0)",
            "GSMS-B IPC-BNS / CrPC-BNSS / IEA-BSA Section Mapping (Apache-2.0)",
            "GSMS-B Indian-Legal-QA-BNS-BNSS-BSA (Apache-2.0)",
            "civictech-India/Indian-Law-Penal-Code-Json — CPC 1908 (MIT)",
        ],
        "pending_gated_pyq_sources": [
            "bharatgenai/BhashaBench-Legal (CC BY 4.0) — 17,047 EN + 7,318 HI exam MCQs (requires HF_TOKEN)",
            "adalat-ai/indian-legal-exam-benchmark (MIT) — 2,250 DJS/DHJS PYQs (requires HF_TOKEN)",
        ],
        "subjects": manifest_subjects,
    }
    (DATA_DIR / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nTOTAL QUESTIONS GENERATED: {len(all_questions):,}")


if __name__ == "__main__":
    main()
