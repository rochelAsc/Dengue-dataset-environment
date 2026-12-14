#!/usr/bin/env python3
"""Upload the staged Zenodo package (requires ZENODO_TOKEN).

Create a personal access token at https://zenodo.org/account/settings/applications/
with deposit:write (and deposit:actions to publish).

Usage:
  set ZENODO_TOKEN=...
  python deposit/upload_zenodo.py
  python deposit/upload_zenodo.py --deposition-id 25153215 --publish-only
  python deposit/upload_zenodo.py --publish
  python deposit/upload_zenodo.py --sandbox
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "deposit" / "zenodo_package"
MANIFEST = PKG / "MANIFEST.json"
STATE_PATH = PKG / "zenodo_deposition.json"

METADATA = {
    "metadata": {
        "title": (
            "Dengue Brasil 2000–2025: municipality × CDC-week analytical panel"
        ),
        "upload_type": "dataset",
        "description": (
            "<p>Municipality × CDC epidemiological-week analytical panel for Brazil "
            "dengue 2000–2025 (SINAN + POPSVS + BR-DWGD/NASA POWER + socioenvironmental "
            "covariates). 7,604,415 rows × 80 columns; 5,571 municipalities; "
            "SUM(casos_confirmados)=21,587,091. Includes data dictionary, schema JSON, "
            "imputation map, pre-deposit lacuna audit (PASS), and SHA256 checksums.</p>"
            "<p>Raw SINAN microdata is <strong>not</strong> redistributed. Companion code: "
            "<a href=\"https://github.com/rochelAsc/Dengue-dataset-environment\">"
            "github.com/rochelAsc/Dengue-dataset-environment</a>.</p>"
        ),
        "creators": [
            {
                "name": "Andrey, Rochel",
                "affiliation": "",
            }
        ],
        "keywords": [
            "dengue",
            "SINAN",
            "BR-DWGD",
            "panel data",
            "Brazil",
            "epidemiological week",
            "data engineering",
        ],
        "license": "cc-by-4.0",
        "access_right": "open",
        "related_identifiers": [
            {
                "identifier": "https://github.com/rochelAsc/Dengue-dataset-environment",
                "relation": "isSupplementTo",
                "resource_type": "software",
            }
        ],
        "communities": [],
    }
}

SKIP_UPLOAD_NAMES = frozenset(
    {
        "MANIFEST.json",
        "zenodo_deposition.json",
        "zenodo_published.json",
    }
)


def api_base(sandbox: bool) -> str:
    return (
        "https://sandbox.zenodo.org/api"
        if sandbox
        else "https://zenodo.org/api"
    )


def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def load_saved_deposition_id() -> int | None:
    if not STATE_PATH.exists():
        return None
    try:
        data = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        dep_id = data.get("id")
        return int(dep_id) if dep_id is not None else None
    except (json.JSONDecodeError, TypeError, ValueError):
        return None


def iter_upload_files() -> list[tuple[str, Path]]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    out: list[tuple[str, Path]] = []
    for b in manifest["binaries"]:
        p = Path(b["local_path"])
        if not p.exists():
            raise FileNotFoundError(p)
        out.append((b["deposit_name"], p))
    for p in sorted(PKG.iterdir()):
        if p.is_file() and p.name not in SKIP_UPLOAD_NAMES:
            out.append((p.name, p))
    return out


def list_remote_files(base: str, dep_id: int, headers: dict) -> dict[str, dict]:
    r = requests.get(
        f"{base}/deposit/depositions/{dep_id}/files",
        headers=headers,
        timeout=60,
    )
    r.raise_for_status()
    return {f["filename"]: f for f in r.json()}


def upload_file(
    bucket: str,
    name: str,
    path: Path,
    headers: dict,
    *,
    retries: int = 5,
) -> None:
    size = path.stat().st_size
    size_gb = size / 1e9
    delay = 5.0
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        print(
            f"  uploading {name} ({size_gb:.2f} GB) "
            f"[attempt {attempt}/{retries}] ...",
            flush=True,
        )
        try:
            with path.open("rb") as fh:
                r = requests.put(
                    f"{bucket}/{name}",
                    data=fh,
                    headers={**headers, "Content-Type": "application/octet-stream"},
                    timeout=None,
                )
            r.raise_for_status()
            print(f"  ok {name}", flush=True)
            return
        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ChunkedEncodingError,
        ) as exc:
            last_err = exc
            print(f"  RETRY {name}: {exc}", flush=True)
            if attempt < retries:
                time.sleep(delay)
                delay = min(delay * 2, 120.0)
    assert last_err is not None
    raise last_err


def resolve_deposition(
    *,
    base: str,
    headers: dict,
    deposition_id: int | None,
    force_new: bool,
) -> dict:
    dep_id = deposition_id
    if dep_id is None and not force_new:
        dep_id = load_saved_deposition_id()
        if dep_id is not None:
            print(f"Reusing saved deposition id {dep_id} from {STATE_PATH.name}")

    if dep_id is not None:
        r = requests.get(
            f"{base}/deposit/depositions/{dep_id}",
            headers=headers,
            timeout=60,
        )
        r.raise_for_status()
        dep = r.json()
        print(f"Reusing deposition {dep_id} (state={dep.get('state')})")
        return dep

    r = requests.post(
        f"{base}/deposit/depositions",
        json={},
        headers={**headers, "Content-Type": "application/json"},
        timeout=60,
    )
    r.raise_for_status()
    dep = r.json()
    print(f"Created draft deposition {dep['id']}")
    return dep


def update_metadata(base: str, dep_id: int, headers: dict) -> dict:
    r = requests.put(
        f"{base}/deposit/depositions/{dep_id}",
        data=json.dumps(METADATA),
        headers={**headers, "Content-Type": "application/json"},
        timeout=60,
    )
    r.raise_for_status()
    print("Metadata updated")
    return r.json()


def sync_uploads(
    *,
    base: str,
    dep: dict,
    headers: dict,
    force: bool,
) -> None:
    dep_id = dep["id"]
    bucket = dep["links"]["bucket"]
    remote = list_remote_files(base, dep_id, headers)
    for name, path in iter_upload_files():
        local_size = path.stat().st_size
        info = remote.get(name)
        if info and not force:
            remote_size = int(info.get("filesize") or 0)
            if remote_size == local_size:
                print(f"  skip {name} (already on Zenodo, {remote_size} bytes)")
                continue
            print(
                f"  re-upload {name} "
                f"(remote {remote_size} != local {local_size})"
            )
        upload_file(bucket, name, path, headers)


def publish_deposition(base: str, dep_id: int, headers: dict) -> dict:
    r = requests.post(
        f"{base}/deposit/depositions/{dep_id}/actions/publish",
        headers=headers,
        timeout=300,
    )
    r.raise_for_status()
    pub = r.json()
    doi = pub.get("doi") or pub.get("metadata", {}).get("prereserve_doi", {}).get(
        "doi"
    )
    concept = pub.get("conceptdoi")
    print("PUBLISHED")
    print(f"  DOI: {doi}")
    print(f"  conceptdoi: {concept}")
    print(f"  URL: {pub.get('links', {}).get('html')}")
    (PKG / "zenodo_published.json").write_text(
        json.dumps(pub, indent=2), encoding="utf-8"
    )
    return pub


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--publish",
        action="store_true",
        help="After syncing files, publish draft (mint DOI)",
    )
    ap.add_argument(
        "--publish-only",
        action="store_true",
        help="Publish existing draft only (no create; upload only if files missing)",
    )
    ap.add_argument("--sandbox", action="store_true", help="Use Zenodo sandbox")
    ap.add_argument(
        "--deposition-id",
        type=int,
        default=None,
        help="Reuse existing draft deposition id",
    )
    ap.add_argument(
        "--force-new",
        action="store_true",
        help="Ignore saved deposition id and create a new draft",
    )
    ap.add_argument(
        "--force-reupload",
        action="store_true",
        help="Re-upload even when remote filesize matches",
    )
    args = ap.parse_args()

    token = os.environ.get("ZENODO_TOKEN") or os.environ.get("ZENODO_ACCESS_TOKEN")
    if not token:
        print(
            "ERROR: set ZENODO_TOKEN (Zenodo personal access token) and re-run.",
            file=sys.stderr,
        )
        return 2

    if args.publish_only and args.force_new:
        print("ERROR: --publish-only cannot be combined with --force-new", file=sys.stderr)
        return 2

    base = api_base(args.sandbox)
    headers = auth_headers(token)

    if args.publish_only and args.deposition_id is None and load_saved_deposition_id() is None:
        print(
            "ERROR: --publish-only needs --deposition-id or zenodo_deposition.json",
            file=sys.stderr,
        )
        return 2

    dep = resolve_deposition(
        base=base,
        headers=headers,
        deposition_id=args.deposition_id,
        force_new=args.force_new and not args.publish_only,
    )
    dep_id = dep["id"]

    if dep.get("submitted") or dep.get("state") == "done":
        doi = dep.get("doi") or dep.get("metadata", {}).get("doi")
        print(f"Deposition {dep_id} already published (DOI={doi})")
        STATE_PATH.write_text(json.dumps(dep, indent=2), encoding="utf-8")
        return 0

    dep = update_metadata(base, dep_id, headers) or dep
    # refresh after metadata PUT
    r = requests.get(f"{base}/deposit/depositions/{dep_id}", headers=headers, timeout=60)
    r.raise_for_status()
    dep = r.json()

    if args.publish_only:
        remote = list_remote_files(base, dep_id, headers)
        expected = {name for name, _ in iter_upload_files()}
        missing = sorted(expected - set(remote))
        if missing:
            print(f"Missing on Zenodo ({len(missing)}); uploading before publish:")
            for name in missing:
                print(f"  - {name}")
            sync_uploads(
                base=base, dep=dep, headers=headers, force=args.force_reupload
            )
        else:
            print(f"All {len(expected)} expected files present; skip upload")
    else:
        sync_uploads(
            base=base, dep=dep, headers=headers, force=args.force_reupload
        )

    r = requests.get(f"{base}/deposit/depositions/{dep_id}", headers=headers, timeout=60)
    r.raise_for_status()
    dep = r.json()
    STATE_PATH.write_text(json.dumps(dep, indent=2), encoding="utf-8")
    print(f"Wrote {STATE_PATH}")

    if args.publish or args.publish_only:
        publish_deposition(base, dep_id, headers)
    else:
        doi = dep.get("metadata", {}).get("prereserve_doi", {}).get("doi")
        print("Draft ready (not published).")
        print(f"  deposition id: {dep_id}")
        print(f"  reserved DOI: {doi}")
        print(f"  edit: {dep.get('links', {}).get('html')}")
        print("Re-run with --publish-only when files look correct.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
