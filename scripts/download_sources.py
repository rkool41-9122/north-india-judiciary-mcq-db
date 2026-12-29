#!/usr/bin/env python3
"""Download open-licensed Indian bare acts, Constitution, and old<->new criminal law mappings."""
import json
import os
import sys
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent.parent / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

GSMS_REPOS = [
    # Criminal Law (Old & New)
    "GSMS-B/indian-law-ipc-indian-penal-code-1860",
    "GSMS-B/indian-law-bns-bharatiya-nyaya-sanhita-2023",
    "GSMS-B/indian-law-crpc-code-of-criminal-procedure-1973",
    "GSMS-B/indian-law-bnss-bharatiya-nagarik-suraksha-sanhita-2023",
    "GSMS-B/indian-law-iea-indian-evidence-act-1872",
    "GSMS-B/indian-law-bsa-bharatiya-sakshya-adhiniyam-2023",
    # Contract & Commercial Law
    "GSMS-B/indian-law-indian-contract-act-1872",
    "GSMS-B/indian-law-sale-of-goods-act-1930",
    "GSMS-B/indian-law-indian-partnership-act-1932",
    "GSMS-B/indian-law-nia-negotiable-instruments-act-1881",
    # Property, Relief, Limitation, Registration, Easements
    "GSMS-B/indian-law-transfer-of-property-act-1882",
    "GSMS-B/indian-law-the-specific-relief-act-1963",
    "GSMS-B/indian-law-limitation-act-1963",
    "GSMS-B/indian-law-registration-act-1908",
    "GSMS-B/indian-law-easements-act-1882",
    # Family & Personal Law
    "GSMS-B/indian-law-hindu-marriage-act-1955",
    "GSMS-B/indian-law-hindu-succession-act-1956",
    "GSMS-B/indian-law-hindu-adoptions-and-maintenance-act-1956",
    "GSMS-B/indian-law-special-marriage-act-1954",
    "GSMS-B/indian-law-indian-succession-act-1925",
    "GSMS-B/indian-law-family-courts-act-1984",
    "GSMS-B/indian-law-guardians-and-wards-act-1890",
    "GSMS-B/indian-law-muslim-women-divorce-act-1986",
    "GSMS-B/indian-law-triple-talaq-act-2019",
    "GSMS-B/indian-law-prohibition-of-child-marriage-act-2006",
    # Minor Criminal Acts (frequently asked in UP/MP/RJ/BR/HR/UK/CG/JH)
    "GSMS-B/indian-law-protection-of-children-from-sexual-offences-act-2012",
    "GSMS-B/indian-law-protection-of-women-from-domestic-violence-act-2005",
    "GSMS-B/indian-law-dowry-prohibition-act-1961",
    "GSMS-B/indian-law-juvenile-justice-care-and-protection-of-children-act-2015",
    "GSMS-B/indian-law-scheduled-castes-and-scheduled-tribes-prevention-of-atrocities-act-1989",
    "GSMS-B/indian-law-arms-act-1959",
    "GSMS-B/indian-law-narcotic-drugs-and-psychotropic-substances-act-1985",
    "GSMS-B/indian-law-prevention-of-corruption-act-1988",
    "GSMS-B/indian-law-contempt-of-courts-act-1971",
    "GSMS-B/indian-law-legal-services-authorities-act-1987",
    "GSMS-B/indian-law-administrative-tribunals-act-1985",
    "GSMS-B/indian-law-advocates-act-1961",
    # ADR, Commercial Courts, Consumer, Misc Judiciary Acts
    "GSMS-B/indian-law-the-arbitration-and-conciliation-act-1996",
    "GSMS-B/indian-law-commercial-courts-act-2015",
    "GSMS-B/indian-law-the-consumer-protection-act-2019",
    "GSMS-B/indian-law-indian-stamp-act-1899",
    "GSMS-B/indian-law-protection-of-human-rights-act-1993",
    "GSMS-B/indian-law-right-to-information-act-2005",
    "GSMS-B/indian-law-the-information-technology-act-2000",
    "GSMS-B/indian-law-protection-of-civil-rights-act-1955",
]

