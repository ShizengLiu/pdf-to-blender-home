"""Behavioral checks and an isolated two-storey PDF/Blender integration fixture."""
import argparse
import copy
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys
from contextlib import redirect_stdout
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('pdf_workflow',ROOT/'scripts/workflow.py')
workflow=importlib.util.module_from_spec(spec);spec.loader.exec_module(workflow)


def floor(fid,elevation):
    return {'id':fid,'name':'Test '+fid,'elevation':elevation,'height':2.8,
        'calibration':{'page':1 if fid=='f1' else 2,'pdf_points':[[60,360],[360,360]],
            'length_m':6,'evidence':'Synthetic plan: 6000 mm dimension','origin':[60,360],
            'x_axis':[1,0],'y_axis':[0,-1]},
        'slabs':[{'outline':[[0,0],[6,0],[6,5],[0,5]],'material':'OAK'}],
        'ceilings':[{'outline':[[0,0],[6,0],[6,5],[0,5]]}],
        'walls':[
            {'id':'south','start':[0,0],'end':[6,0],'thickness':.2,
             'openings':[{'kind':'door','offset':4.8,'width':.9,'sill':0,'head':2.1,'open':True}]},
            {'id':'east','start':[6,0],'end':[6,5],'thickness':.2},
            {'id':'north','start':[6,5],'end':[0,5],'thickness':.2,
             'openings':[{'kind':'window','offset':1,'width':3,'sill':.65,'head':2.5}]},
            {'id':'west','start':[0,5],'end':[0,0],'thickness':.2,
             'openings':[{'kind':'window','offset':1,'width':3,'sill':.65,'head':2.5}]}],
        'items':[]}


def example():
    f1=floor('f1',0);f2=floor('f2',3)
    f1['items']=[
        {'id':'living-sofa','kind':'sofa','position':[2.0,3.8,0],'size':[2.7,.95,.95],'material':'FABRIC'},
        {'id':'coffee','kind':'table','position':[2,2.2,0],'size':[1.1,.65,.42],'material':'STONE'},
        {'id':'rug','kind':'rug','position':[2,2.6,0],'size':[3.1,2.4,.03],'material':'LINEN'},
        {'id':'storage','kind':'cabinet','position':[2,.4,0],'size':[2.6,.5,.8],'rotation_deg':180},
        {'id':'stair','kind':'stairs','position':[5.2,2.7,0],'size':[1.1,3.6,3],'visible_on':['f2']}]
    f2['slabs']=[{'outline':[[0,0],[4.55,0],[4.55,5],[0,5]],'material':'OAK'},
                 {'outline':[[4.55,0],[6,0],[6,.9],[4.55,.9]],'material':'OAK'},
                 {'outline':[[4.55,4.5],[6,4.5],[6,5],[4.55,5]],'material':'OAK'}]
    f1['ceilings']=copy.deepcopy(f2['slabs'])
    f2['items']=[
        {'id':'bed','kind':'bed','position':[1.6,3.3,0],'size':[1.6,2.2,1.47]},
        {'id':'wardrobe','kind':'cabinet','position':[2.2,.4,0],'size':[3,.55,2.5],'rotation_deg':180,'material':'WHITE'},
        {'id':'desk','kind':'table','position':[3.8,3.9,0],'size':[.8,1.3,.75]},
        {'id':'chair','kind':'chair','position':[3,3.9,0],'size':[.6,.6,.9],'rotation_deg':90,'material':'OLIVE'},
        {'id':'guard','kind':'box','position':[4.52,2.7,0],'size':[.025,3.6,1.0],'material':'GLASS'}]
    return {'version':1,'title':'Two-storey template integration fixture','units':'metres','source_sha256':'fixture',
        'review':{'status':'ready','notes':['Synthetic dimensions are generated with this fixture.'],'unresolved':[]},
        'assumptions':['This synthetic 6 x 5 m model tests the template; it is not the user residence.'],
        'floors':[f1,f2],'cameras':[{'floor':'f1','position':[4.1,1.0,1.6],'target':[2,3.6,1.0],'lens':24}]}


