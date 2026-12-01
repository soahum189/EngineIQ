"""Smoke check: verify every data file and figure used by the EngineIQ UI is readable."""
from __future__ import annotations

import sys

from engineiq.dashboard import data_access as da


def main() -> int:
    rows = da.verify_all_ui_files()
    missing = 0
    for r in rows:
        rel = r["rel_path"]
        if not r["exists"]:
            print(f"MISSING {rel} ({r['abs_path']})")
            missing += 1
            continue
        p = da.REPO_ROOT / rel
        if rel.endswith(".csv"):
            res = da.read_csv_safe(p)
        elif rel.endswith(".json"):
            res = da.read_json_safe(p)
        elif rel.endswith(".yaml"):
            res = da.read_yaml_safe(p)
        elif rel.endswith(".jsonl"):
            res = da.read_jsonl_safe(p)
        elif rel.endswith(".md"):
            res = da.read_text_utf8_fallback(p)
        else:
            res = da.LoadResult(p.read_bytes(), None, p)
        if not res.ok:
            print(f"ERROR   {rel}: {res.error}")
            missing += 1
        else:
            print(f"OK      {rel} ({r['size_bytes']} bytes, {r['mtime_utc']})")

    kb = da.load_kb_chunks_safe()
    if kb.ok:
        print(f"OK      KB chunks ({len(kb.data)} chunks)")
    else:
        print(f"MISSING KB chunks: {kb.error}")
        missing += 1

    exps = da.list_saved_explanations()
    print(f"OK      Saved explanations ({len(exps)} files)")
    logs = da.list_training_logs(include_smoke=False)
    print(f"OK      Training logs ({len(logs)} files)")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
