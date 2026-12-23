"""Integration tests with a real V6 project, using the Blender executable only for the live trial."""
import sys,tempfile,unittest,subprocess,json
from pathlib import Path
from unittest.mock import patch
import trial
project=Path(sys.argv.pop(1)).resolve()
class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)/'jobs'
    def start(self,stop=None):
        trial.run(project,self.folder,Path(sys.executable),'auto',stop)
    def test_stop_resume_and_repair(self):
        self.start('audit')
        with patch.object(trial,'audit',side_effect=AssertionError('repeated')):self.start('audit')
        (self.folder/'school.json').write_text('damaged')
        self.start('audit')
        self.assertEqual(json.loads((self.folder/'school.json').read_text())['rooms'],23)
    def test_interruption(self):
        with patch.object(trial,'blender',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):self.start()
        state=json.loads((self.folder/'state.json').read_bytes())
        self.assertEqual(state['active'],'make')
        self.assertEqual(list(state['done']),['audit'])
        self.assertFalse((self.folder/'catalogue.json').exists())
    def test_fallback(self):
        modes=[]
        def mock(exe,stage,mode):
            modes.append(mode)
            if mode=='auto':raise subprocess.CalledProcessError(1,'test')
            if mode=='make':
                (stage/'Bell.blend').write_bytes(b'test')
                (stage/'Bell.glb').write_bytes((project/'Sources/Monitor/Monitor.glb').read_bytes())
            else:
                (stage/'Bell.png').write_bytes(bytes.fromhex('89504e470d0a1a0a'))
                trial.write(stage/'device.json',dict(dimensionsWidthDepthHeight=[1,1,1]))
        with patch.object(trial,'blender',side_effect=mock):self.start()
        self.assertEqual(modes,['make','auto','cpu'])
    def test_lock(self):
        self.folder.mkdir()
        with trial.lock(self.folder):
            with self.assertRaises(OSError):self.start()
    def test_unrelated_directory(self):
        self.folder.mkdir()
        (self.folder/'Bell.glb').write_bytes(b'keep')
        with self.assertRaises(ValueError):self.start()
        self.assertEqual((self.folder/'Bell.glb').read_bytes(),b'keep')
    def test_project_is_read_only(self):
        with self.assertRaises(ValueError):trial.run(project,project/'test',Path(sys.executable),'cpu',None)
if __name__=='__main__':unittest.main()
