# UMAR AI — Android APK project

**Created by Umar Ishaq**

A minimal Kivy Android app with Gemini chat, Android speech-to-text intent,
Android TextToSpeech, local conversation history, and an API-key settings screen.

## Important before building

- This is the Android application source project, not a prebuilt APK.
- Buildozer/Android SDK/NDK are needed to compile the APK. This project has not
  been compiled or tested on a physical Android device in this environment.
- The app requires internet access and a Gemini API key.
- The API key is entered in the app's Settings and stored in the app's private
  local data directory. Do not hardcode a personal key into a distributed APK.
- Voice recognition depends on an installed Android speech recognition service.
  Android may show its own permission or speech UI.
- The Gemini model is configured as `gemini-2.5-flash` in `main.py`; change it
  only to a model available to your API key/project.

## Build on Ubuntu / Debian / WSL

Install Buildozer prerequisites following the official Buildozer installation
guide, then:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip setuptools wheel
pip install buildozer cython
buildozer android debug
```

The debug APK is normally created under `bin/`.

For a release APK, configure signing and follow the Buildozer release instructions.
Do not distribute a debug APK as a production release.

## Run on Android

1. Install the APK.
2. Open UMAR AI.
3. Open Settings and paste your Gemini API key.
4. Send a message or tap Mic.
5. Android speech recognition fills the message field; the app submits it.
6. The speaker reads AI responses using Android TextToSpeech.

## Project files

- `main.py` — app UI, Gemini REST API, chat history, voice input/output.
- `buildozer.spec` — Android build configuration.

## Security notes

The app stores chat history and the API key in its private application data.
This is convenient for a personal prototype, but it is not a hardened secrets
vault. Anyone with access to the unlocked device/app data may be able to recover
the key. For a public app, use a backend service to protect the Gemini API key.
