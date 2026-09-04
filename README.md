# FloodFax AI 🌊

An AI-driven geospatial platform for property-level flood risk assessment, vulnerability scoring, and mitigation analytics.

---

## Overview

**FloodFax AI** leverages spatial data, elevation profiles, and machine learning models to assess, predict, and visualize localized flood risks for residential and commercial properties.

* **Geospatial Risk Scoring:** Evaluates historical flood boundaries, precipitation trends, and regional topography.
* **Property-Level Reports:** Generates automated property vulnerability evaluations.
* **Modern Architecture:** Decoupled backend and frontend services designed for high throughput and containerized deployment.

---

## Tech Stack

* **Backend:** FastAPI (Python 3.11+), GeoPandas, Shapely
* **Frontend:** Next.js, React, Tailwind CSS
* **Database:** PostgreSQL with PostGIS extension
* **Containerization:** Docker & Docker Compose

---

## Project Structure

```text
floodfax-ai/
├── backend/            # FastAPI app, spatial algorithms & API endpoints
├── frontend/           # Next.js UI, dashboards & map visualizers
├── docker-compose.yml  # Multi-container service definitions
├── .env.example        # Environment variable template
└── README.md
