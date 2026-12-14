# `make_bingo_card`

Turn a text file of bingo squares into **two printable 5x5 cards**, as PDFs.

```bash
make_bingo_card romcom-bingo.txt
# writes romcom-bingo-1.pdf and romcom-bingo-2.pdf beside the input
```

Each line of the input is one square. Leading and trailing whitespace is
stripped and blank lines are dropped; a file holding fewer than 24 squares is
refused, because that is one short of every cell but the free one.

## The two cards

The squares are shuffled once into a circular buffer. The first card takes 24
of them and the second takes the next 24, wrapping around the end of the list,
and the second card is then shuffled again on its own.

Two consequences, both deliberate:

- **No card repeats a square.** Within one card every cell is distinct, however
  short the input is.
- **The two cards overlap as little as the input allows.** A list of 48 or more
  gives two cards with nothing in common. The sample list of 30 gives two cards
  sharing 18 squares, in different places, so the game is still a race.

## The page

A single 5x5 grid, centered on US Letter, with `FREE` in the middle cell.

| What         | How much                                   |
| ------------ | ------------------------------------------ |
| Cell border  | 2mm, black                                 |
| Cell padding | 5mm on all four sides                      |
| Page margin  | 12mm                                       |
| Text         | wrapped at spaces, centered both ways      |
| Font         | `Helvetica Bold`, sized to fit (see below) |

The font size is not fixed. Each card is set at the largest whole point size,
from 24 down to 5, at which every one of its squares fits: no word is wider
than the padded cell, and the wrapped text is no taller. One long word on one
square therefore shrinks that whole card, which is what keeps the grid even.

## Options

| Flag             | What it does                                             |
| ---------------- | -------------------------------------------------------- |
| `-o`, `--outdir` | Write the PDFs here instead of beside the input file     |
| `--seed N`       | Seed the shuffle, so the same input gives the same cards |

## Requirements

- **Python 3.11+**
- **`reportlab`** — `sudo apt install python3-reportlab`, or `pip install reportlab`

## Install

From this instance's Debian registry, on a supported Ubuntu series:

```bash
sudo apt install make-bingo-card
```

Or from a clone:

```bash
pip install .
```

## Development

```bash
pip install pre-commit        # or: pipx install pre-commit
pre-commit install
pre-commit run --all-files
```

`ruff`, `mypy`, `markdownlint`, `yamllint`, `prettier`, `shellcheck` and
`vale` all run from `.pre-commit-config.yaml`, and the Lint workflow runs that
same file, so local and CI checks cannot drift apart. See
[CONTRIBUTING.md](CONTRIBUTING.md) for how findings are handled.

## License

MIT. See [LICENSE](LICENSE).
