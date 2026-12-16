[app]

title = UMAR AI
package.name = umarai
package.domain = com.umarishaq

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,ttf,otf,mp3,wav

# Android launcher icon (place this PNG beside main.py)
icon.filename = %(source.dir)s/umar_ai_app_icon.png

version = 1.0.0

requirements = hostpython3==3.11.5,python3==3.11.5,kivy,requests,pyjnius
p4a.branch = v2024.01.21

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,RECORD_AUDIO

android.api = 35
android.minapi = 24

android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.enable_androidx = True

[buildozer]

log_level = 2
warn_on_root = 1
