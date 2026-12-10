"""Lecture des coordonnées depuis un fichier KML."""
import xml.etree.ElementTree as ET


def parse_coordinates_text(text):
    points = []
    for token in text.split():
        parts = token.split(",")
        if len(parts) >= 2:
            try:
                lon = float(parts[0])
                lat = float(parts[1])
                ele = float(parts[2]) if len(parts) >= 3 else 0.0
            except ValueError:
                continue
            points.append((lon, lat, ele))
    return points


def parse_kml(path):
    """Retourne la liste des points (lon, lat, ele) de tous les placemarks."""
    tree = ET.parse(path)
    root = tree.getroot()
    points = []
    for coords in root.iter():
        tag = coords.tag.split("}")[-1]
        if tag in ("coordinates", "coord"):
            if coords.text:
                points.extend(parse_coordinates_text(coords.text.strip()))
    return points


def points_to_dat(points, dat_path):
    """Écrit les points au format .dat (x, y, z) lisible par Surfer."""
    with open(dat_path, "w", encoding="utf-8") as f:
        for lon, lat, ele in points:
            f.write(f"{lon}\t{lat}\t{ele}\n")
    return dat_path
