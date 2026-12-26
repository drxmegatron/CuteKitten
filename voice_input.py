"""One-shot Windows speech recognition; no cloud, recording files or background mic."""
import base64
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import threading
import time

# This fixed command never incorporates user input. The Windows desktop speech
# engine is in-process with PowerShell; it needs an installed English recognizer.
_SCRIPT = r'''
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$engine = $null
try {
    Add-Type -AssemblyName System.Speech
    $recognizers = @([System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object { $_.Culture.TwoLetterISOLanguageName -eq 'en' })
    if ($recognizers.Count -eq 0) {
        @{status='unavailable'} | ConvertTo-Json -Compress
        return
    }
    $recognizer = $recognizers | Where-Object { $_.Culture.Name -eq [System.Globalization.CultureInfo]::CurrentUICulture.Name } | Select-Object -First 1
    if ($null -eq $recognizer) { $recognizer = $recognizers[0] }
    $engine = [System.Speech.Recognition.SpeechRecognitionEngine]::new($recognizer.Id)
    $engine.LoadGrammar([System.Speech.Recognition.DictationGrammar]::new())
    $engine.SetInputToDefaultAudioDevice()
    $engine.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(650)
    $result = $engine.Recognize([TimeSpan]::FromSeconds(8))
    if ($null -eq $result) { @{status='empty'} | ConvertTo-Json -Compress }
    else { @{status='ok';text=$result.Text;confidence=$result.Confidence} | ConvertTo-Json -Compress }
} catch {
    @{status='error'} | ConvertTo-Json -Compress
} finally {
    if ($null -ne $engine) { $engine.Dispose() }
}
'''

@dataclass(frozen=True)
class VoiceResult:
    text: str = ''
    message: str = ''


def decode_result(raw, code):
    if code or len(raw) > 16384:
        return VoiceResult(message='Speech recognition failed. Check microphone and Windows speech settings.')
    try:
        data = json.loads(raw.decode('utf-8-sig'))
        if not isinstance(data, dict): raise ValueError('invalid response')
        if data.get('status') == 'ok':
            text = data.get('text')
            if not isinstance(text, str): raise ValueError('invalid text')
            text = ' '.join(text.split())[:1000]
            if text: return VoiceResult(text, 'Review the recognized text, then Send.')
        if data.get('status') == 'unavailable':
            return VoiceResult(message='No local English Windows speech recognizer. Check Speech language settings or type instead.')
        if data.get('status') == 'empty':
            return VoiceResult(message='No speech recognized. Click Speak and try again.')
    except (ValueError, UnicodeError):
        pass
    return VoiceResult(message='Speech recognition unavailable. Check microphone access and Windows speech settings.')


class VoiceInput:
    def __init__(self):
        self.process = None
        self.deadline = 0.0

    @property
    def active(self):
        return self.process is not None

    def start(self, now=None):
        if self.active:
            return 'Already listening.'
        if os.name != 'nt':
            return 'Offline microphone input is available on Windows only.'
        exe = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
        if not exe.is_file():
            return 'Windows PowerShell is unavailable. You can still type.'
        encoded = base64.b64encode(_SCRIPT.encode('utf-16-le')).decode('ascii')
        try:
            self.process = subprocess.Popen([str(exe), '-NoLogo', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        except OSError:
            return 'Could not start speech recognition. You can still type.'
        self.deadline = (time.monotonic() if now is None else now) + 18
        return 'Listening... speak one English sentence, or click Cancel mic.'

    def poll(self, now=None):
        proc = self.process
        if proc is None:
            return None
        code = proc.poll()
        if code is None:
            if (time.monotonic() if now is None else now) >= self.deadline:
                self.cancel()
                return VoiceResult(message='Listening timed out. Try a shorter sentence.')
            return None
        self.process = None
        try:
            raw, _ = proc.communicate(timeout=.25)
        except (OSError, subprocess.TimeoutExpired):
            self._stop(proc)
            return VoiceResult(message='Could not read speech recognition result. Try typing instead.')
        return decode_result(raw, code)

    @staticmethod
    def _stop(proc):
        try:
            if proc.poll() is None: proc.kill()
        except OSError:
            pass
        # Reap and close pipe outside the Tk event loop, even when cancelled.
        def reap():
            try: proc.communicate(timeout=2)
            except (OSError, subprocess.TimeoutExpired): pass
        threading.Thread(target=reap, daemon=True).start()

    def cancel(self):
        proc, self.process = self.process, None
        if proc is not None:
            self._stop(proc)
