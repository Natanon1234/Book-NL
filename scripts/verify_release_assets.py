#!/usr/bin/env python3
"""Compare the bytes attached to a GitHub Release with the validated CI outputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen


REQUIRED_ASSETS = (
    "Book-NL.pdf",
    "Book-NL-chapters-and-appendices.zip",
    "Book-NL-html.zip",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def asset_mismatches(
    asset: dict,
    *,
    expected_name: str,
    expected_size: int,
    expected_digest: str,
) -> list[str]:
    failures: list[str] = []
    if asset.get("name") != expected_name:
        failures.append(f"asset name is not {expected_name}")
    if asset.get("state") != "uploaded":
        failures.append(f"{expected_name} is not marked uploaded")
    if asset.get("size") != expected_size:
        failures.append(
            f"{expected_name} size mismatch (release={asset.get('size')}, local={expected_size})"
        )
    remote_digest = asset.get("digest")
    if remote_digest and remote_digest.casefold() != f"sha256:{expected_digest}".casefold():
        failures.append(f"{expected_name} SHA-256 does not match the validated build output")
    return failures


def remote_sha256(url: str, token: str | None) -> tuple[str, int]:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.netloc:
        raise RuntimeError(f"release asset URL must use HTTPS: {url!r}")
    headers = {"User-Agent": "Book-NL-release-integrity-check/1.0"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(url, headers=headers)
    digest = hashlib.sha256()
    total = 0
    try:
        with urlopen(request, timeout=60) as response:
            if response.status != 200:
                raise RuntimeError(f"asset download returned HTTP {response.status}: {url}")
            final = urlsplit(response.geturl())
            if final.scheme != "https":
                raise RuntimeError(f"release asset redirected to a non-HTTPS URL: {response.geturl()}")
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                total += len(chunk)
                digest.update(chunk)
    except (HTTPError, URLError, TimeoutError) as error:
        raise RuntimeError(f"could not download release asset {url}: {error}") from error
    return digest.hexdigest(), total


def verify_release(repository: str, tag: str, dist: Path, token: str | None) -> int:
    local_assets = {name: dist / name for name in REQUIRED_ASSETS}
    for name, path in local_assets.items():
        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError(f"validated local release asset is missing or empty: {path}")

    api_url = (
        "https://api.github.com/repos/"
        f"{repository}/releases/tags/{quote(tag, safe='')}"
    )
    headers = {
        "User-Agent": "Book-NL-release-integrity-check/1.0",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urlopen(Request(api_url, headers=headers), timeout=30) as response:
            release = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"could not read GitHub Release metadata: {error}") from error

    if release.get("tag_name") != tag or release.get("draft") is True:
        raise RuntimeError(f"release metadata does not describe a published {tag!r} release")
    assets = {
        asset.get("name"): asset
        for asset in release.get("assets", [])
        if isinstance(asset, dict)
    }
    verified = 0
    for name, local_path in local_assets.items():
        asset = assets.get(name)
        if not isinstance(asset, dict):
            raise RuntimeError(f"GitHub Release is missing required asset {name}")
        local_digest = sha256_file(local_path)
        failures = asset_mismatches(
            asset,
            expected_name=name,
            expected_size=local_path.stat().st_size,
            expected_digest=local_digest,
        )
        if failures:
            raise RuntimeError("; ".join(failures))
        if not asset.get("digest"):
            url = asset.get("browser_download_url")
            if not isinstance(url, str):
                raise RuntimeError(f"{name} has no browser_download_url")
            downloaded_digest, downloaded_size = remote_sha256(url, token)
            if downloaded_size != local_path.stat().st_size or downloaded_digest != local_digest:
                raise RuntimeError(f"downloaded release asset bytes do not match local {name}")
        verified += 1
    return verified


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repository", required=True)
    parser.add_argument("--tag", required=True)
    parser.add_argument("--dist", type=Path, default=Path("dist"))
    args = parser.parse_args()
    try:
        count = verify_release(
            args.repository,
            args.tag,
            args.dist,
            os.environ.get("GH_TOKEN"),
        )
    except Exception as error:
        print(f"Release asset integrity check failed: {error}", file=sys.stderr)
        return 1
    print(f"Release asset integrity check passed: all {count} uploaded files match the validated CI artifacts byte-for-byte.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
