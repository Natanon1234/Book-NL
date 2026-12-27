#!/usr/bin/env python3
"""Unit tests for release asset size and checksum verification."""
from __future__ import annotations

import unittest

from verify_release_assets import asset_mismatches


class ReleaseAssetTests(unittest.TestCase):
    def test_matching_release_asset_passes(self) -> None:
        asset = {
            "name": "Book-NL.pdf",
            "state": "uploaded",
            "size": 1234,
            "digest": "sha256:" + "a" * 64,
        }
        self.assertEqual(
            asset_mismatches(
                asset,
                expected_name="Book-NL.pdf",
                expected_size=1234,
                expected_digest="a" * 64,
            ),
            [],
        )

    def test_wrong_size_and_digest_fail(self) -> None:
        asset = {
            "name": "Book-NL.pdf",
            "state": "uploaded",
            "size": 1200,
            "digest": "sha256:" + "b" * 64,
        }
        failures = asset_mismatches(
            asset,
            expected_name="Book-NL.pdf",
            expected_size=1234,
            expected_digest="a" * 64,
        )
        self.assertEqual(len(failures), 2)

    def test_unuploaded_asset_fails(self) -> None:
        failures = asset_mismatches(
            {"name": "Book-NL.pdf", "state": "new", "size": 1234},
            expected_name="Book-NL.pdf",
            expected_size=1234,
            expected_digest="a" * 64,
        )
        self.assertTrue(any("not marked uploaded" in item for item in failures))

    def test_missing_api_digest_is_allowed_for_full_download_fallback(self) -> None:
        self.assertEqual(
            asset_mismatches(
                {"name": "Book-NL.pdf", "state": "uploaded", "size": 1234},
                expected_name="Book-NL.pdf",
                expected_size=1234,
                expected_digest="a" * 64,
            ),
            [],
        )


if __name__ == "__main__":
    unittest.main()
