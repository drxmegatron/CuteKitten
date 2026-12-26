import os
import queue
import sys
import wave
import tempfile
import threading
import time
import unittest
from array import array
from pathlib import Path
from unittest.mock import patch, MagicMock
from voice_input import VoiceResult
from whisper_input import installed, pcm16k, has_audio, command, PreferredVoiceInput, recognize

class WhisperTests(unittest.TestCase):
    def test_installed_paths_and_preference(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);(root/'Release').mkdir();exe=root/'Release'/'whisper-cli.exe';exe.touch()
            base=root/'ggml-base.en.bin';base.touch();small=root/'ggml-small.en.bin'
            with patch('whisper_input.importlib.util.find_spec',return_value=True):
                self.assertEqual(installed(root),(exe,base));small.touch();self.assertEqual(installed(root),(exe,small))
            with patch('whisper_input.importlib.util.find_spec',return_value=None):self.assertIsNone(installed(root))
    def test_resample_and_silence(self):
        raw=array('h',[300]*480).tobytes()
        result=pcm16k(raw,48000);self.assertEqual(len(result),320);self.assertTrue(has_audio(result))
        self.assertEqual(pcm16k(result,16000),result);self.assertFalse(has_audio(b'\0'*320))
        self.assertEqual(len(pcm16k(array('h',[300]*80).tobytes(),8000)),320)
    def test_command_local_cpu(self):
        args=command(Path('whisper-cli.exe'),Path('a.bin'),Path('a.wav'),Path('out'))
        self.assertIn('-ng',args);self.assertIn('-otxt',args);self.assertIn('a.wav',args);self.assertIn('out',args)
    def test_record_transcribe_cleanup_mock(self):
        sd=MagicMock();capture=MagicMock();seen=[]
        def raw_stream(**kwargs):
            capture.__enter__.side_effect=lambda:kwargs['callback'](array('h',[500]*(16000*6)).tobytes(),16000*6,None,None)
            return capture
        sd.RawInputStream.side_effect=raw_stream
        proc=MagicMock();proc.poll.return_value=0;proc.returncode=0
        def run(args,**kwargs):
            wav=Path(args[args.index('-f')+1]);out=Path(args[args.index('-of')+1]).with_suffix('.txt');seen.extend([wav,out])
            with wave.open(str(wav),'rb') as f:
                self.assertEqual((f.getframerate(),f.getnchannels(),f.getnframes()),(16000,1,96000))
            out.write_text('Hello Cute Kitten',encoding='utf-8');return proc
        with patch.dict(sys.modules,{'sounddevice':sd}),patch('whisper_input.subprocess.Popen',side_effect=run):
            result=recognize(Path('exe'),Path('model'),threading.Event(),queue.Queue())
        self.assertEqual(result.text,'Hello Cute Kitten');self.assertTrue(all(not p.exists() for p in seen));capture.__exit__.assert_called_once()

    def test_no_install_preserves_windows_fallback(self):
        v=PreferredVoiceInput();v.windows=MagicMock();v.windows.active=False
        with patch('whisper_input.installed',return_value=None):v.start(1)
        v.windows.start.assert_called_once_with(1)
    def test_worker_result_and_cancel(self):
        v=PreferredVoiceInput();v.windows=MagicMock();v.windows.active=False
        def worker(exe,model,cancel,status):
            status.put('listening');return VoiceResult('hello','Review')
        with patch('whisper_input.os.name','nt'),patch('whisper_input.installed',return_value=('exe','model')),patch('whisper_input.recognize',side_effect=worker):
            self.assertIn('Starting',v.start());v.job.join(2);self.assertEqual(v.progress(),'listening');self.assertEqual(v.poll().text,'hello');self.assertFalse(v.active)
        gate=threading.Event()
        def waiting(exe,model,cancel,status):gate.set();cancel.wait(1);return VoiceResult('discard','Review')
        with patch('whisper_input.os.name','nt'),patch('whisper_input.installed',return_value=('exe','model')),patch('whisper_input.recognize',side_effect=waiting):
            v.start();self.assertTrue(gate.wait(1));v.cancel();v._retiring.join(2);self.assertFalse(v.active);self.assertIsNone(v.job)

if __name__=='__main__':unittest.main()
