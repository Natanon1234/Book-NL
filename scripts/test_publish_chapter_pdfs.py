import tempfile
import unittest
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

from publish_chapter_pdfs import package_dir


class PackageDirTest(unittest.TestCase):
    def test_prefers_published_dist_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dist = root / "dist"
            published = dist / "package"
            published.mkdir(parents=True)

            self.assertEqual(package_dir(dist), published)

    def test_falls_back_to_build_package(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dist = root / "dist"
            build = root / "build" / "package"
            build.mkdir(parents=True)

            self.assertEqual(package_dir(dist), build)

    def test_returns_dist_package_when_neither_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            dist = Path(temp) / "dist"

            self.assertEqual(package_dir(dist), dist / "package")


if __name__ == "__main__":
    unittest.main()
