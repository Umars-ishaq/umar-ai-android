[app]

title = UMAR AI
package.name = umarai
package.domain = com.umarishaq

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,json,ttf,otf,mp3,wav

version = 1.0.0

requirements = python3,kivy,requests,pyjnius
p4a.branch = develop

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,RECORD_AUDIO

android.api = 36
android.minapi = 24

android.ndk = 29
android.accept_sdk_license = True
android.archs = arm64-v8a
android.enable_androidx = True

[buildozer]

log_level = 2
warn_on_root = 1
