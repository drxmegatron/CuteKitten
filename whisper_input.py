"""Optional English push-to-talk using local whisper.cpp and sounddevice."""
from array import array
import importlib.util
import math
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
import wave

from voice_input import VoiceInput, VoiceResult

ROOT = Path(__file__).resolve().parent / 'tools' / 'whisper'
RATE = 16000
SECONDS = 6
TIMEOUT = 45


def installed(root=ROOT):
    exe = next((p for p in (root/'Release'/'whisper-cli.exe',root/'whisper-cli.exe') if p.is_file()), None)
    model = next((p for p in (root/'ggml-small.en.bin',root/'ggml-base.en.bin') if p.is_file()), None)
    return (exe,model) if exe and model and importlib.util.find_spec('sounddevice') else None


def pcm16k(raw, rate):
    src=array('h');src.frombytes(raw)
    if len(src)==0 or not 8000 <= rate <= 192000: return b''
    if rate == RATE: return raw
    # Average samples when downsampling to reduce aliasing; interpolate for upsampling.
    output=array('h');length=int(len(src)*RATE/rate)
    for i in range(length):
        pos=i*rate/RATE;j=int(pos)
        if rate>RATE:
            end=min(len(src),max(j+1,int((i+1)*rate/RATE)))
            output.append(int(sum(src[j:end])/(end-j)))
        else:
            f=pos-j;output.append(round(src[j]*(1-f)+src[min(j+1,len(src)-1)]*f))
    return output.tobytes()


def has_audio(raw):
    samples=array('h');samples.frombytes(raw)
    return bool(samples) and math.sqrt(sum(x*x for x in samples)/len(samples))>=12


def command(exe, model, audio, output):
    return [str(exe),'-m',str(model),'-f',str(audio),'-l','en','-t','4','-ng','-nt','-otxt','-of',str(output)]


def recognize(exe, model, cancel, status):
    """Worker thread only; no tkinter, network or persistent audio files."""
    import sounddevice as sd
    if cancel.is_set(): return VoiceResult(message='Listening cancelled.')
    rate=RATE
    try: sd.check_input_settings(channels=1,dtype='int16',samplerate=rate)
    except Exception:
        rate=int(sd.query_devices(kind='input')['default_samplerate'])
        if not 8000<=rate<=192000: raise ValueError('Unsupported sample rate')
    chunks=[];count=0;limit=rate*SECONDS*2;ready=threading.Event()
    def callback(indata,frames,timing,flags):
        nonlocal count
        if cancel.is_set() or count>=limit: return
        data=bytes(indata)[:limit-count]
        chunks.append(data);count+=len(data)
        if count>=limit: ready.set()
    # A bounded recording per click; cancel exits capture without transcription.
    with sd.RawInputStream(samplerate=rate,channels=1,dtype='int16',callback=callback):
        status.put('Whisper listening — speak now (6 seconds).')
        deadline=time.monotonic()+SECONDS
        while not ready.is_set() and time.monotonic()<deadline:
            if cancel.wait(.05): break
    if cancel.is_set(): return VoiceResult(message='Listening cancelled.')
    raw=pcm16k(b''.join(chunks),rate)
    if not has_audio(raw): return VoiceResult(message='No microphone audio detected. Check input level and try again.')
    status.put('Whisper transcribing locally...')
    with tempfile.TemporaryDirectory(prefix='cutekitten-voice-') as folder:
        audio=Path(folder)/'speech.wav';target=Path(folder)/'transcript'
        with wave.open(str(audio),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(raw)
        if cancel.is_set():return VoiceResult(message='Listening cancelled.')
        proc=subprocess.Popen(command(exe,model,audio,target),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            deadline=time.monotonic()+TIMEOUT
            while proc.poll() is None:
                if cancel.wait(.08): return VoiceResult(message='Listening cancelled.')
                if time.monotonic()>deadline:return VoiceResult(message='Whisper timed out. Try the base model or a shorter phrase.')
            if proc.returncode: return VoiceResult(message='Whisper could not transcribe. Check the ARM64 executable and model.')
            path=target.with_suffix('.txt')
            if not path.is_file() or path.stat().st_size>16384:return VoiceResult(message='No valid Whisper transcript.')
            text=' '.join(path.read_text(encoding='utf-8-sig').split())[:1000]
            if not text:return VoiceResult(message='No speech recognized. Try speaking more clearly.')
            return VoiceResult(text,'Review the Whisper transcript, then Send.')
        finally:
            if proc.poll() is None:proc.kill()
            proc.wait()


class PreferredVoiceInput:
    """Prefer Whisper if installed; otherwise keep the original Windows engine."""
    def __init__(self, root=ROOT):
        self.root=root;self.windows=VoiceInput();self.job=None;self.results=None;self.status=None;self.abort=None;self._retiring=None
    @property
    def active(self):return self.windows.active or self.job is not None
    def start(self,now=None):
        if self.active:return 'Already listening.'
        if self._retiring is not None and self._retiring.is_alive():return 'Previous microphone session is closing. Try again in a moment.'
        self._retiring=None
        selected=installed(self.root) if os.name=='nt' else None
        if not selected:return self.windows.start(now)
        self.abort=threading.Event();self.results=queue.Queue();self.status=queue.Queue()
        cancel,results,status=self.abort,self.results,self.status
        def worker():
            try: result=recognize(*selected,cancel,status)
            except Exception:result=VoiceResult(message='Whisper microphone or decoder unavailable. Check sounddevice and the local model.')
            results.put(result)
        self.job=threading.Thread(target=worker,daemon=False);self.job.start()
        return 'Starting Whisper microphone... wait for the listening message.'
    def poll(self,now=None):
        if self.job is None:return self.windows.poll(now)
        try: result=self.results.get_nowait()
        except queue.Empty:return None
        self.job=None;self.abort=None;self.results=None;self.status=None
        return result
    def progress(self):
        if self.status is None:return None
        msg=None
        while True:
            try:msg=self.status.get_nowait()
            except queue.Empty:return msg
    def cancel(self):
        self.windows.cancel()
        if self.abort is not None:self.abort.set()
        # Keep cancelled job reserved until it releases the microphone. Ignore its draft.
        if self.job is not None:
            job=self.job
            self.job=None;self.abort=None;self.results=None;self.status=None
            self._retiring=job
