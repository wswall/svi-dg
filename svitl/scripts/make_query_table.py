import pickle
from pathlib import Path
import sys

import geopandas as gpd
import numpy as np
import pandas as pd
from pyproj import Transformer
from shapely import from_wkt, Point, get_coordinates
from shapely.ops import transform
from tqdm import tqdm

from svitl.gsv import StreetViewClient
from svitl.geo import (
    calc_angle,
    get_az,
    get_localized_az,
    calc_offset,
    find_target_point,
)


CLASS_BINS = [1899, 1940, 1960, 1980, 2000, 2025]
DATA_DIR = Path("data/query_tables")
OUTPUT_DIR = Path("data/panoramas")


def get_pano_ids(client, query_points):
    id_list = []
    locations = [{"lat": point.y, "lng": point.x} for point in query_points]
    l = len(locations)
    for ndx in range(0, l, 100):
        batch = locations[ndx : min(ndx + 100, l)]
        response = client.get_pano_ids(batch)
        id_list.extend(response["panoIds"])
    return id_list


if __name__ == "__main__":

    city = sys.argv[1]
    n_pano_queries = 1000
    n_img_queries = 500

    gpkg_path = list(DATA_DIR.glob(f"*/{city}.gpkg"))[0]
    country = gpkg_path.parent.name
    (OUTPUT_DIR / country / city).mkdir(parents=True, exist_ok=True)
    print(f"Reading GIS data from {gpkg_path} ...")
    gdf = gpd.read_file(gpkg_path, layer="buildings", use_arrow=True)
    gdf["bin"] = pd.cut(gdf.year, CLASS_BINS)
    gdf.dropna(subset=["bin"], inplace=True)

    if country == "france":
        to_wgs = Transformer.from_crs(
            crs_from=2154, crs_to=4326, always_xy=True
        ).transform
        from_wgs = Transformer.from_crs(
            crs_from=4326, crs_to=2154, always_xy=True
        ).transform
    else:
        to_wgs = Transformer.from_crs(
            crs_from=25830, crs_to=4326, always_xy=True
        ).transform
        from_wgs = Transformer.from_crs(
            crs_from=4326, crs_to=25830, always_xy=True
        ).transform

    n_pano_queries = min(n_pano_queries, gdf.bin.value_counts().min())
    sampled = gdf.groupby("bin", observed=True).sample(n_pano_queries)
    sampled["query_point"] = [
        transform(to_wgs, point) for point in from_wkt(sampled.query_point)
    ]
    sampled.set_index("bldg_id", inplace=True, drop=True)

    print(
        f"Getting panorama details for {n_pano_queries} X {len(CLASS_BINS) - 1} buildings in {city} ..."
    )

    gsv = StreetViewClient()
    pano_ids = get_pano_ids(gsv, sampled.query_point)
    bldg_panos = {}
    pano_meta = {}
    zipped = list(zip(sampled.index, pano_ids))
    for bldg_id, pano_id in tqdm(zipped):
        if not pano_id:
            continue
        bldg_panos[bldg_id] = [pano_id]
        if not pano_id in pano_meta:
            pano_meta[pano_id] = gsv.get_metadata(pano_id)
        meta = pano_meta[pano_id]
        if not "links" in meta:
            continue
        for link in meta["links"]:
            link_id = link["panoId"]
            bldg_panos[bldg_id].append(link_id)
            if not link_id in pano_meta:
                pano_meta[link_id] = gsv.get_metadata(link_id)

    with open(OUTPUT_DIR / country / city / "pano_meta.pkl", "wb") as pfile:
        pickle.dump(pano_meta, pfile)

    missing_coordinates = []
    for pano_id in pano_meta:
        if "lng" not in pano_meta[pano_id] or "lat" not in pano_meta[pano_id]:
            missing_coordinates.append(pano_id)
            continue
        point = Point(pano_meta[pano_id]["lng"], pano_meta[pano_id]["lat"])
        projected_point = transform(from_wgs, point)
        pano_meta[pano_id]["geometry"] = point
        pano_meta[pano_id]["projected"] = projected_point

    for pano_id in missing_coordinates:
        del pano_meta[pano_id]
        for bldg_id in bldg_panos:
            if pano_id in bldg_panos[bldg_id]:
                bldg_panos[bldg_id].remove(pano_id)

    print(f"Collected {len(pano_meta)} panoramas, building query table ...")
    res = []
    for bldg_idx in tqdm(bldg_panos):
        row = sampled.loc[bldg_idx]
        facade_endpoints = transform(to_wgs, row.geometry).boundary.geoms
        facade_az = get_az(facade_endpoints[0], facade_endpoints[1])
        data = []
        for pano_idx in bldg_panos[bldg_idx]:
            pano = pano_meta[pano_idx]
            if "google" not in pano["copyright"].lower():
                continue
            target_point = find_target_point(pano["projected"], row.geometry)
            pano_tgt_dist = pano["projected"].distance(target_point)
            if pano_tgt_dist > 25:
                continue
            target_az = get_az(pano["geometry"], transform(to_wgs, target_point))
            localized_az = get_localized_az(target_az, facade_az)
            if localized_az > 30:
                continue
            centroid_az = get_az(
                pano["geometry"], transform(to_wgs, row.geometry.centroid)
            )
            centroid_offset = calc_offset(target_az, centroid_az)
            if centroid_offset > 45:
                continue
            source_facade_vec = get_coordinates(pano["projected"]) - get_coordinates(
                row.geometry
            )
            fov = np.clip(
                calc_angle(source_facade_vec[0], source_facade_vec[1]), 60, 120
            )
            data.append(
                [
                    pano_idx,
                    localized_az + centroid_offset,
                    centroid_offset,
                    localized_az,
                    pano_tgt_dist,
                    target_az,
                    fov,
                ]
            )

        if data:
            res.append([bldg_idx, *min(data, key=lambda x: x[1])])

    cols = [
        "bldg_id",
        "pano_id",
        "focus",
        "centroid_offset",
        "localized_az",
        "pano_tgt_dist",
        "target_heading",
        "fov",
    ]
    query_df = pd.DataFrame(res, columns=cols)
    query_df["label"] = [
        f"{x.left + 1}_{x.right}" for x in query_df.bldg_id.map(sampled.bin)
    ]
    n_img_queries = min(query_df.label.value_counts().min(), n_img_queries)
    query_df = query_df.groupby("label", observed=True).sample(n_img_queries)
    query_df["img_id"] = query_df.index.astype(str).str.zfill(4)
    query_df["geometry"] = query_df.pano_id.map(lambda x: pano_meta[x]["geometry"])
    gpd.GeoDataFrame(query_df, crs=4326).to_file(gpkg_path, layer="panos")
    print(f"Queries for {query_df.shape[0]} images saved to {gpkg_path}")
