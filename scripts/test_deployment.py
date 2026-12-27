#!/usr/bin/env python3
"""Post-deployment smoke tests for GitHub Pages and GitHub Release assets."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urljoin, urlsplit
from urllib.request import Request, urlopen


CHAPTER_PDFS = (
    "neuroscience-behaviour-review.pdf",
    "neuroscience-behaviour-lecture-notes.pdf",
    "renal-urinary-reproductive-lecture-notes.pdf",
)
RELEASE_ASSETS = {
    "Book-NL.pdf": b"%PDF-",
    "Book-NL-chapters-and-appendices.zip": b"PK\x03\x04",
    "Book-NL-html.zip": b"PK\x03\x04",
}


def normalise(value: str) -> str:
    return " ".join(value.casefold().split())


def expected_signature(name: str) -> bytes:
    return b"%PDF-" if name.casefold().endswith(".pdf") else b"PK\x03\x04"


def has_signature(name: str, data: bytes) -> bool:
    return data.startswith(expected_signature(name))


def fetch(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    attempts: int = 1,
    delay: float = 5.0,
    acceptable_statuses: tuple[int, ...] = (200,),
    read_limit: int | None = None,
) -> tuple[int, dict[str, str], str, bytes]:
    request_headers = {"User-Agent": "Book-NL-deployment-smoke-test/1.0"}
    request_headers.update(headers or {})
    last_error = "no response"
    for attempt in range(attempts):
        request = Request(url, headers=request_headers)
        try:
            with urlopen(request, timeout=25) as response:
                body = response.read() if read_limit is None else response.read(read_limit)
                status = response.status
                final_url = response.geturl()
                response_headers = dict(response.headers.items())
            if status in acceptable_statuses:
                return status, response_headers, final_url, body
            last_error = f"HTTP {status}"
        except HTTPError as error:
            body = error.read() if read_limit is None else error.read(read_limit)
            if error.code in acceptable_statuses:
                return error.code, dict(error.headers.items()), error.geturl(), body
            last_error = f"HTTP {error.code}: {body[:200]!r}"
        except (URLError, TimeoutError) as error:
            last_error = str(error)
        if attempt + 1 < attempts:
            time.sleep(delay)
    raise RuntimeError(f"Request failed after {attempts} attempt(s): {url}: {last_error}")


def assert_same_site(base_url: str, final_url: str) -> None:
    base = urlsplit(base_url)
    final = urlsplit(final_url)
    if final.netloc.casefold() != base.netloc.casefold():
        raise RuntimeError(f"Unexpected cross-host redirect: {final_url}")
    base_path = base.path if base.path.endswith("/") else base.path + "/"
    if not final.path.startswith(base_path):
        raise RuntimeError(f"Redirect escaped the published project path: {final_url}")


def test_pages(base_url: str) -> None:
    parsed = urlsplit(base_url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise RuntimeError(f"Invalid GitHub Pages URL: {base_url!r}")
    base = base_url.rstrip("/") + "/"

    def get(
        path: str,
        *,
        attempts: int = 8,
        read_limit: int | None = None,
        headers: dict[str, str] | None = None,
    ) -> bytes:
        # Search-index URLs can contain raw spaces from appendix directory names.
        encoded_path = quote(path, safe="/%:@&=+$,;~-._!()*'")
        url = urljoin(base, encoded_path)
        acceptable = (200, 206) if headers and "Range" in headers else (200,)
        status, _, final_url, body = fetch(
            url,
            headers=headers,
            attempts=attempts,
            delay=8,
            acceptable_statuses=acceptable,
            read_limit=read_limit,
        )
        assert_same_site(base, final_url)
        if status != 200:
            raise RuntimeError(f"Unexpected HTTP status {status} for {url}")
        return body

    home = get("")
    if b"Book NL" not in home or b"Table" not in home:
        raise RuntimeError("The deployed home page is missing the book title or contents.")
    index = get("index.html")
    if b"Book NL" not in index:
        raise RuntimeError("The deployed index.html is not the Book NL home page.")

    search = get("search.html")
    if b'id="search-query"' not in search or b'role="search"' not in search:
        raise RuntimeError("The deployed search page is missing its accessible search form.")
    not_found = get("404.html")
    if b"Page not found" not in not_found:
        raise RuntimeError("The deployed custom 404 page is missing.")
    downloads = get("downloads.html")
    if b"Chapter PDFs" not in downloads:
        raise RuntimeError("The deployed chapter-download page is missing.")
    for name in CHAPTER_PDFS:
        if f"downloads/{name}".encode("ascii") not in downloads:
            raise RuntimeError(f"The deployed downloads page does not link {name}.")

    search_js = get("search.js")
    site_js = get("site.js")
    stylesheet = get("booknl.css")
    if b"BookSearch" not in search_js:
        raise RuntimeError("The deployed offline search engine is missing.")
    for message in (
        b"No close match for",
        b"different spelling, a shorter phrase, or a broader topic",
        b"No exact match for",
        b"No single section contains all those words",
    ):
        if message not in search_js:
            raise RuntimeError("The deployed search script is missing helpful no-match and partial-match guidance.")
    if b"BOOK_NAV" not in site_js:
        raise RuntimeError("The deployed shared navigation script is missing.")
    if b".site-header" not in stylesheet:
        raise RuntimeError("The deployed site stylesheet is missing its navigation styles.")

    search_raw = get("search-index.json")
    try:
        documents = json.loads(search_raw)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise RuntimeError(f"The deployed search index is invalid JSON: {error}") from error
    if not isinstance(documents, list) or len(documents) < 2:
        raise RuntimeError("The deployed search index contains too few documents.")

    def document_text(document: dict) -> str:
        headings = document.get("headings", [])
        return normalise(" ".join([
            str(document.get("title", "")),
            str(document.get("text", "")),
            " ".join(str(value) for value in headings if isinstance(value, str)),
        ]))

    expected_chapters = {
        "D14 neuroscience": "nervous system, special senses, and behaviour",
        "D15 neuroscience lecture notes": "nervous system, special senses, and behaviour: lecture notes",
        "D16 renal and reproductive": "renal, urinary, and reproductive systems",
    }
    all_documents = [
        (document, document_text(document))
        for document in documents
        if isinstance(document, dict)
    ]
    selected: dict[str, str] = {}
    for label, phrase in expected_chapters.items():
        match = next(
            ((document, text) for document, text in all_documents if phrase in text),
            None,
        )
        if match is None:
            raise RuntimeError(f"The deployed search index is missing {label}.")
        url = match[0].get("url")
        if not isinstance(url, str) or not url:
            raise RuntimeError(f"The deployed search index has no URL for {label}.")
        selected[label] = url
        path = urlsplit(url).path
        if not path or path.startswith("/") or ".." in path.split("/"):
            raise RuntimeError(f"The deployed search index has an invalid page URL for {label}.")
        chapter_page = get(path)
        if b'<nav class="crumbs" aria-label="Breadcrumb"><ol>' not in chapter_page:
            raise RuntimeError(f"The deployed {label} page is missing semantic breadcrumbs.")
        if b'aria-current="page"' not in chapter_page:
            raise RuntimeError(f"The deployed {label} page does not identify its current breadcrumb.")
        if b"These notes are for exam revision, not clinical guidance." not in chapter_page:
            raise RuntimeError(f"The deployed {label} page is missing the study-notes disclaimer.")
        if b'href="https://github.com/Natanon1234"' not in chapter_page:
            raise RuntimeError(f"The deployed {label} page is missing the author link.")
        if b'href="https://creativecommons.org/licenses/by-sa/4.0/"' not in chapter_page:
            raise RuntimeError(f"The deployed {label} page is missing the linked CC BY-SA 4.0 licence.")
        if b'href="https://github.com/Natanon1234/Book-NL/issues/new"' not in chapter_page:
            raise RuntimeError(f"The deployed {label} page is missing the feedback link.")

    # Verify the complete-book PDF and the three newly added standalone chapter PDFs.
    for name in ("Book-NL.pdf",) + CHAPTER_PDFS:
        path = name if name == "Book-NL.pdf" else f"downloads/{name}"
        body = get(
            path,
            attempts=8,
            read_limit=5,
            headers={"Range": "bytes=0-4", "Accept-Encoding": "identity"},
        )
        if not has_signature(name, body):
            raise RuntimeError(f"Published PDF has an invalid signature: {path}")

    missing_url = urljoin(base, "__booknl_deployment_probe_missing__.html")
    status, _, final_url, body = fetch(
        missing_url,
        attempts=3,
        delay=4,
        acceptable_statuses=(404,),
        read_limit=8192,
    )
    assert_same_site(base, final_url)
    if status != 404 or b"Page not found" not in body:
        raise RuntimeError("The live site does not return the custom 404 page for missing URLs.")

    print(
        f"GitHub Pages deployment smoke test passed: {len(documents)} indexed documents, "
        f"{len(selected)} new chapter pages, the complete PDF, three chapter PDFs, "
        "search assets, navigation, and custom 404."
    )


def test_release(repository: str, tag: str) -> None:
    token = os.environ.get("GH_TOKEN")
    if not token:
        raise RuntimeError("GH_TOKEN is required to verify published release assets.")
    api_url = (
        "https://api.github.com/repos/"
        f"{repository}/releases/tags/{quote(tag, safe='')}"
    )
    status, _, _, body = fetch(
        api_url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        attempts=3,
        delay=4,
    )
    if status != 200:
        raise RuntimeError(f"GitHub Release API returned HTTP {status}.")
    release = json.loads(body)
    assets = {asset.get("name"): asset for asset in release.get("assets", [])}
    for name, signature in RELEASE_ASSETS.items():
        asset = assets.get(name)
        if (
            not isinstance(asset, dict)
            or asset.get("state") != "uploaded"
            or asset.get("size", 0) <= 0
        ):
            raise RuntimeError(f"Release asset is missing, empty, or not uploaded: {name}")
        _, _, _, prefix = fetch(
            asset["browser_download_url"],
            headers={
                "Authorization": f"Bearer {token}",
                "Range": "bytes=0-4",
                "Accept-Encoding": "identity",
            },
            attempts=3,
            delay=4,
            read_limit=5,
            acceptable_statuses=(200, 206),
        )
        if not prefix.startswith(signature):
            raise RuntimeError(f"Release asset has an invalid file signature: {name}")
    print("GitHub Release smoke test passed: PDF and both ZIP assets are uploaded and readable.")


def self_test() -> None:
    assert normalise(" Nervous  SYSTEM\n and Behaviour ") == "nervous system and behaviour"
    assert has_signature("Book-NL.pdf", b"%PDF-1.7")
    assert has_signature("Book-NL-html.zip", b"PK\x03\x04rest")
    assert not has_signature("Book-NL.pdf", b"PK\x03\x04")
    assert_same_site(
        "https://example.github.io/Book-NL/",
        "https://example.github.io/Book-NL/index.html",
    )
    try:
        assert_same_site(
            "https://example.github.io/Book-NL/",
            "https://example.github.io/elsewhere/",
        )
    except RuntimeError:
        pass
    else:
        raise AssertionError("Project-path escape should fail.")
    print("Deployment smoke-test unit checks passed.")


def main() -> int:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command")
    pages = subparsers.add_parser("pages")
    pages.add_argument("--base-url", required=True)
    release = subparsers.add_parser("release")
    release.add_argument("--repository", required=True)
    release.add_argument("--tag", required=True)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        if args.self_test:
            self_test()
        elif args.command == "pages":
            test_pages(args.base_url)
        elif args.command == "release":
            test_release(args.repository, args.tag)
        elif sys.argv[1:] == ["--self-test"]:
            self_test()
        else:
            parser.error("choose pages or release, or pass --self-test")
    except Exception as error:
        print(f"Deployment smoke test failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
