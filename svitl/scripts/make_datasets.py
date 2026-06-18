from pathlib import Path
import sys
import shutil

import cv2
import geopandas as gpd
import numpy as np
import pandas as pd
from PIL import Image


TOTAL_PIXELS = 640 * 640 * 3
BIN5 = [1899, 1940, 1960, 1980, 2000, 2025]


if __name__ == "__main__":
    city = sys.argv[1]
    gpkg_paths = {fp.stem: fp for fp in Path("data/query_tables").glob("**/*.gpkg")}
    bldg = gpd.read_file(
        gpkg_paths[city], layer="buildings", columns=["bldg_id", "year"]
    )
    qt = gpd.read_file(gpkg_paths[city], layer="panos")
    qt["year"] = qt.bldg_id.map(bldg.set_index("bldg_id").year)
    qt["bin5"] = pd.cut(qt.year, BIN5)
    qt["label5"] = [f"{x.left + 1}_{x.right}" for x in qt.bin5]
    qt.set_index("img_id", inplace=True)
    imagery_dir = Path(f"imagery/{city}")
    imagery_dir.mkdir(exist_ok=True)
    shutil.unpack_archive(
        f"imagery/{city}.tar.gz", extract_dir=imagery_dir, format="gztar"
    )
    img_paths = sorted(imagery_dir.glob("**/*.jpg"))
    mask_paths = sorted(imagery_dir.glob("**/*.npy"))
    zipped = zip(img_paths, mask_paths)

    img_ids = []
    for img_path, mask_path in zipped:
        img = np.array(Image.open(img_path))
        mask = np.load(mask_path)
        bldg_pixels = img[mask == 2]
        n_bldg_pixels = np.count_nonzero(bldg_pixels)
        if n_bldg_pixels / TOTAL_PIXELS < 0.15:
            continue
        img_gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
        var_lap = cv2.Laplacian(img_gray[mask[:, :, 0] == 2], cv2.CV_64F, ksize=3).var()
        if var_lap < 700:
            continue
        img_ids.append(img_path.stem)

    proc_dir = Path(f"classification/images/label5")
    for label in qt['label5'].unique():
        (proc_dir / city / "train" / label).mkdir(parents=True, exist_ok=True)
        (proc_dir / city / "test" / label).mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng()
    samples = qt.loc[img_ids].groupby('label5').sample(300)
    split = round(0.8 * 300)
    img_lookup = {fp.stem: fp for fp in img_paths}
    for label in samples['label5'].unique():
        sample_ids = samples[samples['label5'] == label].index.values
        rng.shuffle(sample_ids)
        for img_id in sample_ids[:split]:
            from_path = img_lookup[img_id]
            to_path = proc_dir / city / "train" / label / f"{img_id}.jpg"
            shutil.copy(from_path, to_path)
        for img_id in sample_ids[split:]:
            from_path = img_lookup[img_id]
            to_path = proc_dir / city / "test" / label / f"{img_id}.jpg"
            shutil.copy(from_path, to_path)
    shutil.rmtree(imagery_dir)
