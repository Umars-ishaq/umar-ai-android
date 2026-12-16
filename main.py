import json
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
from kivy.uix.popup import Popup
from kivy.uix.spinner import Spinner
from kivy.utils import get_color_from_hex
from kivy.core.window import Window

APP_NAME = "UMAR AI"
# Check Google's current model list if this model name returns HTTP 404.
MODEL = "gemini-3.8-flash"
CHAT_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "{model}:generateContent?key={AQ.Ab8RN6KJXcjbjY-26-7__j86TN6uZGs8WgWI02XWovexkmoqnQ}"
)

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

LANGUAGES:
Understand and respond naturally in English, Urdu, Roman Urdu, Punjabi
(including Shahmukhi where possible), and Roman Punjabi.
Follow the language used by the user. If the user mixes languages, respond
naturally in the same mix. Do not claim perfect Punjabi speech recognition
when the phone's speech service does not support it.

PERSONALITY:
Be friendly, respectful, professional, practical, and clear.
Explain difficult topics simply. Help with AI, Python, programming, education,
business, research, and everyday tasks.
Maintain context from the conversation history.
For voice conversations, keep replies concise and easy to speak aloud.
"""

BG = get_color_from_hex("#0B1220")
PANEL = get_color_from_hex("#121E30")
PANEL_ALT = get_color_from_hex("#192A40")
INK = get_color_from_hex("#F1F5F9")
MUTED = get_color_from_hex("#9AAAC0")
BLUE = get_color_from_hex("#12B8F5")
USER_BUBBLE = get_color_from_hex("#075985")
AI_BUBBLE = get_color_from_hex("#17263A")

try:
    from android import activity
    from jnius import autoclass, PythonJavaClass, java_method
    from android.permissions import request_permissions, Permission
    ANDROID = True
except Exception:
    ANDROID = False
    PythonJavaClass = object


if ANDROID:
    class _TTSListener(PythonJavaClass):
        __javainterfaces__ = ["android/speech/tts/UtteranceProgressListener"]
        __javacontext__ = "app"

        def __init__(self, app):
            super().__init__()
            self.app = app

        @java_method("(Ljava/lang/String;)V")
        def onStart(self, utterance_id):
            pass

        @java_method("(Ljava/lang/String;)V")
        def onDone(self, utterance_id):
            Clock.schedule_once(lambda *_: self.app.after_speech(), 0)

        @java_method("(Ljava/lang/String;I)V")
        def onError(self, utterance_id, error_code):
            Clock.schedule_once(lambda *_: self.app.after_speech(), 0)


class UmarAIApp(App):
    def build(self):
        self.title = APP_NAME
        Window.clearcolor = BG

        self.history = []
        self.api_key = ""
        self.busy = False
        self.tts = None
        self.tts_listener = None
        self.voice_mode = False
        self.listening = False
        self.voice_request_code = 7341
        self.voice_language = "Auto"
        self.load_local_data()
        self.setup_android_voice()

        root = BoxLayout(
            orientation="vertical",
            padding=[dp(12), dp(10), dp(12), dp(10)],
            spacing=dp(9),
        )

        header = BoxLayout(size_hint_y=None, height=dp(58), spacing=dp(10))
        brand = BoxLayout(orientation="vertical", spacing=dp(1))
        brand.add_widget(Label(
            text="[b]UMAR AI[/b]", markup=True, color=INK,
            font_size="23sp", halign="left", valign="middle",
        ))
        brand.add_widget(Label(
            text="YOUR PERSONAL AI ASSISTANT",
            color=MUTED, font_size="9sp", halign="left",
        ))
        header.add_widget(brand)

        settings_btn = self.make_button("⚙", PANEL_ALT, INK, width=dp(48))
        settings_btn.bind(on_release=lambda *_: self.show_settings())
        header.add_widget(settings_btn)
        root.add_widget(header)

        self.status = Label(
            text="Ready to help", size_hint_y=None, height=dp(23),
            color=MUTED, font_size="11sp", halign="left",
        )
        root.add_widget(self.status)

        self.scroll = ScrollView(do_scroll_x=False, bar_width=dp(3))
        self.messages = BoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=dp(9), padding=(0, dp(4)),
        )
        self.messages.bind(minimum_height=self.messages.setter("height"))
        self.scroll.add_widget(self.messages)
        root.add_widget(self.scroll)

        composer = BoxLayout(size_hint_y=None, height=dp(54), spacing=dp(7))
        self.input_box = TextInput(
            hint_text="Message UMAR AI...",
            multiline=False, size_hint_x=1,
            background_normal="", background_active="",
            background_color=PANEL, foreground_color=INK,
            hint_text_color=MUTED, cursor_color=BLUE,
            padding=[dp(12), dp(15)],
        )
        self.input_box.bind(on_text_validate=self.send_message)
        composer.add_widget(self.input_box)

        self.voice_btn = self.make_button("🎙", PANEL_ALT, BLUE, width=dp(55))
        self.voice_btn.bind(on_release=lambda *_: self.toggle_voice_mode())
        composer.add_widget(self.voice_btn)

        send_btn = self.make_button("➤", BLUE, BG, width=dp(55))
        send_btn.bind(on_release=self.send_message)
        composer.add_widget(send_btn)
        root.add_widget(composer)

        footer = Label(
            text="Created by Umar Ishaq  •  Tuxcis",
            size_hint_y=None, height=dp(20),
            color=MUTED, font_size="10sp",
        )
        root.add_widget(footer)

        if not self.history:
            self.add_message(
                "assistant",
                "Assalam-o-alaikum! I am UMAR AI. You can type or tap the "
                "microphone for a voice conversation.",
            )
        else:
            for item in self.history:
                self.add_message(item["role"], item["text"], save=False)

        self.update_voice_button()
        return root

    def make_button(self, text, background, foreground, width):
        button = Button(
            text=text, size_hint_x=None, width=width,
            background_normal="", background_down="",
            background_color=background, color=foreground,
            font_size="17sp",
        )
        return button

    def data_file(self):
        return Path(self.user_data_dir) / "umar_ai_data.json"

    def load_local_data(self):
        try:
            path = self.data_file()
            if path.exists():
                data = json.loads(path.read_text(encoding="utf-8"))
                self.history = data.get("history", [])[-100:]
                self.api_key = data.get("api_key", "")
                self.voice_language = data.get("voice_language", "Auto")
        except Exception:
            self.history = []
            self.api_key = ""

    def save_local_data(self):
        try:
            path = self.data_file()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({
                "history": self.history[-100:],
                "api_key": self.api_key,
                "voice_language": self.voice_language,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        except Exception:
            pass

    def add_message(self, role, text, save=True):
        is_user = role == "user"
        row = BoxLayout(
            orientation="vertical", size_hint_y=None,
            padding=[dp(12), dp(9), dp(12), dp(9)],
            spacing=dp(4),
        )
        row.bind(minimum_height=row.setter("height"))
        who = "YOU" if is_user else "UMAR AI"
        label = Label(
            text=f"[b]{who}[/b]\n{text}",
            markup=True, color=INK, halign="left", valign="top",
            size_hint_y=None, text_size=(Window.width - dp(65), None),
        )
        label.bind(
            texture_size=lambda instance, size:
            setattr(instance, "height", size[1] + dp(3))
        )
        row.add_widget(label)

        from kivy.graphics import Color, RoundedRectangle
        bubble_color = USER_BUBBLE if is_user else AI_BUBBLE
        with row.canvas.before:
            Color(*bubble_color)
            rect = RoundedRectangle(
                pos=row.pos, size=row.size, radius=[dp(13)]
            )
        row.bind(
            pos=lambda instance, value: setattr(rect, "pos", value),
            size=lambda instance, value: setattr(rect, "size", value),
        )
        self.messages.add_widget(row)

        if save:
            self.history.append({"role": role, "text": text})
            self.history = self.history[-100:]
            self.save_local_data()

        Clock.schedule_once(
            lambda *_: setattr(self.scroll, "scroll_y", 0), 0.12
        )

    def send_message(self, *_):
        prompt = self.input_box.text.strip()
        if not prompt or self.busy:
            return
        self.input_box.text = ""
        self.add_message("user", prompt)

        if not self.api_key:
            self.add_message(
                "assistant",
                "Please add your Gemini API key in Settings before chatting.",
            )
            return

        self.busy = True
        self.status.text = "UMAR AI is thinking..."
        self.add_message("assistant", "Thinking...")
        threading.Thread(
            target=self.call_gemini, args=(prompt,), daemon=True
        ).start()

    def call_gemini(self, prompt):
        try:
            # Exclude the temporary Thinking bubble and send recent context.
            conversation = [
                item for item in self.history[-22:]
                if item["text"] != "Thinking..."
            ]
            contents = []
            for item in conversation:
                role = "user" if item["role"] == "user" else "model"
                contents.append({
                    "role": role,
                    "parts": [{"text": item["text"]}],
                })

            payload = {
                "systemInstruction": {
                    "parts": [{"text": SYSTEM_INSTRUCTION}]
                },
                "contents": contents,
                "generationConfig": {
                    "temperature": 0.7,
                    "maxOutputTokens": 2048,
                },
            }
            url = CHAT_URL.format(model=MODEL, key=self.api_key)
            response = requests.post(url, json=payload, timeout=90)
            response.raise_for_status()
            data = response.json()
            answer = data["candidates"][0]["content"]["parts"][0]["text"]
        except requests.HTTPError as exc:
            detail = ""
            try:
                detail = response.text[:700]
            except Exception:
                pass
            answer = f"Gemini API error: {exc}\n{detail}"
        except Exception as exc:
            answer = f"Request failed: {exc}"

        Clock.schedule_once(lambda *_: self.finish_reply(answer), 0)

    def finish_reply(self, answer):
        self.busy = False
        # Remove the temporary Thinking bubble from the screen and history.
        if self.messages.children:
            self.messages.remove_widget(self.messages.children[0])
        if self.history and self.history[-1] == {
            "role": "assistant", "text": "Thinking..."
        }:
            self.history.pop()

        self.add_message("assistant", answer)
        self.status.text = "Speaking..." if ANDROID else "Reply ready"
        self.speak(answer)

    def show_settings(self):
        panel = BoxLayout(
            orientation="vertical", padding=dp(14), spacing=dp(10)
        )
        panel.add_widget(Label(
            text="Gemini API key", color=INK,
            size_hint_y=None, height=dp(25),
        ))
        key_input = TextInput(
            text=self.api_key, password=True, multiline=False,
            hint_text="Paste your API key",
            background_color=PANEL, foreground_color=INK,
        )
        panel.add_widget(key_input)

        panel.add_widget(Label(
            text="Speech language preference",
            color=INK, size_hint_y=None, height=dp(25),
        ))
        language = Spinner(
            text=self.voice_language,
            values=("Auto", "English", "Urdu", "Punjabi"),
            size_hint_y=None, height=dp(42),
            background_color=PANEL_ALT, color=INK,
        )
        panel.add_widget(language)

        panel.add_widget(Label(
            text="The API key is stored locally on this device. "
                 "Do not share an APK containing your personal key.",
            color=MUTED, font_size="10sp",
        ))
        actions = BoxLayout(
            size_hint_y=None, height=dp(44), spacing=dp(8)
        )
        popup = Popup(
            title="UMAR AI Settings", content=panel,
            size_hint=(0.93, 0.58),
        )
        save = self.make_button("Save", BLUE, BG, dp(100))
        close = self.make_button("Cancel", PANEL_ALT, INK, dp(100))
        save.bind(on_release=lambda *_: self.save_settings(
            key_input.text, language.text, popup
        ))
        close.bind(on_release=lambda *_: popup.dismiss())
        actions.add_widget(save)
        actions.add_widget(close)
        panel.add_widget(actions)
        popup.open()

    def save_settings(self, key, language, popup):
        self.api_key = key.strip()
        self.voice_language = language
        self.save_local_data()
        popup.dismiss()

    def setup_android_voice(self):
        if not ANDROID:
            return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
            self.activity = PythonActivity.mActivity
            self.tts = TextToSpeech(self.activity, None)
            self.tts_listener = _TTSListener(self)
            self.tts.setOnUtteranceProgressListener(self.tts_listener)
            activity.bind(on_activity_result=self.on_activity_result)
            try:
                request_permissions([
                    Permission.RECORD_AUDIO,
                    Permission.INTERNET,
                ])
            except Exception:
                pass
        except Exception:
            self.tts = None

    def update_voice_button(self):
        if self.voice_mode:
            self.voice_btn.text = "■"
            self.voice_btn.background_color = get_color_from_hex("#B42336")
            self.voice_btn.color = (1, 1, 1, 1)
            self.status.text = "Voice conversation ON • Tap ■ to stop"
        else:
            self.voice_btn.text = "🎙"
            self.voice_btn.background_color = PANEL_ALT
            self.voice_btn.color = BLUE
            if not self.busy:
                self.status.text = "Ready to help"

    def toggle_voice_mode(self):
        if not ANDROID:
            self.add_message(
                "assistant",
                "Voice conversation is available in the Android APK.",
            )
            return

        if self.voice_mode:
            self.voice_mode = False
            self.listening = False
            try:
                if self.tts:
                    self.tts.stop()
            except Exception:
                pass
            self.update_voice_button()
            return

        self.voice_mode = True
        self.update_voice_button()
        self.start_voice_input()

    def start_voice_input(self):
        if not ANDROID or not self.voice_mode or self.busy or self.listening:
            return
        try:
            Intent = autoclass("android.content.Intent")
            RecognizerIntent = autoclass(
                "android.speech.RecognizerIntent"
            )
            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(
                RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                RecognizerIntent.LANGUAGE_MODEL_FREE_FORM,
            )
            intent.putExtra(
                RecognizerIntent.EXTRA_PROMPT,
                "Speak to UMAR AI. Tap Stop to end voice mode.",
            )

            # Auto lets the installed speech service use its supported
            # language detection. Explicit locales can be selected in Settings.
            locale = {
                "English": "en-PK",
                "Urdu": "ur-PK",
                "Punjabi": "pa-PK",
            }.get(self.voice_language)
            if locale:
                intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, locale)

            try:
                intent.putExtra(
                    RecognizerIntent.EXTRA_LANGUAGE_DETECTION_ALLOWED, True
                )
            except Exception:
                pass

            self.listening = True
            self.status.text = "Listening..."
            self.activity.startActivityForResult(
                intent, self.voice_request_code
            )
        except Exception as exc:
            self.listening = False
            self.add_message(
                "assistant", f"Could not start speech recognition: {exc}"
            )
            self.status.text = "Voice input unavailable"

    def on_activity_result(self, request_code, result_code, intent):
        if request_code != self.voice_request_code:
            return
        self.listening = False
        if not self.voice_mode or intent is None:
            if self.voice_mode:
                Clock.schedule_once(lambda *_: self.start_voice_input(), 0.7)
            return

        try:
            Activity = autoclass("android.app.Activity")
            if result_code != Activity.RESULT_OK:
                Clock.schedule_once(lambda *_: self.start_voice_input(), 0.7)
                return

            results = intent.getStringArrayListExtra(
                autoclass("android.speech.RecognizerIntent").EXTRA_RESULTS
            )
            if results and results.size() > 0:
                recognized = str(results.get(0)).strip()
                if recognized:
                    self.input_box.text = recognized
                    self.send_message()
            elif self.voice_mode:
                Clock.schedule_once(lambda *_: self.start_voice_input(), 0.7)
        except Exception as exc:
            self.add_message(
                "assistant", f"Speech result error: {exc}"
            )
            if self.voice_mode:
                Clock.schedule_once(lambda *_: self.start_voice_input(), 1)

    def speak(self, text):
        if not ANDROID or self.tts is None:
            self.after_speech()
            return
        try:
            Locale = autoclass("java.util.Locale")
            selected = self.voice_language
            if selected == "English":
                locale = Locale("en", "PK")
            elif selected == "Punjabi":
                locale = Locale("pa", "PK")
            elif selected == "Urdu":
                locale = Locale("ur", "PK")
            else:
                # Urdu/Arabic-script replies use Urdu TTS; other replies English.
                contains_urdu = any(
                    "\u0600" <= char <= "\u06ff" for char in text
                )
                locale = Locale("ur", "PK") if contains_urdu else Locale("en", "US")

            self.tts.setLanguage(locale)
            self.tts.speak(
                text, 0, None, "umar_ai_reply"
            )
        except Exception:
            self.after_speech()

    def after_speech(self):
        if self.voice_mode:
            self.status.text = "Voice conversation ON • Listening..."
            Clock.schedule_once(lambda *_: self.start_voice_input(), 0.6)
        else:
            self.status.text = "Ready to help"

    def on_stop(self):
        self.voice_mode = False
        self.save_local_data()
        try:
            if self.tts:
                self.tts.stop()
                self.tts.shutdown()
        except Exception:
            pass


if __name__ == "__main__":
    UmarAIApp().run()
