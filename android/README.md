# Malaria Mukt â€” Android app

Native Android client (Kotlin + Jetpack Compose + Material 3) for the NCVBDC malaria platform. It talks to the same FastAPI backend as the web portal.

## Live APK
`release/MalariaMukt-v1.1.0.apk` is signed and connects to the live server **http://189.31.80.224:8090** by default, so it works on mobile data or any Wi-Fi. Install it on any Android 8.0+ phone (allow "Install unknown apps" when asked).

Rebuild: `.\gradlew.bat assembleRelease` (signing key in `keystore/`; keep it safe, because future updates must be signed with the same key).

Live API check: `.\gradlew.bat :app:testDebugUnitTest`.

## Run locally (development)
1. Start the backend so the phone can reach it:
   ```powershell
   cd backend
   uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```
2. Build and install:
   ```powershell
   cd android
   .\gradlew.bat installDebug      # or open the folder in Android Studio
   ```
   APK: `app/build/outputs/apk/debug/app-debug.apk`
3. In the app, tap the âš™ icon on the sign-in screen to set the server:
   - Emulator: `http://10.0.2.2:8000` (default)
   - Physical phone on same Wi-Fi: `http://<your-PC-LAN-IP>:8000`

Sandbox OTP for every role: `123456`.

## Screens
- **Sign-in**: 5-level role picker (Citizen, ANM/ASHA, PHC MO, DMHO, State/NCVBDC) with OTP
- **Dashboard**: IHIP M4 KPIs, RRT and low-stock alerts, species donut, cases by block, recent cases
- **Citizen home**: treatment progress ring, dose / fever logging, upcoming visits, prevention tips
- **Case registry**: search and species/state filters; new case form with live ICMR CDSS preview
- **Patient dossier**: overview, care plan, lab report upload and AI scan with auto-booking, weekly reports, visits, IHIP/ABDM sync
- **GIS foci map**: offline pinch-zoom map of case pins and pulsing 1 km RRT clusters, plus RRT dispatch
- **Stock & vector control**, **IHIP & ABDM sync**, **RAG malaria assistant**, **profile/settings**

