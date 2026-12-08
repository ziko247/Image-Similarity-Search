import numpy as np
from PIL import Image
from skimage.feature import local_binary_pattern


def signatures(image):
    """Calcule les histogrammes HSV et LBP utilisés dans les notebooks."""
    rgb = image.convert("RGB").resize((256, 256), Image.Resampling.LANCZOS)
    hsv = np.asarray(rgb.convert("HSV"))
    gris = np.asarray(rgb.convert("L"))
    couleur, _ = np.histogramdd(
        hsv.reshape(-1, 3), bins=(8, 8, 8), range=((0, 256), (0, 256), (0, 256))
    )
    lbp = local_binary_pattern(gris, 8, 1, method="uniform")
    texture, _ = np.histogram(lbp, bins=np.arange(11))
    return (couleur / couleur.sum()).ravel(), texture / texture.sum()


def load_index(path):
    with np.load(path, allow_pickle=False) as index:
        paths = index["chemins"]
        categories = index["categories"]
        colors = index["couleurs"]
        textures = index["textures"]

    n = len(paths)
    if not n or paths.shape != (n,) or categories.shape != (n,) or (
        colors.shape != (n, 512) or textures.shape != (n, 10)
    ):
        raise ValueError("L’index ne correspond pas au format HSV et LBP du projet.")
    return paths, categories, colors, textures


def distances(histograms, signature):
    overlap = np.sqrt(histograms * signature).sum(axis=1)
    return np.sqrt(np.clip(1 - overlap, 0, 1))


def search(image, colors, textures):
    """Renvoie les trois premiers indices et les distances de fusion."""
    hsv, lbp = signatures(image)
    scores = 0.5 * (distances(colors, hsv) + distances(textures, lbp))
    return np.argsort(scores, kind="stable")[:3], scores
