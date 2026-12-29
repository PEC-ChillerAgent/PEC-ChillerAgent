"""Rebuild the revised figures and check them against the reference PNG fingerprints."""
import argparse
import concurrent.futures
import csv
import hashlib
import os
from pathlib import Path
import subprocess
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(number, data, output):
    stem = f'Fig{number:02d}'
    source = HERE / (stem.lower() + '.py')
    env = dict(os.environ, PEC_REPLAY_DATA=str(data), MPLBACKEND='Agg')
    subprocess.run([sys.executable, '-B', '-X', 'utf8', str(source)], env=env, cwd=output, check=True)
    png = output / (stem + '.png')
    with Image.open(png) as image:
        width, height = image.size
        pixels = hashlib.sha256(image.convert('RGBA').tobytes()).hexdigest()
    return dict(figure=stem, width=width, height=height, png_sha256=digest(png),
                rgba_sha256=pixels, pdf_sha256=digest(png.with_suffix('.pdf')),
                svg_sha256=digest(png.with_suffix('.svg')))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--data', type=Path, default=HERE.parents[1], help='Path to aes-replay')
    cli.add_argument('--output', type=Path, default=Path('revised_figures'))
    cli.add_argument('--jobs', type=int, default=1)
    args = cli.parse_args()
    data, output = args.data.resolve(), args.output.resolve()
    if not (data / 'study_design.json').is_file():
        cli.error('Specify the aes-replay root with --data.')
    if output.exists() and any(output.iterdir()):
        cli.error('Choose a new or empty output directory.')
    output.mkdir(parents=True, exist_ok=True)
    with (HERE / 'expected.csv').open(encoding='utf8', newline='') as f:
        baseline = {r['figure']: r for r in csv.DictReader(f)}
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        actual = list(pool.map(lambda n: check(n, data, output), range(1, 11)))
    failed = []
    for row in actual:
        stem = row['figure']
        ref = baseline[stem]
        differences = [key for key, value in row.items() if str(value) != ref[key]]
        print(stem, 'differences in ' + ', '.join(differences) if differences else 'all hashes match')
        if set(differences) & {'width', 'height', 'rgba_sha256'}:
            failed.append(stem)
    with (output / 'observed.csv').open('w', newline='', encoding='utf8') as f:
        writer = csv.DictWriter(f, fieldnames=actual[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(actual)
    if failed:
        raise SystemExit('Raster differences in ' + ', '.join(failed) + '. Check fonts and package versions.')


if __name__ == '__main__':
    main()
