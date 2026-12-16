# UMAR AI 2.0 — Gemini Live Android assistant

Created by Umar Ishaq · Tuxcis

This project keeps the original UMAR AI creator profile and assistant personality, upgrades the Kivy interface, and adds a WebSocket backend proxy for Gemini Live.

## Important reality checks

- This is a starter implementation and needs a real Android-device integration test. The Android `AudioRecord` / `AudioTrack` bridge can vary by device and Pyjnius/Buildozer versions.
- Gemini Live is a paid/limited-quota cloud service depending on the current Google AI plan, model and region. No one can guarantee lifetime-free access or unlimited usage.
- The backend must be deployed and reachable over `wss://`. A free host may sleep, impose limits or change its terms.
- Keep `GEMINI_API_KEY` only in the backend environment variables. Never commit it or place it in the APK.
- The default model ID is configurable. If Google changes model availability, update `GEMINI_LIVE_MODEL` to a currently enabled Live model in Google AI Studio documentation.
- Voice is set to `Kore`; supported voice names and language behavior depend on the selected Live model.

## A. Deploy backend

1. Create a private GitHub repository and upload this project.
2. Create a Render web service from the repository, using the included `render.yaml` blueprint (or create a Docker web service with root directory `backend`).
3. Add `GEMINI_API_KEY` in the service's environment settings. Do not add it to GitHub.
4. Deploy. Open the service URL ending in `/` and check that it returns `{"service":"UMAR AI Live","status":"running"}`.
5. Convert the service address to WebSocket form: `https://example.onrender.com` becomes `wss://example.onrender.com/ws`.
6. Copy that WSS URL. Free instances may sleep; the first connection can take time.

## B. Configure Android app

1. Open `main.py`.
2. Replace `wss://YOUR-BACKEND-DOMAIN/ws` with your deployed `wss://.../ws` URL, OR install the APK and enter it under Settings.
3. Do not enter the Gemini key in the app. It belongs only in backend environment settings.

## C. Build APK with GitHub Actions

1. Push the project to your GitHub repository, preserving `.github/workflows/build.yml`.
2. Open GitHub → Actions → Build UMAR AI APK.
3. Run the workflow or push to `main`.
4. Wait for the workflow to finish. Download the `UMAR-AI-APK` artifact and extract the ZIP.
5. Install the APK on your Android phone. Allow microphone permission.
6. Tap the microphone button to connect. Tap it again to stop.

## D. Troubleshooting

- `Please deploy the backend`: backend URL still contains the placeholder.
- `Could not connect`: check backend deployment, URL, TLS/WSS and whether free hosting is asleep.
- `Server administrator has not configured GEMINI_API_KEY`: set the secret in backend environment variables and redeploy.
- `model not found` / `unsupported model`: choose a currently available Live model and set `GEMINI_LIVE_MODEL`.
- No microphone: grant Android microphone permission in system App permissions.
- No audio: verify output volume, voice availability, and device support for AudioTrack.

## Known limitations of this starter

The Android client streams PCM audio in a simple WebSocket JSON/base64 envelope. It does not yet implement advanced echo cancellation, audio focus management, robust reconnect/resume, secure user authentication, or persistent server-side conversation storage. Do not expose the backend publicly for production use without adding authentication and rate limiting.
