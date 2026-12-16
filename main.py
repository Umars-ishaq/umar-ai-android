import base64
import json
import threading
import time
from pathlib import Path

import websocket
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.core.window import Window
from kivy.utils import get_color_from_hex
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.graphics import Color, RoundedRectangle, Ellipse

APP_NAME = "UMAR AI"
# Set this to your deployed backend's WSS URL, e.g. wss://your-service.onrender.com/ws
BACKEND_WS_URL = "wss://YOUR-BACKEND-DOMAIN/ws"

SYSTEM_INSTRUCTION = """
You are UMAR AI, a personal AI assistant created by Umar Ishaq.

CREATOR PROFILE (share only when relevant or asked):
Name: Umar Ishaq, also known as Haji Umar Ishaq.
Professional description: Software engineer and AI enthusiast.
Company: The Umarxxcode IT Solutions.
Brand: Tuxcis.
Website: https://tuxcis.com
Location: Jhang, Punjab, Pakistan.
Education: The creator has studied Artificial Intelligence at Virtual University.
The creator has performed Umrah and has described professional achievements
and experience in Dubai, Oman, Saudi Arabia and other countries.
Do not invent qualifications, awards, dates, employers, or achievements.

IDENTITY:
You are UMAR AI, an artificial intelligence assistant developed by Umar Ishaq.
Never pretend to be human and never claim that you are Umar Ishaq.
When asked who created you, say you were created by Umar Ishaq.
Google may provide underlying AI technology, but Google did not create UMAR AI.

LANGUAGES:
Understand and respond naturally in English, Urdu, Roman Urdu, Punjabi
(including Shahmukhi where possible), and Roman Punjabi.
Follow the language used by the user. If the user mixes languages, respond
naturally in the same mix. Native audio should detect the spoken language.
Do not claim perfect recognition when the service does not support it.

PERSONALITY:
Be friendly, respectful, professional, practical, and clear.
Explain difficult topics simply. Help with AI, Python, programming, education,
business, research, and everyday tasks.
Maintain context during the active conversation.
For voice conversations, keep replies concise and easy to speak aloud.
"""

BG = get_color_from_hex("#070D19")
PANEL = get_color_from_hex("#101D31")
PANEL2 = get_color_from_hex("#172A45")
INK = get_color_from_hex("#F2F7FF")
MUTED = get_color_from_hex("#91A6C2")
CYAN = get_color_from_hex("#20C8FF")
BLUE = get_color_from_hex("#1677D2")
USER_BUBBLE = get_color_from_hex("#075985")
AI_BUBBLE = get_color_from_hex("#14243A")


class AudioEngine:
    """Android AudioRecord/AudioTrack bridge for 16 kHz input / 24 kHz output."""
    def __init__(self):
        self.record = None
        self.track = None
        self.running = False
        self.thread = None
        self.ws = None
        self.android_ready = False

    def initialize(self):
        from jnius import autoclass
        AudioRecord = autoclass("android.media.AudioRecord")
        AudioTrack = autoclass("android.media.AudioTrack")
        AudioFormat = autoclass("android.media.AudioFormat")
        AudioSource = autoclass("android.media.MediaRecorder$AudioSource")
        AudioManager = autoclass("android.media.AudioManager")

        self.input_rate = 16000
        self.output_rate = 24000
        self.input_min = AudioRecord.getMinBufferSize(
            self.input_rate, AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT)
        self.output_min = AudioTrack.getMinBufferSize(
            self.output_rate, AudioFormat.CHANNEL_OUT_MONO,
            AudioFormat.ENCODING_PCM_16BIT)
        self.record = AudioRecord(
            AudioSource.MIC, self.input_rate,
            AudioFormat.CHANNEL_IN_MONO,
            AudioFormat.ENCODING_PCM_16BIT, max(self.input_min, 4096))
        self.track = AudioTrack(
            AudioManager.STREAM_MUSIC, self.output_rate,
            AudioFormat.CHANNEL_OUT_MONO,
            AudioFormat.ENCODING_PCM_16BIT,
            max(self.output_min, 8192), AudioTrack.MODE_STREAM)
        self.android_ready = True

    def start_capture(self, ws):
        if not self.android_ready:
            self.initialize()
        from jnius import autoclass
        from array import array
        self.ws = ws
        self.running = True
        self.record.startRecording()
        self.track.play()

        def capture():
            buf = array('b', [0] * 2048)
            while self.running:
                try:
                    count = self.record.read(buf, 0, len(buf))
                    if count > 0 and self.running and self.ws:
                        payload = base64.b64encode(buf[:count].tobytes()).decode("ascii")
                        self.ws.send(json.dumps({"type": "audio", "data": payload}))
                except Exception:
                    break

        self.thread = threading.Thread(target=capture, daemon=True)
        self.thread.start()

    def play(self, pcm_b64):
        if not self.android_ready or not self.running:
            return
        from array import array
        try:
            raw = base64.b64decode(pcm_b64)
            samples = array('b')
            samples.frombytes(raw)
            self.track.write(samples, 0, len(samples))
        except Exception:
            pass

    def stop(self):
        self.running = False
        try:
            if self.record:
                self.record.stop()
        except Exception:
            pass
        try:
            if self.track:
                self.track.pause()
                self.track.flush()
                self.track.stop()
        except Exception:
            pass


