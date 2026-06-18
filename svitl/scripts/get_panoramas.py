from io import BytesIO
from pathlib import Path
import sys

import geopandas as gpd
from PIL import Image, UnidentifiedImageError
from tqdm import tqdm

from svitl.gsv import StreetViewClient


DATA_DIR = Path("data/query_tables/")
OUTPUT_DIR = Path("data/panoramas/")


if __name__ == "__main__":

    city = sys.argv[1]

    print("Getting query table")
    gpkg_path = list(DATA_DIR.glob(f"*/{city}.gpkg"))[0]
    country = gpkg_path.parent.name
    query_df = gpd.read_file(gpkg_path, layer="panos", use_arrow=True)

    img_dir = OUTPUT_DIR / country / city / "images"
    img_paths = list(img_dir.glob("*/*.jpg"))
    if img_paths:
        downloaded_ids = [fp.stem for fp in img_paths]
        query_df.drop(
            query_df[query_df.img_id.isin(downloaded_ids)].index, inplace=True
        )

    print(f"Collecting {query_df.shape[0]} images...")
    for subdir in query_df.img_id.str.slice(0, 2).unique():
        (img_dir / subdir).mkdir(parents=True, exist_ok=True)

    gsv = StreetViewClient()
    for idx in tqdm(query_df.index):
        qrow = query_df.loc[idx]
        img_bytes = gsv.get_image(
            qrow.pano_id, heading=qrow.target_heading, fov=qrow.fov, pitch=20
        )
        try:
            img = Image.open(BytesIO(img_bytes))
        except UnidentifiedImageError:
            print(f"Could not identify image for pano_id {qrow.pano_id}, skipping.")
            continue
        img.save(
            img_dir / qrow.img_id[:2] / f"{qrow.img_id}.jpg",
            "JPEG",
            quality=95,
            optimize=True,
        )
