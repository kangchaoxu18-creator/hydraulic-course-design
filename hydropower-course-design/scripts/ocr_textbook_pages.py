"""OCR selected pages from a scanned textbook PDF.

This helper is intentionally small and file-based: Poppler renders pages to PNG,
then Tesseract OCRs each page into UTF-8 text. It is meant for building local
formula/source indexes, not for committing copyrighted textbook text verbatim.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PDF = PROJECT_ROOT / "00_原始资料" / "教材" / "水电站  第4版.pdf"
DEFAULT_OUT = PROJECT_ROOT / "06_问题反馈" / "textbook_ocr"


def parse_pages(spec: str) -> list[int]:
    pages: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            start, end = part.split("-", 1)
            pages.update(range(int(start), int(end) + 1))
        else:
            pages.add(int(part))
    return sorted(pages)


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="OCR selected pages from scanned textbook PDF.")
    parser.add_argument("--pdf", type=Path, default=DEFAULT_PDF)
    parser.add_argument("--pages", required=True, help="pages such as 1-10,15,20")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--dpi", type=int, default=220)
    parser.add_argument("--lang", default="chi_sim+eng")
    args = parser.parse_args()

    if shutil.which("pdftoppm") is None:
        raise SystemExit("pdftoppm not found; install poppler first.")
    if shutil.which("tesseract") is None:
        raise SystemExit("tesseract not found; install tesseract and tesseract-lang first.")

    args.out.mkdir(parents=True, exist_ok=True)
    image_dir = args.out / "images"
    text_dir = args.out / "text"
    image_dir.mkdir(exist_ok=True)
    text_dir.mkdir(exist_ok=True)

    for page in parse_pages(args.pages):
        prefix = image_dir / f"page_{page:03d}"
        run(
            [
                "pdftoppm",
                "-f",
                str(page),
                "-l",
                str(page),
                "-r",
                str(args.dpi),
                "-png",
                str(args.pdf),
                str(prefix),
            ]
        )
        images = sorted(image_dir.glob(f"page_{page:03d}-*.png"))
        if not images:
            raise SystemExit(f"No rendered image for page {page}")
        image = images[-1]
        out_base = text_dir / f"page_{page:03d}"
        run(["tesseract", str(image), str(out_base), "-l", args.lang, "--psm", "6"])
        print(text_dir / f"page_{page:03d}.txt")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

