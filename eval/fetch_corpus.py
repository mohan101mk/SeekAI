"""
Ensure the evaluation corpus listed in a manifest is present and matches its SHA-256
(committed PDFs live under eval/corpus/files/<id>/).

Each file goes into its own folder under eval/corpus/files/<id>/, is size-capped, must be a
PDF, and is checked against the SHA-256 recorded in the manifest. A file that is already
present (e.g. checked out from git) is verified without network access; a missing file is
downloaded from its URL. On the first download the hash is written back to the manifest so
later runs are reproducible.

Usage:
  python eval/fetch_corpus.py eval/corpus/rera.manifest.json
"""

import hashlib
import json
import os
import sys
import urllib.request

MAX_BYTES = 25 * 1024 * 1024


def fetch(url: str, dest: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (seekai-eval)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError(f"larger than {MAX_BYTES // 1024 // 1024} MB, refusing")
    if not data.startswith(b"%PDF"):
        raise ValueError("response is not a PDF")
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with open(dest, "wb") as f:
        f.write(data)
    return hashlib.sha256(data).hexdigest()


def main(manifest_path: str) -> int:
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    base = os.path.dirname(os.path.abspath(manifest_path))
    changed = False
    failed = 0
    for doc in manifest["docs"]:
        if not doc.get("url"):
            continue
        dest = os.path.join(base, doc["file"])
        if os.path.exists(dest):
            with open(dest, "rb") as f:
                digest = hashlib.sha256(f.read()).hexdigest()
            status = "present"
        else:
            try:
                digest = fetch(doc["url"], dest)
            except Exception as exc:
                print(f"  ✗ {doc['id']}: {exc}")
                failed += 1
                continue
            status = "downloaded"
        if doc.get("sha256") and doc["sha256"] != digest:
            print(f"  ✗ {doc['id']}: checksum mismatch (expected {doc['sha256'][:12]}…, got {digest[:12]}…)")
            if status == "downloaded":
                os.remove(dest)  # never keep a file that doesn't match the recorded corpus
            failed += 1
            continue
        if not doc.get("sha256"):
            doc["sha256"] = digest
            changed = True
        size = os.path.getsize(dest) / 1024
        print(f"  ✓ {doc['id']}: {status}, {size:,.0f} KB, sha256 {digest[:12]}…")
    if changed:
        with open(manifest_path, "w", encoding="utf-8") as f:
            json.dump(manifest, f, indent=2, ensure_ascii=False)
            f.write("\n")
        print("Recorded new checksums in the manifest.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "eval/corpus/rera.manifest.json"))
