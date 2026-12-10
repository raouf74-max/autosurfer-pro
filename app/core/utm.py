"""Conversion UTM <-> WGS84 (WGS84 / EPSG:4326 <-> EPSG:326xx / 327xx).

Implémentation en Python pur (séries de Krüger), sans dépendance externe.
"""
import math

K0 = 0.9996
E = 0.00669438
E2 = E * E
E3 = E2 * E
E_P2 = E / (1.0 - E)

SQRT_E = math.sqrt(1 - E)
_E = (1 - SQRT_E) / (1 + SQRT_E)
_E2 = _E * _E
_E3 = _E2 * _E
_E4 = _E3 * _E
_E5 = _E4 * _E

M1 = 1 - E / 4 - 3 * E2 / 64 - 5 * E3 / 256
M2 = 3 * E / 8 + 3 * E2 / 32 + 45 * E3 / 1024
M3 = 15 * E2 / 256 + 45 * E3 / 1024
M4 = 35 * E3 / 3072

P2 = 3.0 / 2 * _E - 27.0 / 32 * _E3 + 269.0 / 512 * _E5
P3 = 21.0 / 16 * _E2 - 55.0 / 32 * _E4
P4 = 151.0 / 96 * _E3 - 417.0 / 128 * _E5
P5 = 1097.0 / 512 * _E4

R = 6378137.0


def zone_number(lat, lon):
    if 56.0 <= lat < 64.0 and 3.0 <= lon < 12.0:
        return 32
    if 72.0 <= lat < 84.0:
        if 0.0 <= lon < 9.0:
            return 31
        if 9.0 <= lon < 21.0:
            return 33
        if 21.0 <= lon < 33.0:
            return 35
        if 33.0 <= lon < 42.0:
            return 37
    return int((lon + 180.0) / 6.0) % 60 + 1


def zone_to_central_meridian(zone):
    return (zone - 1) * 6 - 180 + 3


def latlon_to_utm(lat, lon, zone=None):
    """(lat, lon) degrés -> (easting, northing, zone)."""
    if not -80.0 <= lat <= 84.0:
        raise ValueError("Latitude hors zone UTM (-80..84)")
    if zone is None:
        zone = zone_number(lat, lon)
    elif not 1 <= zone <= 60:
        raise ValueError("Zone UTM invalide (1..60)")

    lat_rad = math.radians(lat)
    lat_sin = math.sin(lat_rad)
    lat_cos = math.cos(lat_rad)

    lat_tan = lat_sin / lat_cos
    lat_tan2 = lat_tan * lat_tan
    lat_tan4 = lat_tan2 * lat_tan2

    lon_rad = math.radians(lon)
    central_lon = zone_to_central_meridian(zone)
    central_lon_rad = math.radians(central_lon)

    n = R / math.sqrt(1 - E * lat_sin ** 2)
    c = E_P2 * lat_cos ** 2

    a = lat_cos * (lon_rad - central_lon_rad)
    a2 = a * a
    a3 = a2 * a
    a4 = a3 * a
    a5 = a4 * a
    a6 = a5 * a

    m = R * (M1 * lat_rad
             - M2 * math.sin(2 * lat_rad)
             + M3 * math.sin(4 * lat_rad)
             - M4 * math.sin(6 * lat_rad))

    easting = K0 * n * (a
                        + (1 - lat_tan2 + c) * a3 / 6
                        + (5 - 18 * lat_tan2 + lat_tan4
                           + 72 * c - 58 * E_P2) * a5 / 120) + 500000.0

    northing = K0 * (m + n * lat_tan * (a2 / 2
                    + (5 - lat_tan2 + 9 * c + 4 * c ** 2) * a4 / 24
                    + (61 - 58 * lat_tan2 + lat_tan4 + 600 * c
                       - 330 * E_P2) * a6 / 720))

    if lat < 0:
        northing += 10000000.0
    return easting, northing, zone


def utm_to_latlon(easting, northing, zone, northern=True):
    """(easting, northing, zone) -> (lat, lon) degrés."""
    if not 1 <= zone <= 60:
        raise ValueError("Zone UTM invalide (1..60)")
    if not northern:
        northing -= 10000000.0

    x = easting - 500000.0
    y = northing

    m = y / K0
    mu = m / (R * M1)

    p_rad = (mu
             + P2 * math.sin(2 * mu)
             + P3 * math.sin(4 * mu)
             + P4 * math.sin(6 * mu)
             + P5 * math.sin(8 * mu))

    p_sin = math.sin(p_rad)
    p_sin2 = p_sin * p_sin
    p_cos = math.cos(p_rad)

    p_tan = p_sin / p_cos
    p_tan2 = p_tan * p_tan
    p_tan4 = p_tan2 * p_tan2

    eps = E / (1 - E)
    n1 = R / math.sqrt(1 - E * p_sin2)
    t1 = n1 * p_tan
    c1 = eps * p_cos ** 2

    r1 = n1 * (1 - E) / (1 - E * p_sin2)
    d = x / (n1 * K0)
    d2 = d * d
    d3 = d2 * d
    d4 = d3 * d
    d5 = d4 * d
    d6 = d5 * d

    lat = p_rad - (n1 * p_tan / r1) * (d2 / 2
          - (5 + 3 * p_tan2 + 10 * c1 - 4 * c1 ** 2 - 9 * eps) * d4 / 24
          + (61 + 90 * p_tan2 + 298 * c1 + 45 * p_tan4 - 252 * eps
             - 3 * c1 ** 2) * d6 / 720)

    lon = (d - (1 + 2 * p_tan2 + c1) * d3 / 6
           + (5 - 2 * c1 + 28 * p_tan2 - 3 * c1 ** 2 + 8 * eps
              + 24 * p_tan4) * d5 / 120) / p_cos

    return math.degrees(lat), math.degrees(lon) + zone_to_central_meridian(zone)


BANDS = "CDEFGHJKLMNPQRSTUVWX"


def band_letter(lat):
    """Lettre de bande de latitude (C..X) pour une latitude en degrés."""
    idx = int((lat + 80.0) / 8.0)
    return BANDS[max(0, min(idx, len(BANDS) - 1))]


def band_to_northern(band):
    return band.upper() in "NPQRSTUVWX"


def latlon_to_utm_full(lat, lon, zone=None):
    """(lat, lon) -> (easting, northing, zone, bande)."""
    easting, northing, zn = latlon_to_utm(lat, lon, zone)
    return easting, northing, zn, band_letter(lat)
