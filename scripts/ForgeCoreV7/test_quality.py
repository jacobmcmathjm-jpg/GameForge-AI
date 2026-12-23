"""Run against one completed candidate. All mutations stay in temporary storage."""
import json,shutil,sys,tempfile,unittest
from pathlib import Path
from PIL import Image
import quality as q
import release
from trial import write
source=Path(sys.argv.pop(1))
spec=json.loads(q.BASE.read_bytes())
class QualityTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp=Path(tmp.name)
        self.identity=json.loads((source/'quality.json').read_bytes())['candidate']
        self.frame=dict(candidate=self.identity,device='Test RTX 3070',width=1920,height=1080,
                        utc='fixture',build='fixture',milliseconds=[16]*600)
        self.review=dict(candidate=self.identity,reviewer='fixture',licenceEvidence='fixture',build='fixture',
            visualNotes='fixture',approve=True,unityInspected=True,allViewsInspected=True,
            rightsConfirmed=True,noVisibleDefects=True,scores={k:95 for k in release.LIMITS})
    def test_real_candidate(self):
        self.assertEqual(self.identity,release.inspect(source))
    def test_missing_map(self):
        shutil.copytree(source/'Unity/Assets/RoomSource',self.tmp/'maps')
        (self.tmp/'maps/wood_table_001_Rough.bytes').unlink()
        with self.assertRaisesRegex(q.Reject,'Missing map'):q.texture_checks(self.tmp/'maps',spec)
    def test_lower_resolution(self):
        shutil.copytree(source/'Unity/Assets/RoomSource',self.tmp/'maps')
        Image.new('RGB',(512,512)).save(self.tmp/'maps/wood_table_001_Diffuse.bytes','JPEG')
        with self.assertRaisesRegex(q.Reject,'2K'):q.texture_checks(self.tmp/'maps',spec)
    def test_wrong_map(self):
        shutil.copytree(source/'Unity/Assets/RoomSource',self.tmp/'maps')
        shutil.copyfile(self.tmp/'maps/wood_table_001_Rough.bytes',self.tmp/'maps/wood_table_001_Diffuse.bytes')
        with self.assertRaisesRegex(q.Reject,'Changed reference'):q.texture_checks(self.tmp/'maps',spec)
    def test_black(self):
        Image.new('RGB',(1024,680)).save(self.tmp/'Classroom.png')
        with self.assertRaisesRegex(q.Reject,'Exposure'):q.images(self.tmp,'day',spec)
    def test_duplicate(self):
        for name in q.SHOTS:shutil.copy(source/'Classroom.png',self.tmp/name)
        with self.assertRaisesRegex(q.Reject,'Repeated'):q.images(self.tmp,'day',spec)
    def test_moved_desk(self):
        plan=json.loads((source/'plan.json').read_bytes())
        next(o for o in plan['placements'] if o['name']=='PupilDesk')['translation'][0]+=.2
        with self.assertRaisesRegex(q.Reject,'Export location'):q.geometry(source/'Unity/Assets/RoomSource',plan)
    def test_changed_after_review(self):
        sample=self.tmp/'copy'
        shutil.copytree(source,sample)
        with (sample/'Classroom.glb').open('ab') as f:f.write(b'changed')
        self.assertNotEqual(q.fingerprint(sample),self.identity)
    def test_rights_pending(self):
        self.review['rightsConfirmed']=False
        with self.assertRaises(q.Reject):release.human(self.review,self.identity)
    def test_bad_score(self):
        self.review['scores']['placement']=94
        with self.assertRaises(q.Reject):release.human(self.review,self.identity)
    def test_average_floor(self):
        self.review['scores']=release.LIMITS
        with self.assertRaises(q.Reject):release.human(self.review,self.identity)
    def test_stale_log(self):
        with self.assertRaises(q.Reject):release.performance(self.frame,'changed')
    def test_hitch(self):
        self.frame['milliseconds'][50]=80
        with self.assertRaises(q.Reject):release.performance(self.frame,self.identity)
    def test_wrong_device(self):
        self.frame['device']='RTX 5090'
        with self.assertRaises(q.Reject):release.performance(self.frame,self.identity)
    def test_local_export_control(self):
        # Synthetic control only. This archive is destroyed on test teardown.
        form=self.tmp/'form.json';log=self.tmp/'log.json';out=self.tmp/'test.zip'
        write(form,self.review);write(log,self.frame)
        self.assertEqual(release.export(source,form,log,out)['candidate'],self.identity)
if __name__=='__main__':unittest.main()
