"""Configuration persistante de l'application (JSON)."""
import json
import os

APP_NAME = "OtomatikSurferPro"
CONFIG_FILE = "config.json"

DEFAULTS = {
    "user": "Utilisateur",
    "license": {"start": "30.07.2026", "end": "30.07.2027"},
    "dual": {
        "cift_mod": True,
        "dat": "",
        "aksil": True,
        "d3": False,
        "kontur": False,
        "formats": {
            "F1": {"nokta": 64, "aci": 90, "gecis": 12, "esik": 500,
                    "medyan": 0, "ust_ceyrek": 0, "stat": 49, "eleme": False},
            "F2": {"nokta": 64, "aci": 90, "gecis": 12, "esik": 0,
                    "medyan": 3, "ust_ceyrek": 3, "stat": 53, "eleme": False},
            "F3": {"nokta": 64, "aci": 90, "gecis": 12, "esik": 1000,
                    "medyan": 5, "ust_ceyrek": 5, "stat": 64, "eleme": False},
        },
    },
    "elevation": {
        "kml": "",
        "alan": 3000,
        "aralik": 1.5,
        "yontem": "Méthode 1",
        "gizle": True,
        "degistir": True,
        "klasor": "AKINCI_Elevation",
        "koordinat": "",
    },
    "autoclicker": {"interval": 1.0, "count": 0, "button": "left"},
    "jeolidar": {"source": "DONNÉES 2", "alan": "3000", "grid": "0.5",
                  "zoom": "15", "mod": "8", "format": "WGS84"},
}


def config_dir():
    if os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.expanduser("~/.config")
    path = os.path.join(base, APP_NAME)
    os.makedirs(path, exist_ok=True)
    return path


def config_path():
    return os.path.join(config_dir(), CONFIG_FILE)


def load():
    cfg = json.loads(json.dumps(DEFAULTS))
    try:
        with open(config_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        for section, values in data.items():
            if isinstance(values, dict) and isinstance(cfg.get(section), dict):
                cfg[section].update(values)
            else:
                cfg[section] = values
    except (OSError, ValueError):
        pass
    return cfg


def save(cfg):
    with open(config_path(), "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    return config_path()