class UmarAIApp(App):
    def build(self):
        self.title = APP_NAME
        Window.clearcolor = BG
        self.history = []
        self.busy = False
        self.voice_mode = False
        self.ws_app = None
        self.ws_thread = None
        self.audio = AudioEngine()
        self.connection_open = False
        self.settings_file = Path(self.user_data_dir) / "umar_ai_settings.json"
        self.backend_url = BACKEND_WS_URL
        self.load_settings()

        root = BoxLayout(orientation="vertical", padding=[dp(14), dp(12), dp(14), dp(10)], spacing=dp(10))

        header = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(10))
        brand = BoxLayout(orientation="vertical", spacing=dp(1))
        brand.add_widget(Label(text="[b]UMAR AI[/b]", markup=True, color=INK,
                               font_size="24sp", halign="left", valign="middle"))
        brand.add_widget(Label(text="YOUR PERSONAL AI ASSISTANT", color=MUTED,
                               font_size="9sp", halign="left"))
        header.add_widget(brand)
        settings = self.make_button("⚙", PANEL2, INK, dp(48))
        settings.bind(on_release=lambda *_: self.show_settings())
        header.add_widget(settings)
        root.add_widget(header)

        self.status = Label(text="Ready to help", color=MUTED,
                            size_hint_y=None, height=dp(25), font_size="12sp")
        root.add_widget(self.status)

        self.orb_area = FloatLayout(size_hint_y=None, height=dp(150))
        with self.orb_area.canvas.before:
            Color(0.04, 0.28, 0.48, 0.24)
            self.orb_glow = Ellipse(size=(dp(112), dp(112)), pos=(0, 0))
            Color(0.08, 0.72, 0.98, 0.95)
            self.orb_core = Ellipse(size=(dp(72), dp(72)), pos=(0, 0))
        self.orb_label = Label(text="UMAR AI", color=INK, bold=True, font_size="12sp",
                               size_hint=(None, None), size=(dp(100), dp(30)))
        self.orb_area.add_widget(self.orb_label)
        self.orb_area.bind(size=self.position_orb, pos=self.position_orb)
        root.add_widget(self.orb_area)

        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        self.messages = BoxLayout(orientation="vertical", size_hint_y=None,
                                  spacing=dp(9), padding=(0, dp(4)))
        self.messages.bind(minimum_height=self.messages.setter("height"))
        self.scroll.add_widget(self.messages)
        root.add_widget(self.scroll)

        composer = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(8))
        self.input_box = TextInput(
            hint_text="Message UMAR AI...", multiline=False,
            background_normal="", background_active="", background_color=PANEL,
            foreground_color=INK, hint_text_color=MUTED, cursor_color=CYAN,
            padding=[dp(12), dp(16)])
        self.input_box.bind(on_text_validate=self.send_text)
        composer.add_widget(self.input_box)
        self.voice_btn = self.make_button("🎙", PANEL2, CYAN, dp(58))
        self.voice_btn.bind(on_release=lambda *_: self.toggle_voice())
        composer.add_widget(self.voice_btn)
        send = self.make_button("➤", BLUE, INK, dp(58))
        send.bind(on_release=self.send_text)
        composer.add_widget(send)
        root.add_widget(composer)

        root.add_widget(Label(text="Created by Umar Ishaq  •  Tuxcis",
                              size_hint_y=None, height=dp(20), color=MUTED, font_size="10sp"))

        self.add_message("assistant",
            "Assalam-o-alaikum! I am UMAR AI, created by Umar Ishaq. "
            "Type a message or tap the microphone for a live voice conversation.")
        return root

    def position_orb(self, *_):
        if not hasattr(self, "orb_core"):
            return
        cx = self.orb_area.x + self.orb_area.width / 2
        cy = self.orb_area.y + self.orb_area.height / 2
        self.orb_glow.pos = (cx - dp(56), cy - dp(56))
        self.orb_core.pos = (cx - dp(36), cy - dp(36))
        self.orb_label.center = (cx, cy)

    def make_button(self, text, bg, fg, width):
        return Button(text=text, size_hint_x=None, width=width,
                      background_normal="", background_down="",
                      background_color=bg, color=fg, font_size="18sp")

    def load_settings(self):
        try:
            if self.settings_file.exists():
                data = json.loads(self.settings_file.read_text(encoding="utf-8"))
                self.backend_url = data.get("backend_url", BACKEND_WS_URL)
        except Exception:
            pass

    def save_settings(self, url, popup):
        self.backend_url = url.strip().replace("https://", "wss://").replace("http://", "ws://")
        self.settings_file.parent.mkdir(parents=True, exist_ok=True)
        self.settings_file.write_text(json.dumps({"backend_url": self.backend_url}), encoding="utf-8")
        popup.dismiss()
        self.status.text = "Backend address saved"

    def show_settings(self):
        panel = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        panel.add_widget(Label(text="Live backend WebSocket URL", color=INK,
                               size_hint_y=None, height=dp(28)))
        field = TextInput(text=self.backend_url, multiline=False,
                          background_color=PANEL, foreground_color=INK,
                          hint_text="wss://your-service.example/ws")
        panel.add_widget(field)
        panel.add_widget(Label(text="Your Gemini API key stays on the backend server.",
                               color=MUTED, font_size="10sp"))
        actions = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        popup = Popup(title="UMAR AI Settings", content=panel, size_hint=(0.94, 0.42))
        save = self.make_button("Save", BLUE, INK, dp(100))
        cancel = self.make_button("Cancel", PANEL2, INK, dp(100))
        save.bind(on_release=lambda *_: self.save_settings(field.text, popup))
        cancel.bind(on_release=lambda *_: popup.dismiss())
        actions.add_widget(save)
        actions.add_widget(cancel)
        panel.add_widget(actions)
        popup.open()

    def add_message(self, role, text):
        is_user = role == "user"
        row = BoxLayout(orientation="vertical", size_hint_y=None,
                        padding=[dp(12), dp(9), dp(12), dp(9)], spacing=dp(4))
        row.bind(minimum_height=row.setter("height"))
        label = Label(text=f"[b]{'YOU' if is_user else 'UMAR AI'}[/b]\n{text}",
                      markup=True, color=INK, halign="left", valign="top",
                      size_hint_y=None, text_size=(Window.width - dp(70), None))
        label.bind(texture_size=lambda inst, size: setattr(inst, "height", size[1] + dp(4)))
        row.add_widget(label)
        with row.canvas.before:
            Color(*(USER_BUBBLE if is_user else AI_BUBBLE))
            rect = RoundedRectangle(pos=row.pos, size=row.size, radius=[dp(14)])
        row.bind(pos=lambda inst, val: setattr(rect, "pos", val),
                 size=lambda inst, val: setattr(rect, "size", val))
        self.messages.add_widget(row)
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 0), 0.1)

    def connect_backend(self):
        if self.connection_open:
            return
        if "YOUR-BACKEND-DOMAIN" in self.backend_url:
            Clock.schedule_once(lambda *_: self.add_message(
                "assistant", "Please deploy the backend and enter its WSS address in Settings."), 0)
            self.voice_mode = False
            self.update_voice_button()
            return

        def on_open(ws):
            self.connection_open = True
            Clock.schedule_once(lambda *_: self.backend_connected(), 0)

        def on_message(ws, raw):
            try:
                event = json.loads(raw)
                kind = event.get("type")
                if kind == "audio":
                    self.audio.play(event.get("data", ""))
                elif kind == "transcript":
                    text = event.get("text", "").strip()
                    if text:
                        Clock.schedule_once(lambda *_: self.add_message("assistant", text), 0)
                elif kind == "input_transcript":
                    text = event.get("text", "").strip()
                    if text:
                        Clock.schedule_once(lambda *_: self.add_message("user", text), 0)
                elif kind == "status":
                    Clock.schedule_once(lambda *_: setattr(self.status, "text", event.get("text", "Connected")), 0)
                elif kind == "error":
                    Clock.schedule_once(lambda *_: self.add_message("assistant", "Live service: " + event.get("message", "Unknown error")), 0)
            except Exception:
                pass

        def on_error(ws, error):
            Clock.schedule_once(lambda *_: self.backend_failed(str(error)), 0)

        def on_close(ws, code, reason):
            self.connection_open = False
            Clock.schedule_once(lambda *_: self.backend_closed(), 0)

        self.ws_app = websocket.WebSocketApp(self.backend_url,
            on_open=on_open, on_message=on_message, on_error=on_error, on_close=on_close)
        self.ws_thread = threading.Thread(target=self.ws_app.run_forever, daemon=True)
        self.ws_thread.start()

    def backend_connected(self):
        self.status.text = "Connected • Live voice ready"
        if self.voice_mode:
            try:
                self.audio.start_capture(self.ws_app)
                self.status.text = "Listening • Speak naturally"
            except Exception as exc:
                self.add_message("assistant", f"Microphone initialization failed: {exc}")

    def backend_failed(self, error):
        self.status.text = "Connection failed"
        self.add_message("assistant", f"Could not connect to Live service: {error}")

    def backend_closed(self):
        if self.voice_mode:
            self.status.text = "Live connection closed"

    def toggle_voice(self):
        if self.voice_mode:
            self.voice_mode = False
            self.audio.stop()
            try:
                if self.ws_app:
                    self.ws_app.send(json.dumps({"type": "stop"}))
                    self.ws_app.close()
            except Exception:
                pass
            self.connection_open = False
            self.update_voice_button()
            self.status.text = "Voice conversation stopped"
            return
        self.voice_mode = True
        self.update_voice_button()
        self.status.text = "Connecting to UMAR AI Live..."
        self.connect_backend()

    def update_voice_button(self):
        if self.voice_mode:
            self.voice_btn.text = "■"
            self.voice_btn.background_color = get_color_from_hex("#B42336")
            self.voice_btn.color = INK
            self.orb_label.text = "LISTENING"
        else:
            self.voice_btn.text = "🎙"
            self.voice_btn.background_color = PANEL2
            self.voice_btn.color = CYAN
            self.orb_label.text = "UMAR AI"

    def send_text(self, *_):
        text = self.input_box.text.strip()
        if not text:
            return
        self.input_box.text = ""
        self.add_message("user", text)
        if not self.connection_open:
            self.add_message("assistant", "For Live AI chat, connect using the microphone first.")
            return
        try:
            self.ws_app.send(json.dumps({"type": "text", "text": text}))
            self.status.text = "UMAR AI is responding..."
        except Exception as exc:
            self.add_message("assistant", f"Message could not be sent: {exc}")

    def on_stop(self):
        self.voice_mode = False
        self.audio.stop()
        try:
            if self.ws_app:
                self.ws_app.close()
        except Exception:
            pass


if __name__ == "__main__":
    UmarAIApp().run()
