import base64
import json
import os
import subprocess
import unittest
from unittest.mock import MagicMock, patch
from voice_input import VoiceInput, VoiceResult, decode_result, _SCRIPT
import test_controls

class VoiceProtocolTests(unittest.TestCase):
    def test_results_and_bounds(self):
        self.assertEqual(decode_result(b'{"status":"ok","text":"  feed   me "}',0).text,'feed me')
        self.assertEqual(len(decode_result(json.dumps({'status':'ok','text':'x'*1100}).encode(),0).text),1000)
        for raw, code in [(b'{}',0),(b'[]',0),(b'garbage',0),(b'{"status":"ok","text":null}',0),(b'{"status":"ok","text":"feed"}',1),(b'x'*17000,0)]:
            r=decode_result(raw,code)
            self.assertFalse(r.text);self.assertTrue(r.message)
        self.assertIn('No local English',decode_result(b'{"status":"unavailable"}',0).message)
        self.assertIn('No speech',decode_result(b'{"status":"empty"}',0).message)

    def test_idle_and_single_flight(self):
        voice=VoiceInput()
        self.assertIsNone(voice.poll(0))
        proc=MagicMock();proc.poll.return_value=None
        voice.process=proc;voice.deadline=18
        self.assertIsNone(voice.poll(1))
        with patch('voice_input.subprocess.Popen') as spawn:
            self.assertEqual(voice.start(2),'Already listening.')
            spawn.assert_not_called()
        proc.poll.return_value=0
        proc.communicate.return_value=(b'{"status":"ok","text":"hello"}',None)
        self.assertEqual(voice.poll(3).text,'hello');self.assertFalse(voice.active)
        self.assertIsNone(voice.poll(4))

    def test_timeout_and_cancel(self):
        voice=VoiceInput();proc=MagicMock();proc.poll.return_value=None
        voice.process=proc;voice.deadline=18
        self.assertIn('timed out',voice.poll(18).message)
        proc.kill.assert_called_once();self.assertFalse(voice.active)
        self.assertIsNone(voice.poll(19))
        voice.process=proc;voice.cancel();self.assertFalse(voice.active)
        self.assertEqual(proc.kill.call_count,2)

    def test_explicit_start_launches_fixed_command(self):
        v=VoiceInput();exe=MagicMock();exe.__truediv__.return_value=exe;exe.is_file.return_value=True
        with patch("voice_input.os.name","nt"), patch("voice_input.Path",return_value=exe), patch("voice_input.subprocess.Popen") as spawn:
            self.assertIn("Listening",v.start(10))
            self.assertEqual(v.deadline,28)
            args,kwargs=spawn.call_args
            self.assertIn("-EncodedCommand",args[0])
            script=base64.b64decode(args[0][-1]).decode("utf-16-le")
            self.assertIn("SetInputToDefaultAudioDevice",script)
            self.assertIn("InstalledRecognizers",script)
            self.assertNotIn("shell",kwargs)
            self.assertTrue(v.active)
            v.cancel()

    @unittest.skipUnless(os.name == 'nt', 'Windows PowerShell parser only')
    def test_windows_script_syntax_without_opening_microphone(self):
        source = _SCRIPT.replace("'", "''")
        command = "$tokens=$null;$errors=$null;[void][System.Management.Automation.Language.Parser]::ParseInput('" + source + "',[ref]$tokens,[ref]$errors);if($errors.Count){$errors|Out-String|Write-Output;exit 1}"
        encoded=base64.b64encode(command.encode('utf-16-le')).decode('ascii')
        result=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-EncodedCommand',encoded],capture_output=True,timeout=15)
        self.assertEqual(result.returncode,0,result.stdout.decode(errors='replace'))

    def test_unsupported_platform(self):
        v=VoiceInput()
        with patch('voice_input.os.name','posix'), patch('voice_input.subprocess.Popen') as spawn:
            self.assertIn('Windows only',v.start())
            spawn.assert_not_called()

class VoiceControls(unittest.TestCase):
    setUp=test_controls.ControlChecks.setUp
    stub=test_controls.ControlChecks.stub

    def setup_voice_ui(self):
        p=self.obj
        p.panel=MagicMock();p.panel.winfo_exists.return_value=True
        p.entry=MagicMock();p.entry.get.return_value=''
        p.voice_button=MagicMock();p.voice_hint=MagicMock()
        p.voice=MagicMock();p.voice.active=True
        return p

    def test_recognized_text_requires_send(self):
        p=self.setup_voice_ui();p.entry.get.return_value='please'
        p.voice.poll.return_value=VoiceResult('feed','Review text.')
        with patch.object(p,'send') as send, patch.object(p,'command') as command:
            p.voice_tick(1)
            send.assert_not_called();command.assert_not_called()
        p.entry.insert.assert_called_once_with('end',' feed')
        p.entry.focus_set.assert_called_once()

    def test_failed_recognition_keeps_draft(self):
        p=self.setup_voice_ui();p.voice.poll.return_value=VoiceResult(message='No speech')
        p.voice_tick(1);p.entry.insert.assert_not_called();p.entry.delete.assert_not_called()
        p.voice_hint.configure.assert_called_with(text='No speech')

    def test_cancel_closing_and_no_background_start(self):
        p=self.setup_voice_ui();p.toggle_voice();p.voice.cancel.assert_called_once()
        p.voice.start.assert_not_called()
        p.voice.cancel.reset_mock();p.close_chat();p.voice.cancel.assert_called_once();self.assertIsNone(p.panel)
        p.voice.active=False;p.voice_tick(1);p.voice.poll.assert_not_called()
        p.voice.start.assert_not_called()

    def test_hidden_chat_stops_capture(self):
        p=self.setup_voice_ui();p.panel.winfo_exists.return_value=False
        p.voice_tick(1);p.voice.cancel.assert_called_once();p.voice.poll.assert_not_called()

if __name__=='__main__':unittest.main()
