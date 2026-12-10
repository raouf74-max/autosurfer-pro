"""Récupération des élévations réelles via l'API Open-Meteo (sans clé).

Lot de 100 points maximum par requête, temporisation entre les lots et
nouvelles tentatives en cas de limite de débit (HTTP 429). En cas
d'échec définitif, les z restent inchangés (0) et le maillage
fonctionne quand même.
"""
import json
import time
import urllib.error
import urllib.request

API = "https://api.open-meteo.com/v1/elevation"
BATCH = 100
TIMEOUT = 10


def build_url(lats, lons):
    return (f"{API}?latitude={','.join(str(l) for l in lats)}"
            f"&longitude={','.join(str(l) for l in lons)}")


def fetch_elevations(points, log=None, pause=1.5, retries=3):
    """points [(lon, lat, z)] -> [(lon, lat, élévation)] ; échec -> z=0."""
    log = log or (lambda msg: None)
    out = []
    total = (len(points) + BATCH - 1) // BATCH
    for i in range(0, len(points), BATCH):
        chunk = points[i:i + BATCH]
        lats = [p[1] for p in chunk]
        lons = [p[0] for p in chunk]
        elevations = None
        for attempt in range(retries + 1):
            try:
                url = build_url(lats, lons)
                with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                elevations = data["elevation"]
                if len(elevations) != len(chunk):
                    raise ValueError("réponse incomplète")
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 429 and attempt < retries:
                    wait = 15 * (attempt + 1)
                    log(f"Élévations : limite de débit (429), nouvelle "
                        f"tentative dans {wait}s...")
                    time.sleep(wait)
                else:
                    break
            except Exception:
                break
        if elevations is not None:
            for p, ele in zip(chunk, elevations):
                out.append((p[0], p[1], float(ele)))
            log(f"Élévations : lot {i // BATCH + 1}/{total} récupéré "
                f"({len(chunk)} points)")
        else:
            log(f"Élévations : lot {i // BATCH + 1}/{total} échoué "
                f"(z=0 conservé)")
            out.extend((p[0], p[1], 0.0) for p in chunk)
        if i + BATCH < len(points):
            time.sleep(pause)
    return out
