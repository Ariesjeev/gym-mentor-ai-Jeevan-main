import io
import logging
import wave
from gtts import gTTS

try:
    import pyttsx3 as _pyttsx3_module
    _PYTTSX3_AVAILABLE = True
except ImportError:
    _pyttsx3_module = None
    _PYTTSX3_AVAILABLE = False

try:
    import pythoncom as _pythoncom_module
    _PYTHONCOM_AVAILABLE = True
except ImportError:
    _pythoncom_module = None
    _PYTHONCOM_AVAILABLE = False

class TextToSpeech:
    def __init__(self, lang="en"):
        self.lang = lang

    def text_to_speech(self, text, gender="Female", volume=1.0):
        if not text:
            return None
        # Try gTTS (online) first.
        try:
            logging.info(f"[TextToSpeech] Generating speech via gTTS for text: '{text}'")
            tts = gTTS(text=text, lang=self.lang, slow=False)
            fp = io.BytesIO()
            tts.write_to_fp(fp)
            fp.seek(0)
            data = fp.read()
            if data:
                logging.info(f"[TextToSpeech] gTTS succeeded. Generated {len(data)} bytes.")
                return data
        except Exception as e:
            logging.warning(f"[TextToSpeech] gTTS failed, trying offline fallback: {e}")

        # Fallback: pyttsx3 (offline TTS) → write to a temp file → read bytes.
        if not _PYTTSX3_AVAILABLE:
            logging.error("[TextToSpeech] pyttsx3 is not available for offline fallback.")
            return None

        try:
            import os
            import tempfile

            # On Windows, pyttsx3/SAPI5 requires COM initialization on the current thread
            if os.name == 'nt' and _PYTHONCOM_AVAILABLE:
                try:
                    _pythoncom_module.CoInitialize()
                except Exception as ce:
                    logging.warning(f"[TextToSpeech] Could not initialize COM: {ce}")

            logging.info(f"[TextToSpeech] Generating offline speech via pyttsx3 for text: '{text}'")
            engine = _pyttsx3_module.init()
            engine.setProperty("rate", 165)
            engine.setProperty("volume", volume)

            voices = engine.getProperty("voices")
            for voice in voices:
                v_name = voice.name.lower()
                if gender.lower() == "female" and any(x in v_name for x in ["female", "zira", "hazel", "heera", "samantha"]):
                    engine.setProperty("voice", voice.id)
                    break
                elif gender.lower() == "male" and any(x in v_name for x in ["male", "david", "ravi"]):
                    engine.setProperty("voice", voice.id)
                    break

            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = tmp.name

            engine.save_to_file(text, tmp_path)
            engine.runAndWait()

            data = None
            if os.path.exists(tmp_path):
                with open(tmp_path, "rb") as f:
                    data = f.read()
                os.remove(tmp_path)

            if os.name == 'nt' and _PYTHONCOM_AVAILABLE:
                try:
                    _pythoncom_module.CoUninitialize()
                except Exception:
                    pass

            if data:
                with wave.open(io.BytesIO(data), "rb") as audio_file:
                    if audio_file.getnframes() > 0:
                        logging.info(f"[TextToSpeech] pyttsx3 generated a valid WAV ({len(data)} bytes).")
                        return data
                logging.error("[TextToSpeech] pyttsx3 generated an empty WAV file.")
        except Exception as e:
            logging.error(f"[TextToSpeech] pyttsx3 fallback also failed: {e}", exc_info=True)

        return None
