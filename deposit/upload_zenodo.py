#!/usr/bin/env python3
"""Upload the staged Zenodo package (requires ZENODO_TOKEN).

Create a personal access token at https://zenodo.org/account/settings/applications/
with deposit:write (and deposit:actions to publish).

Usage:
  set ZENODO_TOKEN=...
  python deposit/upload_zenodo.py
  python deposit/upload_zenodo.py --deposition-id 25153215 --publish-only
  python deposit/upload_zenodo.py --discard 25160706
  python deposit/upload_zenodo.py --new-version 25153215 --only DICIONARIO_DE_DADOS.md --publish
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


def iter_upload_files(
    *,
    only: set[str] | None = None,
    skip_binaries: bool = False,
) -> list[tuple[str, Path]]:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    out: list[tuple[str, Path]] = []
    if not skip_binaries:
        for b in manifest["binaries"]:
            p = Path(b["local_path"])
            if not p.exists():
                raise FileNotFoundError(p)
            out.append((b["deposit_name"], p))
    for p in sorted(PKG.iterdir()):
        if p.is_file() and p.name not in SKIP_UPLOAD_NAMES:
            out.append((p.name, p))
    if only is not None:
        wanted = {n.lower() for n in only}
        out = [(n, p) for n, p in out if n.lower() in wanted]
        found = {n.lower() for n, _ in out}
        missing = sorted(wanted - found)
        if missing:
            raise FileNotFoundError(f"--only names not found locally: {missing}")
    return out


def discard_deposition(base: str, dep_id: int, headers: dict) -> None:
    r = requests.post(
        f"{base}/deposit/depositions/{dep_id}/actions/discard",
        headers=headers,
        timeout=120,
    )
    if r.status_code == 410:
        print(f"Deposition {dep_id} already gone (410)")
        return
    r.raise_for_status()
    print(f"Discarded deposition {dep_id}")


def create_new_version(base: str, published_id: int, headers: dict) -> dict:
    """Start a new version draft from a published record; return the new draft."""
    r = requests.post(
        f"{base}/deposit/depositions/{published_id}/actions/newversion",
        headers=headers,
        timeout=120,
    )
    r.raise_for_status()
    payload = r.json()
    latest = payload.get("links", {}).get("latest_draft")
    if not latest:
        raise RuntimeError(f"newversion response missing latest_draft: {payload}")
    r2 = requests.get(latest, headers=headers, timeout=60)
    r2.raise_for_status()
    draft = r2.json()
    print(f"New version draft {draft['id']} (from published {published_id})")
    return draft


def list_remote_files(base: str, dep_id: int, headers: dict) -> dict[str, dict]:
    r = requests.get(
        f"{base}/deposit/depositions/{dep_id}/files",
        headers=headers,
        timeout=300,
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
                    timeout=300,
                )
            if r.status_code >= 500:
                raise requests.exceptions.HTTPError(
                    f"{r.status_code} server error uploading {name}",
                    response=r,
                )
            r.raise_for_status()
            print(f"  ok {name}", flush=True)
            return
        except (
            requests.exceptions.ConnectionError,
            requests.exceptions.Timeout,
            requests.exceptions.ChunkedEncodingError,
            requests.exceptions.HTTPError,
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


def update_metadata(
    base: str,
    dep_id: int,
    headers: dict,
    *,
    retries: int = 4,
    required: bool = True,
) -> dict | None:
    # Drop empty communities — some Zenodo drafts 500 on "communities": [].
    payload = json.loads(json.dumps(METADATA))
    payload.get("metadata", {}).pop("communities", None)
    creators = payload.get("metadata", {}).get("creators") or []
    for c in creators:
        if c.get("affiliation") == "":
            c.pop("affiliation", None)

    delay = 3.0
    last: requests.Response | None = None
    for attempt in range(1, retries + 1):
        try:
            r = requests.put(
                f"{base}/deposit/depositions/{dep_id}",
                data=json.dumps(payload),
                headers={**headers, "Content-Type": "application/json"},
                timeout=180,
            )
            last = r
            if r.status_code >= 500:
                print(
                    f"Metadata PUT {r.status_code} "
                    f"(attempt {attempt}/{retries}); retrying...",
                    flush=True,
                )
                time.sleep(delay)
                delay = min(delay * 2, 60.0)
                continue
            r.raise_for_status()
            print("Metadata updated")
            return r.json()
        except (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
        ) as exc:
            print(
                f"Metadata PUT network error (attempt {attempt}/{retries}): {exc}",
                flush=True,
            )
            time.sleep(delay)
            delay = min(delay * 2, 60.0)
    body = (last.text[:400] if last is not None else "")
    msg = f"Metadata update failed after {retries} attempts. {body}"
    if required:
        raise RuntimeError(msg)
    print(f"WARN: {msg} — continuing without metadata refresh")
    return None


def sync_uploads(
    *,
    base: str,
    dep: dict,
    headers: dict,
    force: bool,
    only: set[str] | None = None,
    skip_binaries: bool = False,
) -> None:
    dep_id = dep["id"]
    bucket = dep["links"]["bucket"]
    remote: dict[str, dict] = {}
    if not force:
        try:
            remote = list_remote_files(base, dep_id, headers)
        except requests.exceptions.RequestException as exc:
            print(f"  warn: could not list remote files ({exc}); uploading")
            force = True
    for name, path in iter_upload_files(only=only, skip_binaries=skip_binaries):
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
    ap.add_argument(
        "--discard",
        type=int,
        default=None,
        metavar="ID",
        help="Discard an unpublished draft deposition and exit",
    )
    ap.add_argument(
        "--new-version",
        type=int,
        default=None,
        metavar="ID",
        help="Create a new-version draft from a published deposition id",
    )
    ap.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="NAME",
        help="Upload only these filenames (repeatable); implies skip other binaries",
    )
    ap.add_argument(
        "--skip-binaries",
        action="store_true",
        help="Do not upload parquet binaries from MANIFEST",
    )
    ap.add_argument(
        "--skip-metadata",
        action="store_true",
        help="Do not PUT metadata (useful when Zenodo returns intermittent 5xx)",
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

    if args.discard is not None:
        discard_deposition(base, args.discard, headers)
        return 0

    only: set[str] | None = set(args.only) if args.only else None
    skip_binaries = bool(args.skip_binaries or only)

    if args.new_version is not None:
        dep = create_new_version(base, args.new_version, headers)
    else:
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

    if (dep.get("submitted") or dep.get("state") == "done") and args.new_version is None:
        doi = dep.get("doi") or dep.get("metadata", {}).get("doi")
        print(f"Deposition {dep_id} already published (DOI={doi})")
        print("Use --new-version <id> to mint an updated release.")
        STATE_PATH.write_text(json.dumps(dep, indent=2), encoding="utf-8")
        return 0

    if not args.skip_metadata:
        updated = update_metadata(
            base, dep_id, headers, required=not bool(args.only)
        )
        if updated:
            dep = updated
    else:
        print("Skipping metadata PUT (--skip-metadata)")
    r = requests.get(f"{base}/deposit/depositions/{dep_id}", headers=headers, timeout=120)
    r.raise_for_status()
    dep = r.json()

    if args.publish_only and args.new_version is None and only is None:
        remote = list_remote_files(base, dep_id, headers)
        expected = {name for name, _ in iter_upload_files()}
        missing = sorted(expected - set(remote))
        if missing:
            print(f"Missing on Zenodo ({len(missing)}); uploading before publish:")
            for name in missing:
                print(f"  - {name}")
            sync_uploads(
                base=base,
                dep=dep,
                headers=headers,
                force=args.force_reupload,
            )
        else:
            print(f"All {len(expected)} expected files present; skip upload")
    else:
        sync_uploads(
            base=base,
            dep=dep,
            headers=headers,
            force=True if only else args.force_reupload,
            only=only,
            skip_binaries=skip_binaries,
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
