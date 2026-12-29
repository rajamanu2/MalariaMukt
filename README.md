# NCVBDC National Malaria Elimination Platform (Web + Backend)

Government of India (MoHFW / NCVBDC / ICMR-NIMR) compliant web platform for malaria surveillance, ICMR clinical decision support, IHIP M1–M4 reporting, ABDM HL7 FHIR R4 interoperability, and GIS Rapid Response Team (RRT) command.

## Local Run
1. **Backend (FastAPI + SQLite):**
   ```powershell
   cd backend
   uv run uvicorn app.main:app --reload --port 8000
   ```
2. **Frontend (React + Vite + Leaflet):**
   ```powershell
   cd frontend
   npm.cmd install
   npm.cmd run dev
   ```
   Open `http://localhost:5173`.

## Production Deployment (KVA 2 / MeghRaj GI Cloud)
1. Build frontend: `cd frontend && npm.cmd run build`
2. Start PostGIS + FastAPI stack: `docker compose up -d --build`
3. FastAPI automatically serves `frontend/dist` on port `8000` behind your TLS 1.3 reverse proxy.
