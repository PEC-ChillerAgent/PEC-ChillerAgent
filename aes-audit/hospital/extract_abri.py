"""Read the embedded image of Table 4-6 from one specific local report.

No network access, embedded scans, raw measurements or external OCR models.
The digit templates are the ten printed column numbers of the local table.
This is a source-specific parser. It rejects other documents and revisions.
"""
import argparse
import hashlib
import io
from pathlib import Path
import sys

import hospital_check

PDF_SHA256 = "10b1e6154ab5509dd75d23353731bfe023cff7d467457faec9f2cfe0622d5195"
PAGE_INDEX = 63  # PDF page 64, printed page 49
SIZE = (1000, 678)
# Grid boundaries in the native embedded image. Row 0 contains the ten
# column numbers, row 9 is blank and the final row contains reported COP.
X = (288, 357, 427, 497, 566, 636, 705, 775, 845, 914, 984)
Y = (272, 299, 325, 351, 377, 403, 430, 456, 482, 508, 534, 560)


def table_mask(path):
    import pymupdf
    from PIL import Image

    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != PDF_SHA256:
        raise ValueError("PDF does not match the verified edition.")
    with pymupdf.open(stream=data, filetype="pdf") as document:
        page = document[PAGE_INDEX]
        if "4-6" not in page.get_text():
            raise ValueError("Missing Table 4-6 heading.")
        images = [ref for ref in page.get_images() if tuple(ref[2:4]) == SIZE]
        if len(images) != 1:
            raise ValueError("Table image was missing or ambiguous.")
        blob = document.extract_image(images[0][0])["image"]
    with Image.open(io.BytesIO(blob)) as image:
        if image.size != SIZE:
            raise ValueError("Unexpected embedded image dimensions.")
        # Digits are blue or black on white. Both have low red values.
        return np.asarray(image.convert("RGB"))[:, :, 0] < 190


def glyphs(mask, row, column):
    # Leave grid lines outside the crop. Split at empty columns.
    field = mask[Y[row] + 2:Y[row + 1] - 1, X[column] + 2:X[column + 1] - 1]
    ink = np.flatnonzero(field.any(axis=0))
    parts = []
    for run in np.split(ink, np.flatnonzero(np.diff(ink) > 1) + 1):
        if run.size:
            ys = np.flatnonzero(field[:, run].any(axis=1))
            parts.append(field[ys[0]:ys[-1] + 1, run[0]:run[-1] + 1])
    return parts


def stroke_points(mask):
    # Weight vertical position to distinguish upper and lower strokes.
    return np.array(np.nonzero(mask)).T * np.array([4, 1]) / (np.array(mask.shape) - 1)


def distance(a, b):
    delta = a[:, None, :] - b[None, :, :]
    distances = np.sqrt(np.sum(delta ** 2, axis=2))
    return distances.min(axis=0).mean() + distances.min(axis=1).mean()


def decode(mask, templates):
    h, w = mask.shape
    if h == 2 and w in (2, 3):
        return "."
    if h != 12 or w not in range(3, 8):
        raise ValueError("Unexpected digit shape.")
    # A 1 has the only narrow body. Check lower-left ink to distinguish
    # curved 6 and 8 strokes from the more open 5 and 3 at this resolution.
    if w <= 4:
        return "1"
    points = stroke_points(mask)
    best = int(np.argmin([distance(points, template) for template in templates]))
    if best == 5 and mask[0].sum() < 5 and mask[7, :2].any():
        return "6"
    if best == 3 and mask[4, :2].any() and mask[7, :2].any():
        return "8"
    return str(best)


def transcribe(mask):
    header = [glyphs(mask, 0, c) for c in range(10)]
    if [len(g) for g in header] != [1] * 9 + [2]:
        raise ValueError("Unreadable observation numbers.")
    if any(glyphs(mask, 9, c) for c in range(10)):
        raise ValueError("Expected a blank load row.")
    # Read 0 from the second glyph of the header 10, then 1 through 9.
    templates = [stroke_points(header[-1][1])]
    templates.extend(stroke_points(g[0]) for g in header[:9])
    lines = [hospital_check.COLUMNS]
    for c in range(10):
        fields = []
        for r in (1, 2, 3, 4, 5, 6, 7, 8, 10):
            fields.append("".join(decode(g, templates) for g in glyphs(mask, r, c)))
        lines.append(",".join(fields))
    return ("\n".join(lines) + "\n").encode("ascii")


def extract(source, destination):
    global np
    if destination.exists() or source.resolve() == destination.resolve():
        raise FileExistsError("Supply a new local CSV path. Existing files are never replaced.")
    import numpy as np
    data = transcribe(table_mask(source))
    # Fail closed. Validate order, column names, positive values and the
    # normalized transcription digest before retaining a new CSV.
    hospital_check.validate_stream(io.StringIO(data.decode("ascii")))
    with destination.open("xb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Local copy of the specified PDF")
    parser.add_argument("destination", type=Path, help="New local CSV path")
    args = parser.parse_args()
    try:
        extract(args.source, args.destination)
    except (OSError, ValueError, ImportError, ArithmeticError, RuntimeError, IndexError, KeyError) as exc:
        print(f"Extraction stopped. {exc}", file=sys.stderr)
        print("If this edition cannot be read, transcribe Table 4-6 manually as described in README.md. "
              "Do not bypass the digest check.", file=sys.stderr)
        return 1
    print("Verified all 90 fields of Table 4-6 and wrote the requested local CSV.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