EXTRA_FILES = {
    "constitution_articles.jsonl": "https://huggingface.co/datasets/GSMS-B/constitution-of-india-json/resolve/main/articles.jsonl",
    "constitution_schedules.jsonl": "https://huggingface.co/datasets/GSMS-B/constitution-of-india-json/resolve/main/schedules.jsonl",
    "ipc_to_bns.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/ipc_to_bns.json",
    "bns_to_ipc.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/bns_to_ipc.json",
    "crpc_to_bnss.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/crpc_to_bnss.json",
    "bnss_to_crpc.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/bnss_to_crpc.json",
    "iea_to_bsa.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/iea_to_bsa.json",
    "bsa_to_iea.json": "https://huggingface.co/datasets/GSMS-B/ipc-bns-crpc-bnss-iea-bsa-respective-old-new-sections-mapping/resolve/main/bsa_to_iea.json",
    "bns_legal_qa.jsonl": "https://huggingface.co/datasets/GSMS-B/Indian-Legal-QA-BNS-BNSS-BSA/resolve/main/bns_legal_qa.jsonl",
    "bnss_legal_qa.jsonl": "https://huggingface.co/datasets/GSMS-B/Indian-Legal-QA-BNS-BNSS-BSA/resolve/main/bnss_legal_qa.jsonl",
    "bsa_legal_qa.jsonl": "https://huggingface.co/datasets/GSMS-B/Indian-Legal-QA-BNS-BNSS-BSA/resolve/main/bsa_legal_qa.jsonl",
    "cpc.json": "https://raw.githubusercontent.com/civictech-India/Indian-Law-Penal-Code-Json/master/cpc.json",
}


def fetch(url: str, dest: Path) -> bool:
    if dest.exists() and dest.stat().st_size > 100:
        return True
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "judiciary-db-builder/1.0"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
        dest.write_bytes(data)
        return True
    except Exception as e:
        print(f"  FAILED {url}: {e}", file=sys.stderr)
        return False


def main():
    ok, fail = 0, 0
    print(f"Downloading {len(EXTRA_FILES)} core files...")
    for fname, url in EXTRA_FILES.items():
        dest = RAW_DIR / fname
        if fetch(url, dest):
            print(f"  OK {fname} ({dest.stat().st_size:,} bytes)")
            ok += 1
        else:
            fail += 1

    print(f"\nDownloading {len(GSMS_REPOS)} GSMS-B statutory JSON acts...")
    acts_dir = RAW_DIR / "acts"
    acts_dir.mkdir(exist_ok=True)
    for repo in GSMS_REPOS:
        short = repo.split("/")[1].replace("indian-law-", "")
        dest = acts_dir / f"{short}.json"
        if dest.exists() and dest.stat().st_size > 100:
            ok += 1
            continue
        try:
            api_url = f"https://huggingface.co/api/datasets/{repo}"
            req = urllib.request.Request(api_url, headers={"User-Agent": "judiciary-db-builder/1.0"})
            with urllib.request.urlopen(req, timeout=20) as resp:
                meta = json.loads(resp.read().decode("utf-8"))
            json_files = [s["rfilename"] for s in meta.get("siblings", []) if s["rfilename"].endswith(".json")]
            if not json_files:
                print(f"  SKIP {repo}: no .json file")
                fail += 1
                continue
            target_file = json_files[0]
            dl_url = f"https://huggingface.co/datasets/{repo}/resolve/main/{target_file}"
            if fetch(dl_url, dest):
                print(f"  OK {short}.json ({dest.stat().st_size:,} bytes)")
                ok += 1
            else:
                fail += 1
        except Exception as e:
            print(f"  FAILED meta {repo}: {e}", file=sys.stderr)
            fail += 1

    print(f"\nDone: {ok} succeeded, {fail} failed.")
    if fail > 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
