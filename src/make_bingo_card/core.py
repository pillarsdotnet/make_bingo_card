# Copyright (c) 2026 Robert August Vincent II <pillarsdotnet@gmail.com>
"""Build two printable 5x5 bingo cards from a text file, one square per line.

The squares are shuffled once into a circular buffer; the first card takes
24 of them, the second takes the next 24 and is shuffled again. With fewer
than 48 squares the two cards necessarily overlap, but neither card ever
repeats a square, and the second card's layout never matches the first.

Each cell carries a 2mm black border and 5mm of padding, and its text is
wrapped at spaces and centered both ways. The font size is chosen to be the
largest at which every square on the card fits inside its cell.
"""

from __future__ import annotations

import argparse
import html
import random
import sys
from pathlib import Path
from typing import TYPE_CHECKING

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import Paragraph, Table, TableStyle

if TYPE_CHECKING:
    from collections.abc import Sequence

GRID = 5
"""Squares along one side of the card."""

CELLS = GRID * GRID
"""Cells on the card, the free one included."""

NEEDED = CELLS - 1
"""Squares a card needs: every cell but the free one in the middle."""

FREE_INDEX = CELLS // 2
"""Index of the free cell, counting across the rows."""

FREE_TEXT = "FREE"
"""What the free cell says."""

BORDER = 2 * mm
"""Width of the ruled cell borders."""

PADDING = 5 * mm
"""Blank space between a cell's border and its text, on all four sides."""

MARGIN = 12 * mm
"""Blank space between the card and the nearest edge of the page."""

FONT = "Helvetica-Bold"
"""Font the squares are set in."""

MAX_FONT_SIZE = 24
"""Largest font size tried, in points."""

MIN_FONT_SIZE = 5
"""Smallest font size tried, in points; used as-is if nothing larger fits."""

LEADING_RATIO = 1.2
"""Line spacing, as a multiple of the font size."""


def read_squares(path: Path) -> list[str]:
    """Return the file's non-blank lines, stripped of surrounding whitespace."""
    with path.open(encoding="utf-8") as handle:
        return [stripped for line in handle if (stripped := line.strip())]


def deal(
    squares: Sequence[str],
    rng: random.Random,
) -> tuple[list[str], list[str]]:
    """Shuffle, then take two consecutive runs of squares from a ring buffer."""
    pool = list(squares)
    rng.shuffle(pool)
    first = [pool[i % len(pool)] for i in range(NEEDED)]
    second = [pool[i % len(pool)] for i in range(NEEDED, 2 * NEEDED)]
    rng.shuffle(second)
    return first, second


def cell_style(size: float) -> ParagraphStyle:
    """Return a centered, word-wrapping paragraph style at the given size."""
    return ParagraphStyle(
        "cell",
        fontName=FONT,
        fontSize=size,
        leading=size * LEADING_RATIO,
        alignment=TA_CENTER,
        splitLongWords=0,
    )


def fits(
    texts: Sequence[str],
    size: float,
    width: float,
    height: float,
) -> bool:
    """Report whether every square wraps inside one cell at this font size."""
    style = cell_style(size)
    for text in texts:
        if any(stringWidth(word, FONT, size) > width for word in text.split()):
            return False
        if Paragraph(html.escape(text), style).wrap(width, height)[1] > height:
            return False
    return True


def best_font_size(texts: Sequence[str], width: float, height: float) -> int:
    """Return the largest whole-point size at which every square fits."""
    for size in range(MAX_FONT_SIZE, MIN_FONT_SIZE, -1):
        if fits(texts, size, width, height):
            return size
    return MIN_FONT_SIZE


def build_table(squares: Sequence[str], cell: float) -> Table:
    """Lay the squares, and the free cell, out as a ruled square grid."""
    texts = list(squares)
    texts.insert(FREE_INDEX, FREE_TEXT)

    inside = cell - 2 * PADDING - BORDER
    if inside <= 0:
        message = "margins and padding leave no room for text"
        raise ValueError(message)

    style = cell_style(best_font_size(texts, inside, inside))
    rows = [
        [
            Paragraph(html.escape(text), style)
            for text in texts[row * GRID : (row + 1) * GRID]
        ]
        for row in range(GRID)
    ]

    table = Table(rows, colWidths=[cell] * GRID, rowHeights=[cell] * GRID)
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), BORDER, colors.black),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("LEFTPADDING", (0, 0), (-1, -1), PADDING),
                ("RIGHTPADDING", (0, 0), (-1, -1), PADDING),
                ("TOPPADDING", (0, 0), (-1, -1), PADDING),
                ("BOTTOMPADDING", (0, 0), (-1, -1), PADDING),
            ],
        ),
    )
    return table


def write_card(
    path: Path,
    squares: Sequence[str],
    page: tuple[float, float] = letter,
) -> None:
    """Write one card, centered on a page of its own, as a PDF."""
    page_width, page_height = page
    side = min(page_width, page_height) - 2 * MARGIN
    table = build_table(squares, side / GRID)

    pdf = pdfcanvas.Canvas(str(path), pagesize=page)
    width, height = table.wrapOn(pdf, side, side)
    table.drawOn(pdf, (page_width - width) / 2, (page_height - height) / 2)
    pdf.showPage()
    pdf.save()


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(
        prog="make_bingo_card",
        description="Build two printable bingo cards from a text file.",
    )
    parser.add_argument(
        "squares",
        type=Path,
        help="text file holding one bingo square per line",
    )
    parser.add_argument(
        "-o",
        "--outdir",
        type=Path,
        help="where to write the PDFs (default: beside the input file)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        help="seed the shuffle, so the same input gives the same cards",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """Read the squares, deal two cards, and write a PDF of each."""
    args = parse_args(argv)

    squares = read_squares(args.squares)
    if len(squares) < NEEDED:
        sys.exit(
            f"error: {args.squares} holds {len(squares)} non-blank lines; "
            f"a {GRID}x{GRID} card needs {NEEDED}",
        )

    outdir = args.outdir or args.squares.resolve().parent
    outdir.mkdir(parents=True, exist_ok=True)
    # Not cryptography: an unseeded Random is the point, and a seeded one is
    # what makes a card reproducible.
    cards = deal(squares, random.Random(args.seed))  # noqa: S311

    for number, card in enumerate(cards, start=1):
        path = outdir / f"{args.squares.stem}-{number}.pdf"
        write_card(path, card)
        print(path)  # noqa: T201  -- naming the output is the command's report


if __name__ == "__main__":
    main()
