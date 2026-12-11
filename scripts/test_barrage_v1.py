"""Fixed-pipeline behavior, independent of private likeness assets."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

SPEC=importlib.util.find_spec('barrage_v1')
if SPEC:
    import barrage_v1 as p


class BarragePipelineTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(SPEC, 'Named barrage_v1 pipeline missing')

    def job(self, root):
        im=Image.new('RGBA',(100,100)); ImageDraw.Draw(im).ellipse((20,10,80,90),fill='white')
        im.save(root/'head.png'); im.convert('RGB').save(root/'reference.png')
        return {'subject_type':'adult','reference_photos':['reference.png'],
                'items':[{'slug':'laugh','caption':'HA','emotion':'laugh','asset':'head.png'}]}

    def test_fixed_profile_and_no_silent_overrides(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root)
            cfg=p.compile_job(job,root)
            self.assertEqual((cfg['size'],cfg['frames'],cfg['duration_ms']),(240,24,80))
            item=cfg['items'][0]
            self.assertEqual(item['barrage']['rows'],5)
            self.assertEqual(item['barrage']['direction'],'left')
            self.assertEqual(item['head_fraction'],.63)
            self.assertEqual(item['head_motion'],{'name':'bounce','amplitude':2})
            job['size']=480
            with self.assertRaisesRegex(ValueError,'fixed'): p.compile_job(job,root)

    def test_prepare_preserves_reference_and_writes_species_prompt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root); job['subject_type']='cat'
            path=root/'job.json'; path.write_text(json.dumps(job))
            out=root/'prepared'; p.prepare(path,out)
            self.assertTrue((out/'input/reference-1.png').is_file())
            prompt=(out/'prompts/emotions-v1.txt').read_text(encoding='utf-8')
            self.assertIn('cat',prompt)
            self.assertIn('fur',prompt)
            self.assertNotIn('{{',prompt)

    def test_build_single_sticker_and_logs_version(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); path=root/'job.json'; path.write_text(json.dumps(self.job(root)))
            out=root/'run'; result=p.build(path,out)
            self.assertEqual(result['pipeline_id'],'barrage_v1')
            with Image.open(out/'result/gif/laugh.gif') as im:
                frames=[f.convert('RGBA') for f in ImageSequence.Iterator(im)]
                self.assertEqual(im.n_frames,24)
                self.assertGreater(len({f.crop((10,10,230,44)).tobytes() for f in frames}),1)
            log=json.loads((out/'result/generation_log.json').read_text(encoding='utf-8'))
            self.assertEqual(log['pipeline']['id'],'barrage_v1')

    def test_emotion_sheet_is_split_not_played(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root)
            sheet=Image.new('RGBA',(200,200))
            for i in range(4): sheet.alpha_composite(Image.open(root/'head.png'),((i%2)*100,(i//2)*100))
            sheet.save(root/'sheet.png')
            job['items']=[{'slug':f's{i}','caption':'HA','emotion':'laugh'} for i in range(4)]
            job['sheet']={'path':'sheet.png','rows':2,'cols':2,'kind':'emotions'}
            path=root/'job.json'; path.write_text(json.dumps(job))
            out=root/'run'; result=p.build(path,out)
            self.assertEqual(result['count'],4)
            self.assertEqual(len(list((out/'source_assets').glob('s*.png'))),4)
            job['sheet']['kind']='animation'
            with self.assertRaisesRegex(ValueError,'emotions'): p.compile_job(job,root)

    def test_twelve_items_supported_and_thirteen_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root)
            job['items']=[dict(job['items'][0],slug=f's{i:02d}') for i in range(12)]
            self.assertEqual(len(p.compile_job(job,root)['items']),12)
            job['items'].append(dict(job['items'][0],slug='s12'))
            with self.assertRaisesRegex(ValueError,'12'): p.compile_job(job,root)

    def test_twelve_emotions_and_custom_expression_match_prompt_order(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root)
            emotions=['laugh','question','angry','cry','sleepy','hungry','pout','kiss','love','agree','received','neutral']
            job['items']=[{'slug':f's{i:02d}','caption':f'caption-{i:02d}','emotion':e} for i,e in enumerate(emotions)]
            job['items'][4]['expression']='eyes gently closed, sleepy yawn, keep original face'
            path=root/'job.json'; path.write_text(json.dumps(job))
            p.prepare(path,root/'prepared')
            text=(root/'prepared/prompts/emotions-v1.txt').read_text(encoding='utf-8')
            self.assertIn('3 rows x 4 columns',text)
            self.assertIn(job['items'][4]['expression'],text)
            self.assertEqual(sorted(text.index(f'caption-{i:02d}') for i in range(12)),[text.index(f'caption-{i:02d}') for i in range(12)])

    def test_twelve_grid_outputs_twelve_independent_gifs(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.job(root); sheet=Image.new('RGBA',(400,300))
            for i in range(12):
                cell=Image.open(root/'head.png').convert('RGBA')
                ImageDraw.Draw(cell).rectangle((35,30,65,40+i*2),fill=(i*20,40,80,255))
                sheet.alpha_composite(cell,((i%4)*100,(i//4)*100))
            sheet.save(root/'sheet.png')
            job['items']=[{'slug':f's{i:02d}','caption':f'HA{i:02d}','emotion':'neutral'} for i in range(12)]
            job['sheet']={'path':'sheet.png','rows':3,'cols':4,'kind':'emotions'}
            path=root/'job.json'; path.write_text(json.dumps(job))
            report=p.build(path,root/'run')
            self.assertEqual(report['count'],12)
            self.assertEqual(len(list((root/'run/result/gif').glob('*.gif'))),12)
            self.assertEqual([i['caption'] for i in report['items']],[i['caption'] for i in job['items']])
            self.assertEqual(len({i['source_sha256'] for i in report['items']}),12)


if __name__=='__main__': unittest.main()
