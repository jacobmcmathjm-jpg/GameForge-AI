import sys,tempfile,unittest,json
from unittest.mock import patch
from pathlib import Path
import engine, classroom
project=Path(sys.argv.pop(1)).resolve()
class QueueTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
    def room(self,n=10):
        classroom.plan(project,self.folder,'Night classroom with %d seats'%n)
        return json.loads((self.folder/'plan.json').read_bytes())
    def test_plans(self):
        for n in (8,10,12):
            data=self.room(n)
            self.assertEqual(data['seats'],n)
            self.assertGreater(data['reachableCells'],2000)
            self.assertEqual(data['light'],'night')
    def test_reject_overlap(self):
        items=self.room()['placements']
        desks=[o for o in items if o['name']=='PupilDesk']
        desks[0]['translation']=desks[1]['translation']
        with self.assertRaisesRegex(ValueError,'Overlapping'):classroom.check(items,10)
    def test_block_exit(self):
        items=self.room()['placements']
        next(o for o in items if o['name']=='PupilDesk')['translation']=[4,0,7.5]
        with self.assertRaisesRegex(ValueError,'Exit blocked'):classroom.check(items,10)
    def test_bad_prompt(self):
        for text in ('classroom 99','day classroom 8; launch','../../xx'):
            with self.assertRaises(ValueError):classroom.prompt(text)
    def test_hardware(self):
        self.assertEqual(engine.policy({'availableMB':128},'auto'),'wait')
        self.assertEqual(engine.policy({'freeVRAM':2300},'auto'),'cpu')
        self.assertEqual(engine.policy({'freeVRAM':5100},'auto'),'auto')
        self.assertEqual(engine.policy({'freeVRAM':5100},'cpu'),'cpu')
    def test_pause(self):
        with patch.object(engine,'report',side_effect=[{'availableMB':40},{'availableMB':3200}]),patch.object(engine.time,'sleep') as delay:
            self.assertEqual(engine.wait_ready(self.folder,'auto'),'auto')
            delay.assert_called_once_with(5)
    def test_failure_limit(self):
        out=self.folder/'queue'
        with patch.object(engine,'run'),patch.object(engine,'launch',side_effect=RuntimeError('forced')) as launch,patch.object(engine,'wait_ready',side_effect=['auto','auto','cpu','cpu']):
            (out/'bell').mkdir(parents=True)
            (out/'bell/Bell.glb').write_bytes(b'test')
            engine.write(out/'queue.json',dict(format=71,project=str(project),briefs=['classroom 8']))
            with self.assertRaisesRegex(RuntimeError,'forced'):engine.queue(project,out,Path(sys.executable),[])
            self.assertEqual([c.args[-1] for c in launch.call_args_list],['auto','cpu','cpu'])
            self.assertFalse((out/'job-000.json').exists())
            self.assertEqual(json.loads((out/'status.json').read_bytes())['stage'],'stopped')
if __name__=='__main__':unittest.main()
