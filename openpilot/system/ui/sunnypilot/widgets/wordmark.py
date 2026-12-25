"""
Copyright (c) 2021-, sunnypilot, and a number of other contributors.

This file is part of sunnypilot and is licensed under the MIT License.
See the LICENSE.md file in the root directory for more details.

The PixelPilot name in square blocks.
"""
from openpilot.system.ui.sunnypilot.widgets.pixels import CORAL, GOLD, WHITE, block, color, mix

LETTERS = {
  "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
  "i": ("#", ".", "#", "#", "#", "#", "#"),
  "x": (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
  "e": (".....", ".....", ".###.", "#...#", "#####", "#....", ".####"),
  "l": ("#",) * 7,
  "o": (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
  "t": (".#..", ".#..", "####", ".#..", ".#..", ".#..", "..##"),
}
FIRST, SECOND = "Pixel", "Pilot"  # in color, and in white
ROWS = 7


def layout() -> tuple[list[tuple[int, int, bool]], int, int]:
  """Every block as column, row and whether it is in the first word. Then how wide the first word and all of it are."""
  blocks, x, first_width = [], 0, 0
  for i, letter in enumerate(FIRST + SECOND):
    if i == len(FIRST):
      first_width = x - 1
    cells = LETTERS[letter]
    blocks += [(x + column, row, i < len(FIRST)) for row, line in enumerate(cells) for column, cell in enumerate(line) if cell == "#"]
    x += len(cells[0]) + 1
  return blocks, first_width, x - 1


BLOCKS, FIRST_WIDTH, COLUMNS = layout()


def draw_wordmark(x: float, y: float, size: int, alpha: float = 1.0, shadow: int = 0) -> None:
  """x and y are its top left corner, size is that of one block. It is COLUMNS wide and ROWS high."""
  if shadow:
    for column, row, _ in BLOCKS:
      block(x + column * size + shadow, y + row * size + shadow, size, size, color((0, 0, 0), 0.4 * alpha))
  for column, row, first in BLOCKS:
    block(x + column * size, y + row * size, size, size, color(mix(CORAL, GOLD, column / FIRST_WIDTH) if first else WHITE, alpha))
