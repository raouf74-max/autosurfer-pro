"""Export KMZ : superpose une carte PNG sur le terrain dans Google Earth.

Un KMZ est une archive ZIP contenant un doc.kml (GroundOverlay) et
l'image PNG de la carte. Les points du programme sont en WGS84
(lon, lat, ele) : l'overlay est donc posé aux coordonnées réelles.
"""
import zipfile
from xml.sax.saxutils import escape


def points_bounds(points):
    """(lon, lat, ele)... -> (min_lon, min_lat, max_lon, max_lat)."""
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def is_wgs84(points):
    """True si les x/y ressemblent à des degrés (et pas des UTM)."""
    if not points:
        return False
    xs = [float(p[0]) for p in points]
    ys = [float(p[1]) for p in points]
    return (-180.0 <= min(xs) and max(xs) <= 180.0
            and -90.0 <= min(ys) and max(ys) <= 90.0)


def write_kmz(png_path, kmz_path, name, bounds, image_name="carte.png"):
    """bounds = (min_lon, min_lat, max_lon, max_lat) en degrés WGS84."""
    min_lon, min_lat, max_lon, max_lat = bounds
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        '<Document>\n'
        f'  <name>{escape(name)}</name>\n'
        '  <GroundOverlay>\n'
        f'    <name>{escape(name)}</name>\n'
        '    <Icon>\n'
        f'      <href>{escape(image_name)}</href>\n'
        '    </Icon>\n'
        '    <LatLonBox>\n'
        f'      <north>{max_lat:.8f}</north>\n'
        f'      <south>{min_lat:.8f}</south>\n'
        f'      <east>{max_lon:.8f}</east>\n'
        f'      <west>{min_lon:.8f}</west>\n'
        '    </LatLonBox>\n'
        '  </GroundOverlay>\n'
        '</Document>\n'
        '</kml>\n')
    with zipfile.ZipFile(kmz_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("doc.kml", kml)
        z.write(png_path, image_name)
    return kmz_path


def export_kmz(png_path, kmz_path, name, points):
    """Crée le KMZ si les points sont en WGS84 ; sinon retourne None."""
    if not is_wgs84(points):
        return None
    return write_kmz(png_path, kmz_path, name, points_bounds(points))
