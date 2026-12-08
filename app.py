from pathlib import Path
from zipfile import BadZipFile

import streamlit as st
from PIL import Image, ImageOps

from image_search import load_index, search

DATA_DIR = Path(__file__).resolve().parent / "data"
GALLERY = DATA_DIR / "101_ObjectCategories"
INDEX = DATA_DIR / "index_caltech101.npz"


@st.cache_resource
def cached_index(path, modified_ns):
    # Le temps de modification invalide le cache après une réindexation.
    return load_index(path)


st.set_page_config(page_title="Recherche par image", layout="centered")
st.title("Recherche par image")
st.write("Importe une photo pour retrouver les trois images les plus proches dans Caltech-101.")
upload = st.file_uploader(
    "Image de requête", type=["jpg", "jpeg", "png", "webp"], max_upload_size=10
)

if not GALLERY.is_dir() or not INDEX.is_file():
    st.warning("Extrais Caltech-101 dans data/101_ObjectCategories, puis lance python build_index.py.")
    st.stop()

if upload is None:
    st.stop()

try:
    with Image.open(upload, formats=["JPEG", "PNG", "WEBP"]) as source:
        if source.width * source.height > 24_000_000:
            st.error("Cette photo dépasse 24 mégapixels. Réduis sa résolution et réessaie.")
            st.stop()
        query = ImageOps.exif_transpose(source).convert("RGB")
except (OSError, ValueError, Image.DecompressionBombError):
    st.error("L’image est illisible. Choisis un fichier JPEG, PNG ou WebP valide.")
    st.stop()

try:
    paths, categories, colors, textures = cached_index(INDEX, INDEX.stat().st_mtime_ns)
except (OSError, ValueError, KeyError, BadZipFile):
    st.error("L’index est illisible. Reconstruis-le avec python build_index.py.")
    st.stop()

preview = query.copy()
preview.thumbnail((400, 300))
st.image(preview, caption="Image de requête")
ranks, scores = search(query, colors, textures)
st.subheader("Images les plus proches")
st.caption("La distance combine la couleur et la texture. Plus elle est faible, plus les images se ressemblent.")
for rank, (column, index) in enumerate(zip(st.columns(3), ranks), 1):
    path = (GALLERY / paths[index]).resolve()
    if not path.is_relative_to(GALLERY.resolve()) or not path.is_file():
        column.warning("Image introuvable. Reconstruis l’index.")
        continue
    column.image(str(path), caption=f"{rank}. {categories[index]}", width="stretch")
    column.caption(f"Distance : {scores[index]:.3f}")
