# OTOMATİK SURFER PRO

Clone fonctionnel de l'application « AKINCI OTOMATİK SURFER » : automatisation
de Golden Software Surfer (grilles d'élévation, cartes relief/contour,
exports PNG/SRF), avec repli automatique sur un moteur de maillage Python pur
quand Surfer n'est pas disponible.

## Fonctionnalités (4 onglets)

| Onglet | Fonctions |
|---|---|
| **SURFER PRO DUAL** | fichier `.dat` commun, mode double Surfer (MOD1 + MOD2), 3 formats (TEMEL / GELIŞMIŞ / ULT) avec Nokta, Açı, Geçiş, Eşik, Medyan, Üst Çeyrek, Stat, Eleme ; options Aksları Kaldır / 3D / KONTUR ; boutons TÜM FORMATLARI ÇALIŞTIR, SONUÇLAR, PNG, SRF, RESET |
| **ELEVATION GALILO** | sélection KML, coordonnées Enlem/Boylam (masquage `***`, inversion lat/lon), Alan (m²), Grid aralığı (m), Izgara Yöntemi 1/2, Grid Sıfırla, WEB HARİTASINI AÇ (Google Maps), OLUŞTUR, KLASÖRÜ AÇ, dossier de sortie sur le Bureau, LOG TEMİZLE |
| **AUTOCLICKER** | clics automatiques à intervalle réglable, nombre fini ou infini, bouton gauche/droit/milieu |
| **JeoLidar (Fergani Pro V3)** | données terrain (2 sources), Surface (m²) / Grille (m), CRÉER LA GRILLE, NETTOYER, carte locale 127.0.0.1 (GRILLE EN LIGNE, Zoom, Mod 1-8), conversion UTM ↔ WGS84 (avec bande, ex. 37S), RÉINITIALISER ;
  liste de coordonnées (ajouter/modifier/supprimer/vider, export
  .dat), analyse IA (anomalies Élevé/Moyen/Faible), test de
  conformité KINZ (frontière KML), couches de fond (OSM/Esri/
  OpenTopoMap), élévations réelles (API Open-Meteo, repli hors ligne) |
| **FICHIERS DE SORTIE** | liste des fichiers des dossiers de sortie (nom, date, taille) |

Un écran d'accueil « Lisans Kontrolü » s'affiche au lancement (7 s, bouton
HEMEN BAŞLAT). **Il est purement informatif** : aucune protection DRD/HWID
n'est implémentée, les dates se règlent dans le fichier de configuration.

## Installation (Windows)

1. Installer Python 3.10+ : https://www.python.org/downloads/
2. Dans une console :
   ```bat
   pip install -r requirements.txt
   python main.py
   ```
3. Golden Software Surfer doit être installé pour les cartes relief/contour
   et les exports PNG/SRF (API COM `Surfer.Application`).

Sans Surfer (ou sur Linux/macOS pour les tests), l'application fonctionne
quand même : les grilles `.grd` (format Surfer ASCII « DSAA ») sont produites
par le moteur IDW intégré, seuls les exports PNG/SRF via Surfer sont absents.

## Sorties

- Dossier dual : à côté du `.dat` source — `AkinciGrid_DEFAULT_MODx_Fy.grd`
- Dossier élévation : `Bureau/AKINCI_Elevation/` — `AkinciGrid.dat`,
  `AkinciGrid.grd`, `<source>.png`, `<source>.srf`
- Dossier JeoLidar : `Bureau/AKINCI_JeoLidar/` — `JeoLidarGrid.grd` ;
  la carte locale sert la page sur `http://127.0.0.1:<port>` (écoute
  limitée à l'ordinateur local, aucune exposition réseau)

## Configuration

`%APPDATA%\OtomatikSurferPro\config.json` (créé au premier lancement) :
utilisateur, dates de licence affichées, paramètres des onglets.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Limites connues

- Les constantes d'algorithme Surfer (1 = Kriging, 2 = Inverse Distance)
  correspondent aux versions récentes de Surfer ; ajustez si besoin dans
  `app/core/surfer_auto.py`.
- L'auto-clicker nécessite `pyautogui` (Windows) ; sans lui, les clics sont
  simulés dans le journal.
