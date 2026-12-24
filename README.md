# FloodFax AI

Flood risk for one exact address, with the evidence behind every number.

[![FloodFax report for Velachery, Chennai](docs/preview.jpg)](https://floodfax-ai.vercel.app)

**Live:** https://floodfax-ai.vercel.app

## What it does
- Takes an address, a pair of coordinates or a Google Maps link.
- Scores flood risk from 0 to 100 and says what drives it.
- Draws the ground profile through the property and maps the water nearby.
- Suggests what to do about the risk, and exports the report as a PDF.

If a data source does not answer, the report says so and lowers its confidence. It never fills the gap with a guess.

## Where the data comes from
| Signal | Source |
|---|---|
| Elevation | SRTM 30 m, through OpenTopoData |
| Water, buildings and roads | OpenStreetMap, through Overpass |
| 30 years of daily rainfall | ERA5, through Open-Meteo |
| Satellite water history | Sentinel-2, through Google Earth Engine (optional, needs a key) |

## Built with
Python, FastAPI and ReportLab on the server. Next.js, TypeScript, Tailwind CSS and MapLibre on the web.

## Run it
Windows: double-click `run.bat`. macOS or Linux: `./run.sh`. With Docker: `docker compose up --build`.

Then open http://localhost:8000. No keys are needed to start. Optional settings are in `backend/.env.example`.

## Test it
```bash
cd backend
pip install -r requirements.txt pytest
python -m pytest
```

## Layout
```
backend/    the API: data sources, scoring, PDF reports
frontend/   the web app
infra/      the PostgreSQL and PostGIS schema, used when DATABASE_URL is set
```

## Good to know
This is a prototype. Do not use it as the only basis for buying a property. On the live demo, recent reports are visible to everyone and are cleared when the server restarts.
