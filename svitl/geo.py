import numpy as np
import pandas as pd
from shapely import Point, LineString, get_coordinates
from pyproj import Geod


geod = Geod(ellps="WGS84")


def calc_angle(vector1, vector2):
    length_prod = np.linalg.norm(vector1) * np.linalg.norm(vector2)
    angle = np.arccos(np.dot(vector1, vector2) / length_prod)
    return np.degrees(angle)


def expand_line(line, dist):
    coords = get_coordinates(line)
    t = -(dist / 2) / line.length
    p1 = (coords * np.array([[1 - t], [t]])).sum(axis=0)
    t = (line.length + (dist / 2)) / line.length
    p2 = (coords * np.array([[1 - t], [t]])).sum(axis=0)
    return LineString([Point(p1), Point(p2)])


def get_localized_az(view_az, building_az):
    view_az = view_az if view_az <= 180 else view_az - 180
    building_az = building_az if building_az <= 180 else building_az - 180
    return np.abs(90 - np.abs(view_az - building_az))


def calc_pitch(distance, min_elev, max_elev, pano_elev):
    if pd.isna(min_elev) or pd.isna(max_elev):
        return 20
    vert_angle = calc_angle(
        np.array([distance, min_elev - pano_elev]),
        np.array([distance, max_elev - pano_elev]),
    )
    return round(vert_angle / 2)


def get_az(point_1, point_2):
    az = geod.inv(point_1.x, point_1.y, point_2.x, point_2.y)[0]
    return az if az > 0 else az + 360


def find_target_point(source_point, facade_line):
    vectors = get_coordinates(source_point) - get_coordinates(facade_line)
    angle = calc_angle(vectors[0], vectors[1]) / 2
    rot = np.array(
        [
            [np.cos(np.radians(angle)), -np.sin(np.radians(angle))],
            [np.sin(np.radians(angle)), np.cos(np.radians(angle))],
        ]
    )
    expansion = source_point.distance(facade_line.centroid) * 10
    rotated = Point(get_coordinates(source_point) + (vectors[0] @ rot))
    view_line = expand_line(LineString([source_point, rotated]), expansion)
    if not view_line.intersects(facade_line):
        rotated = Point(get_coordinates(source_point) + (vectors[0] @ rot.T))
        view_line = expand_line(LineString([source_point, rotated]), expansion)
    return facade_line.intersection(view_line)


def calc_offset(source_target_az, source_centroid_az):
    source_target_az = (
        source_target_az if source_target_az <= 180 else np.abs(source_target_az - 360)
    )
    source_centroid_az = (
        source_centroid_az
        if source_centroid_az <= 180
        else np.abs(source_centroid_az - 360)
    )
    return np.abs(source_target_az - source_centroid_az)
