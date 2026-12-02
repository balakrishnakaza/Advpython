import threading
import time
import pyautogui
import speech_recognition as sr


class VoiceHandler:
    def __init__(self):
        self.recognizer = sr.Recognizer()
        self.is_listening = False
        self.status_message = ""
        self._status_clear_time = 0.0

    def trigger_async(self):
        """Start listening in a background thread if not already active."""
        if self.is_listening:
            return
        thread = threading.Thread(target=self._listen_and_execute, daemon=True)
        thread.start()

    def get_status(self):
        """Return current UI status text and clear expired messages."""
        if not self.is_listening and time.time() > self._status_clear_time:
            self.status_message = ""
        return self.status_message

    def _set_status(self, message, duration=3.0):
        self.status_message = message
        self._status_clear_time = time.time() + duration

    def _listen_and_execute(self):
        self.is_listening = True
        self.status_message = "Listening for voice command..."
        print("Listening for voice commands...")

        try:
            with sr.Microphone() as source:
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self.recognizer.listen(source, timeout=5, phrase_time_limit=5)
            command = self.recognizer.recognize_google(audio).lower()
            print(f"Voice command recognized: {command}")
            self._execute_command(command)
        except sr.WaitTimeoutError:
            print("Voice timeout: no speech detected.")
            self._set_status("Voice timeout: no speech detected")
        except sr.UnknownValueError:
            print("Could not understand audio.")
            self._set_status("Could not understand audio")
        except Exception as exc:
            print(f"Error recognizing command: {exc}")
            self._set_status("Voice recognition error")
        finally:
            self.is_listening = False

    def _launch_windows_app(self, app_cmd):
        pyautogui.hotkey("win", "r")
        time.sleep(0.35)
        pyautogui.typewrite(app_cmd)
        pyautogui.press("enter")

    def _execute_command(self, command):
        if "notepad" in command:
            self._launch_windows_app("notepad")
            self._set_status("Executed: Open Notepad")
        elif "chrome" in command:
            self._launch_windows_app("chrome")
            self._set_status("Executed: Open Chrome")
        elif "calculator" in command:
            self._launch_windows_app("calc")
            self._set_status("Executed: Open Calculator")
        elif "volume up" in command:
            pyautogui.press("volumeup", presses=5)
            self._set_status("Executed: Volume Up")
        elif "volume down" in command:
            pyautogui.press("volumedown", presses=5)
            self._set_status("Executed: Volume Down")
        elif "mute" in command:
            pyautogui.press("volumemute")
            self._set_status("Executed: Mute")
        elif "close" in command:
            pyautogui.hotkey("alt", "f4")
            self._set_status("Executed: Close Window")
        else:
            print(f"Unknown command: {command}")
            self._set_status(f"Unknown command: {command}")