class ValidationTests(unittest.TestCase):
    def setUp(self):
        self.scene=example();self.source={'sha256':'fixture','pages':[{},{}]}

    def test_valid_two_storey_scene(self):
        self.assertEqual(workflow.validation(self.scene,self.source),[])

    def test_stale_source_rejected(self):
        self.scene['source_sha256']='old-pdf'
        self.assertTrue(any('SHA-256' in x for x in workflow.validation(self.scene,self.source)))

    def test_unreviewed_drawing_cannot_build(self):
        self.scene['review']['status']='pending'
        self.assertTrue(workflow.validation(self.scene,self.source))
        self.assertEqual(workflow.validation(self.scene,self.source,False),[])

    def test_missing_scale_cannot_be_guessed(self):
        self.scene['floors'][0]['calibration']['length_m']=None
        self.assertTrue(any('calibration' in x for x in workflow.validation(self.scene,self.source)))

    def test_overlapping_openings_rejected(self):
        wall=self.scene['floors'][0]['walls'][0]
        wall['openings'].append(copy.deepcopy(wall['openings'][0]))
        self.assertTrue(any('overlap' in x for x in workflow.validation(self.scene,self.source)))

    def test_floor_elevation_cannot_overlap(self):
        self.scene['floors'][1]['elevation']=0
        self.assertTrue(any('elevation' in x for x in workflow.validation(self.scene,self.source)))

    def test_unsupported_geometry_rejected(self):
        self.scene['floors'][0]['items'][0]['kind']='unknown'
        self.assertTrue(any('item kind' in x for x in workflow.validation(self.scene,self.source)))

    def test_input_changed_on_disk_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);(p/'input').mkdir();(p/'input/plan.pdf').write_bytes(b'new source')
            workflow.write_json(p/'source.json',self.source);workflow.write_json(p/'scene.json',self.scene)
            with self.assertRaisesRegex(ValueError,'PDF has changed'):workflow.load_project(p)

    def test_unknown_shared_floor_rejected(self):
        self.scene['floors'][0]['items'][0]['visible_on']=['missing']
        self.assertTrue(any('visible_on' in e for e in workflow.validation(self.scene,self.source)))

    def test_invalid_calibration_axes_rejected(self):
        self.scene['floors'][0]['calibration']['y_axis']=[1,0]
        self.assertTrue(any('orthogonal' in e for e in workflow.validation(self.scene,self.source)))

    def test_blender_explicit_path_with_spaces(self):
        with patch.object(workflow.shutil,'which',side_effect=lambda p: p if p=='/Tools/My Blender/blender' else None):
            self.assertEqual(workflow.find_blender('/Tools/My Blender/blender'),'/Tools/My Blender/blender')

    def test_invalid_explicit_blender_does_not_fallback(self):
        with patch.object(workflow.shutil,'which',return_value=None):
            with self.assertRaisesRegex(ValueError,'Blender not found'):workflow.find_blender('missing')

    def test_native_lock_blocks_second_process_and_releases(self):
        with tempfile.TemporaryDirectory() as folder:
            code='import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from workflow import project_lock\nwith project_lock(Path(sys.argv[2])): print("acquired")'
            args=[sys.executable,'-c',code,str(ROOT/'scripts'),folder]
            with workflow.project_lock(Path(folder)):
                blocked=subprocess.run(args,capture_output=True,text=True)
                self.assertNotEqual(blocked.returncode,0)
                self.assertIn('already running',blocked.stderr)
            released=subprocess.run(args,capture_output=True,text=True)
            self.assertEqual(released.returncode,0,released.stderr)


class IntakeTests(unittest.TestCase):
    def test_status_preserves_json_paths_on_legacy_console(self):
        buffer=io.BytesIO()
        stream=io.TextIOWrapper(buffer,encoding='cp1252',errors='strict')
        message={'project':'C:\\plans\\测试'}
        with redirect_stdout(stream):
            workflow.print_status(json.dumps(message,ensure_ascii=False),flush=True)
        self.assertEqual(json.loads(buffer.getvalue().decode('cp1252')),message)

    def test_vector_intake_and_overlay_with_unicode_path(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'plan space 测试'
            prepare(root)
            project=root/'project'
            source=json.loads((project/'source.json').read_text(encoding='utf-8'))
            self.assertEqual(len(source['pages']),2)
            self.assertTrue(all(p['mode']=='vector-review' for p in source['pages']))
            self.assertEqual(len(list((project/'overlays').glob('*.png'))),2)
            with self.assertRaisesRegex(ValueError,'already exists'):workflow.intake(root/'fixture.pdf',project)

    def test_scanned_pdf_routes_to_visual_trace(self):
        from reportlab.pdfgen import canvas
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);im=root/'scan.png';Image.new('RGB',(80,60),'white').save(im)
            pdf=root/'scan.pdf';c=canvas.Canvas(str(pdf));c.drawImage(str(im),20,30);c.save()
            workflow.intake(pdf,root/'project')
            page=json.loads((root/'project/source.json').read_text(encoding='utf-8'))['pages'][0]
            self.assertEqual(page['mode'],'visual-trace')
            self.assertEqual(page['vector_objects'],0)


def prepare(folder):
    from reportlab.pdfgen import canvas
    folder.mkdir(parents=True,exist_ok=False)
    path=folder/'fixture.pdf';c=canvas.Canvas(str(path),pagesize=(440,450))
    scene=example()
    for f in scene['floors']:
        c.setFont('Helvetica',14);c.drawString(60,420,'SYNTHETIC TEST PLAN / '+f['id'])
        c.setLineWidth(9);c.rect(60,90,300,250,stroke=1,fill=0)
        c.setLineWidth(.5);c.line(60,65,360,65)
        c.drawString(190,45,'6000 mm');c.drawString(60,370,'5 x 6 metres; floor elevation '+str(f['elevation']))
        for item in f['items']:
            x,y,_=item['position'];w,d,_=item['size'];c.rect(60+(x-w/2)*50,90+(y-d/2)*50,w*50,d*50,fill=0)
        c.showPage()
    c.save()
    project=folder/'project';workflow.intake(path,project)
    source=json.loads((project/'source.json').read_text(encoding='utf-8'));scene['source_sha256']=source['sha256']
    workflow.write_json(project/'scene.json',scene);workflow.load_project(project);workflow.overlay(project)
    workflow.print_status('Prepared integration scene: '+str(project))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--prepare-integration',type=Path)
    args=parser.parse_args()
    if args.prepare_integration:prepare(args.prepare_integration)
    else:unittest.main(argv=['test_pdf_template'])
