# Kindle-Wetter

Erzeugt alle 15 Minuten ein Wetterbild (758 × 1024 Pixel, Graustufen) für einen Kindle Paperwhite 2
und veröffentlicht es über GitHub Pages. Der Kindle lädt nur noch das fertige PNG.

- Daten: [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), Regenradar: Deutscher Wetterdienst (DWD),
  Karte: © OpenStreetMap-Mitwirkende (die Kacheln liegen einmalig zwischengespeichert in `assets/`).
- Schrift: DejaVu Sans (freie Lizenz).
- Der Ort steckt nicht im Code, sondern in den Repository-Secrets `WETTER_LAT`, `WETTER_LON`, `WETTER_CITY`.

## Einrichtung
1. Secrets anlegen (Settings → Secrets and variables → Actions) oder mit `gh secret set`.
2. Settings → Pages → Source: *GitHub Actions*.
3. Workflow „Wetterbild" einmal von Hand starten (Actions → Run workflow).
4. Bild-Adresse: `https://<benutzer>.github.io/<repo>/weather.png`

## Lokal testen
```bash
pip install pillow
WETTER_LAT=… WETTER_LON=… WETTER_CITY=… python render.py out/weather.png
```
