"""Serveur de carte local, écoute uniquement sur 127.0.0.1 (loopback).

Affiche la grille générée dans le navigateur (Leaflet via CDN) avec un
repli SVG si Internet n'est pas disponible.
"""
import http.server
import json
import threading
import webbrowser

LAYERS = {
    "Plan (OSM)": "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
    "Satellite (Esri)": ("https://server.arcgisonline.com/ArcGIS/rest/"
                         "services/World_Imagery/MapServer/tile/{z}/{y}/{x}"),
    "Relief (OpenTopoMap)": "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
}

_PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8">
<title>JeoLidar - Carte locale</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
  html, body, #map {{ height: 100%; margin: 0; }}
  #banner {{ position: absolute; z-index: 1000; top: 8px; left: 50%;
    transform: translateX(-50%); background: #1e3a5f; color: #fff;
    padding: 6px 14px; border-radius: 6px; font: 13px sans-serif; }}
</style></head>
<body>
<div id="map"></div>
<div id="banner">{banner}</div>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const DATA = {data};
try {{
  const map = L.map('map');
  L.tileLayer(DATA.layer, {{maxZoom: 19}}).addTo(map);
  L.polygon(DATA.bounds, {{color: 'red', weight: 2}}).addTo(map);
  if (DATA.kinz && DATA.kinz.length > 2)
    L.polygon(DATA.kinz, {{color: 'blue', weight: 2, fillOpacity: 0.1}})
      .addTo(map);
  DATA.points.forEach(p => L.circleMarker([p[1], p[0]],
    {{radius: 3, color: '#ff7800', fillOpacity: 0.8}}).addTo(map));
  map.fitBounds(DATA.bounds);
}} catch (e) {{
  document.getElementById('map').innerHTML =
    '<p style="padding:20px">Carte en ligne indisponible (hors ligne). ' +
    'Grille : ' + DATA.points.length + ' points.</p>';
}}
</script></body></html>"""


class GridServer:
    def __init__(self, log=None):
        self._log = log or (lambda msg: None)
        self._httpd = None
        self._thread = None
        self.url = None

    @property
    def running(self):
        return self._httpd is not None

    def start(self, points, bounds, banner="JeoLidar — grille locale",
              open_browser=True):
        self.stop()
        html = _PAGE.format(
            banner=banner,
            data=json.dumps({"points": points[:2000], "bounds": bounds}))
        handler = type("H", (http.server.BaseHTTPRequestHandler,), {
            "do_GET": lambda self, html=html: self._serve(html),
            "_serve": lambda self, html: (
                self.send_response(200),
                self.send_header("Content-Type", "text/html; charset=utf-8"),
                self.end_headers(),
                self.wfile.write(html.encode("utf-8")),
            ),
            "log_message": lambda *a, **k: None,
        })
        self._httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                                      handler)
        port = self._httpd.server_port
        self.url = f"http://127.0.0.1:{port}"
        self._thread = threading.Thread(target=self._httpd.serve_forever,
                                        daemon=True)
        self._thread.start()
        self._log(f"Carte locale : {self.url}")
        if open_browser:
            webbrowser.open(self.url)
        return self.url

    def stop(self):
        if self._httpd is not None:
            try:
                self._httpd.shutdown()
                self._httpd.server_close()
            except OSError:
                pass
            self._httpd = None
            self._thread = None
            self.url = None
            self._log("Serveur de carte arrêté")
