from pathlib import Path
from time import perf_counter
from uuid import uuid4

import numpy as np
from PIL import Image

from image_search import load_index, signatures

DATA_DIR = Path(__file__).resolve().parent / "data"


def build_index(data_dir):
    base = data_dir / "101_ObjectCategories"
    paths = sorted(p for p in base.glob("*/*.jpg") if p.parent.name != "BACKGROUND_Google")
    if not paths:
        raise SystemExit(f"Aucun JPEG trouvé dans {base}. Extrais Caltech-101 à cet emplacement.")

    start = perf_counter()
    paths_kept, categories, colors, textures = [], [], [], []
    for i, path in enumerate(paths, 1):
        try:
            with Image.open(path) as image:
                hsv, lbp = signatures(image)
        except (OSError, ValueError) as error:
            print(f"Image ignorée : {path} ({error})")
        else:
            paths_kept.append(path.relative_to(base).as_posix())
            categories.append(path.parent.name)
            colors.append(hsv)
            textures.append(lbp)
        if i % 1000 == 0:
            print(f"{i}/{len(paths)} images examinées", flush=True)

    if not paths_kept:
        raise SystemExit("Aucune image lisible. L’index existant a été conservé.")

    output = data_dir / "index_caltech101.npz"
    temp = output.with_suffix(f".{uuid4().hex}.npz")
    arrays = (
        np.asarray(paths_kept),
        np.asarray(categories),
        np.asarray(colors, dtype=np.float32),
        np.asarray(textures, dtype=np.float32),
    )
    try:
        np.savez_compressed(temp, **dict(zip(("chemins", "categories", "couleurs", "textures"), arrays)))
        if not all(np.array_equal(saved, expected) for saved, expected in zip(load_index(temp), arrays)):
            raise OSError("La vérification de l’index temporaire a échoué.")
        temp.replace(output)
    finally:
        temp.unlink(missing_ok=True)

    count = len(paths_kept)
    print(f"{count} images indexées, {len(paths) - count} ignorées, {perf_counter() - start:.1f} s sur CPU.")
    print(output)


if __name__ == "__main__":
    build_index(DATA_DIR)
