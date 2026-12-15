import json
import os
import threading
from pathlib import Path

import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.utils import get_color_from_hex
from kivy.core.window import Window

APP_NAME = "UMAR AI"
MODEL = "gemini-2.5-flash"
CHAT_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
SYSTEM_INSTRUCTION = (
    "You are UMAR AI, created by Umar Ishaq. "
    "You are a friendly, respectful multilingual assistant. "
    "Understand and respond in the user's language, including English, Urdu, "
    "Roman Urdu, Punjabi and Roman Punjabi. Help with AI, Python, programming "
    "and education. Explain difficult topics simply. Never claim to be human "
    "or claim to be Umar Ishaq."
)
BG = get_color_from_hex("#F4F7FA")
INK = get_color_from_hex("#17212B")
BLUE = get_color_from_hex("#176C91")
MUTED = get_color_from_hex("#718096")

try:
    from android import activity
    from jnius import autoclass
    ANDROID = True
except Exception:
    ANDROID = False


class UmarAIApp(App):
    def build(self):
        Window.clearcolor = BG
        self.history = []
        self.api_key = ""
        self.busy = False
        self.tts = None
        self.voice_request_code = 7341
        self.load_local_data()
        self.setup_android_voice()

        outer = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

        header = BoxLayout(size_hint_y=None, height=dp(62), spacing=dp(8))
        brand = BoxLayout(orientation="vertical", spacing=0)
        brand.add_widget(Label(text="[b]UMAR AI[/b]", markup=True, color=INK,
                               font_size="23sp", halign="left", valign="middle"))
        brand.add_widget(Label(text="YOUR PERSONAL AI ASSISTANT",
                               color=MUTED, font_size="10sp", halign="left"))
        header.add_widget(brand)
        settings_btn = Button(text="Settings", size_hint_x=None, width=dp(86),
                              background_normal="", background_color=BLUE,
                              color=(1, 1, 1, 1))
        settings_btn.bind(on_release=lambda *_: self.show_settings())
        header.add_widget(settings_btn)
        outer.add_widget(header)

        self.scroll = ScrollView(do_scroll_x=False)
        self.messages = BoxLayout(orientation="vertical", size_hint_y=None,
                                  spacing=dp(9), padding=(0, dp(4)))
        self.messages.bind(minimum_height=self.messages.setter("height"))
        self.scroll.add_widget(self.messages)
        outer.add_widget(self.scroll)

        composer = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(7))
        self.input_box = TextInput(hint_text="Message UMAR AI...",
                                   multiline=False, size_hint_x=1,
                                   background_normal="", background_active="",
                                   background_color=(1, 1, 1, 1),
                                   foreground_color=INK, cursor_color=BLUE,
                                   padding=(dp(12), dp(15)))
        self.input_box.bind(on_text_validate=self.send_message)
        composer.add_widget(self.input_box)

        mic = Button(text="Mic", size_hint_x=None, width=dp(58),
                     background_normal="", background_color=get_color_from_hex("#E3EEF4"),
                     color=BLUE)
        mic.bind(on_release=lambda *_: self.start_voice_input())
        composer.add_widget(mic)

        send = Button(text="Send", size_hint_x=None, width=dp(66),
                      background_normal="", background_color=BLUE,
                      color=(1, 1, 1, 1))
        send.bind(on_release=self.send_message)
        composer.add_widget(send)
        outer.add_widget(composer)

        footer = Label(text="Created by Umar Ishaq", size_hint_y=None,
                       height=dp(24), color=MUTED, font_size="11sp")
        outer.add_widget(footer)

        if not self.history:
            self.add_message("assistant",
                             "Assalam-o-alaikum! I am UMAR AI. How can I help you?")
        else:
            for item in self.history:
                self.add_message(item["role"], item["text"], save=False)
        return outer

    def data_file(self):
        return Path(self.user_data_dir) / "umar_ai_data.json"

    def load_local_data(self):
        try:
            p = self.data_file()
            if p.exists():
                data = json.loads(p.read_text(encoding="utf-8"))
                self.history = data.get("history", [])[-100:]
                self.api_key = data.get("api_key", "")
        except Exception:
            self.history = []

    def save_local_data(self):
        try:
            p = self.data_file()
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"history": self.history[-100:],
                                     "api_key": self.api_key},
                                    ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def add_message(self, role, text, save=True):
        is_user = role == "user"
        row = BoxLayout(orientation="vertical", size_hint_y=None,
                        padding=dp(11), spacing=dp(3))
        row.bind(minimum_height=row.setter("height"))
        who = "YOU" if is_user else "UMAR AI"
        label = Label(text=f"[b]{who}[/b]\n{text}", markup=True,
                      color=(1, 1, 1, 1) if is_user else INK,
                      halign="left", valign="top", size_hint_y=None,
                      text_size=(Window.width - dp(62), None))
        label.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1] + dp(4)))
        row.add_widget(label)
        row.background_color = BLUE if is_user else (1, 1, 1, 1)
        # A simple card-like container using a colored canvas background.
        from kivy.graphics import Color, RoundedRectangle
        with row.canvas.before:
            Color(*(BLUE if is_user else (1, 1, 1, 1)))
            rect = RoundedRectangle(pos=row.pos, size=row.size, radius=[dp(12)])
        row.bind(pos=lambda inst, val: setattr(rect, "pos", val),
                 size=lambda inst, val: setattr(rect, "size", val))
        self.messages.add_widget(row)
        if save:
            self.history.append({"role": role, "text": text})
            self.save_local_data()
        Clock.schedule_once(lambda *_: setattr(self.scroll, "scroll_y", 0), 0.1)

    def send_message(self, *_):
        prompt = self.input_box.text.strip()
        if not prompt or self.busy:
            return
        self.input_box.text = ""
        self.add_message("user", prompt)
        if not self.api_key:
            self.add_message("assistant",
                             "Please add your Gemini API key in Settings to start chatting.")
            return
        self.busy = True
        self.add_message("assistant", "Thinking...")
        threading.Thread(target=self.call_gemini, args=(prompt,), daemon=True).start()

    def call_gemini(self, prompt):
        try:
            contents = []
            for item in self.history[-21:]:
                if item["text"] == "Thinking...":
                    continue
                role = "user" if item["role"] == "user" else "model"
                contents.append({"role": role,
                                 "parts": [{"text": item["text"]}]})
            payload = {
                "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.7, "maxOutputTokens": 2048}
            }
            url = CHAT_URL.format(model=MODEL, key=self.api_key)
            response = requests.post(url, json=payload, timeout=90)
            response.raise_for_status()
            data = response.json()
            answer = data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception as exc:
            answer = f"Request failed: {exc}"
        Clock.schedule_once(lambda *_: self.finish_reply(answer), 0)

    def finish_reply(self, answer):
        self.busy = False
        # Remove the temporary Thinking bubble from the visual list and history.
        if self.messages.children:
            self.messages.remove_widget(self.messages.children[0])
        if self.history and self.history[-1] == {"role": "assistant", "text": "Thinking..."}:
            self.history.pop()
        self.add_message("assistant", answer)
        self.speak(answer)

    def show_settings(self):
        from kivy.uix.popup import Popup
        panel = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        panel.add_widget(Label(text="Gemini API key", color=INK, size_hint_y=None, height=dp(28)))
        key_input = TextInput(text=self.api_key, password=True, multiline=False,
                              hint_text="Paste your API key")
        panel.add_widget(key_input)
        panel.add_widget(Label(text="Your key is stored locally on this device. "
                                    "Do not share your APK with a key embedded in it.",
                               color=MUTED, font_size="11sp"))
        actions = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(8))
        popup = Popup(title="UMAR AI Settings", content=panel, size_hint=(0.92, 0.42))
        save = Button(text="Save", background_normal="", background_color=BLUE)
        close = Button(text="Cancel")
        save.bind(on_release=lambda *_: self.save_key(key_input.text, popup))
        close.bind(on_release=popup.dismiss)
        actions.add_widget(save)
        actions.add_widget(close)
        panel.add_widget(actions)
        popup.open()

    def save_key(self, key, popup):
        self.api_key = key.strip()
        self.save_local_data()
        popup.dismiss()

    def setup_android_voice(self):
        if not ANDROID:
            return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
            self.activity = PythonActivity.mActivity
            self.TextToSpeech = TextToSpeech
            self.tts = TextToSpeech(self.activity, None)
            activity.bind(on_activity_result=self.on_activity_result)
        except Exception:
            self.tts = None

    def start_voice_input(self):
        if not ANDROID:
            self.add_message("assistant", "Voice input is available in the Android APK.")
            return
        try:
            Intent = autoclass("android.content.Intent")
            RecognizerIntent = autoclass("android.speech.RecognizerIntent")
            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                            RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Speak to UMAR AI")
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ur-PK")
            self.activity.startActivityForResult(intent, self.voice_request_code)
        except Exception as exc:
            self.add_message("assistant", f"Could not start speech recognition: {exc}")

    def on_activity_result(self, request_code, result_code, intent):
        if request_code != self.voice_request_code or intent is None:
            return
        try:
            Activity = autoclass("android.app.Activity")
            if result_code != Activity.RESULT_OK:
                return
            results = intent.getStringArrayListExtra(
                autoclass("android.speech.RecognizerIntent").EXTRA_RESULTS)
            if results and results.size() > 0:
                self.input_box.text = str(results.get(0))
                self.send_message()
        except Exception as exc:
            self.add_message("assistant", f"Speech result error: {exc}")

    def speak(self, text):
        if not ANDROID or self.tts is None:
            return
        try:
            self.tts.speak(text, 0, None, "umar_ai_reply")
        except Exception:
            pass

    def on_stop(self):
        self.save_local_data()
        try:
            if self.tts:
                self.tts.stop()
                self.tts.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    UmarAIApp().run()
