from zipfile import ZipFile
import geopandas as gpd

from svitl.utils.common import get_bound_slice


VIARIA_COLS = ["id_tramo", "id_vial", "tipo_vild", "nombre", "nombre_alt", "geometry"]


def read_address_file(zip_path):
    files = ZipFile(zip_path).filelist
    for file in files:
        if file.filename.endswith('.gml'):
            return gpd.read_file(f'zip://{zip_path}!/{file.filename}', layer='Address')
    return None


def read_building_file(zip_path):
    files = ZipFile(zip_path).filelist
    for file in files:
        if file.filename.endswith('.building.gml'):
            return gpd.read_file(f'zip://{zip_path}!/{file.filename}')
    return None


def map_adr_str(adr_table, str_table):
    adr_to_str = {}
    for idx, row in adr_table.iterrows():
        near_adr = str_table.cx[get_bound_slice(row.buffered)]
        if near_adr.shape[0] == 1:
            adr_to_str[idx] = near_adr.index[0]
        elif near_adr.shape[0] > 1:
            adr_to_str[idx] = near_adr.geometry.distance(row.geometry).idxmin()
    return adr_to_str