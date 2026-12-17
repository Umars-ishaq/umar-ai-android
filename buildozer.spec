[app]
title = UMAR AI
package.name = umarai
package.domain = com.tuxcis
source.dir = .
source.include_exts = py,png,jpg,kv,json
version = 2.0.0
requirements = python3,kivy,requests==2.32.5,charset-normalizer==3.4.4,websocket-client,pyjnius
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO,MODIFY_AUDIO_SETTINGS
android.api = 35
android.minapi = 24
android.ndk = 27c
android.archs = arm64-v8a
android.allow_backup = False
android.enable_androidx = True
p4a.bootstrap = sdl2
[buildozer]
log_level = 2
warn_on_root = 1
