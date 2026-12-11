import json
import tempfile
import unittest
import importlib.util
from pathlib import Path
from PIL import Image, ImageDraw
from photo_head import text_tile,render
SPEC=importlib.util.find_spec('roar_v1')
if SPEC: import roar_v1 as r


class RoarTests(unittest.TestCase):
    def setUp(self): self.assertIsNotNone(SPEC,'roar_v1 must provide independent layouts')

    def fixture(self,root):
        im=Image.new('RGBA',(100,100)); ImageDraw.Draw(im).ellipse((20,10,80,90),fill='white'); im.save(root/'head.png')
        return {'subject_type':'adult','reference_photos':['head.png'],'items':[{'slug':'a','caption':'HELLO!','emotion':'laugh','asset':'head.png','layout':'impact'}]}

    def test_independent_layout_and_exact_text(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.fixture(root)
            cfg=r.compile_job(job,root); item=cfg['items'][0]
            self.assertEqual(cfg['pipeline']['id'],'roar_v1')
            self.assertEqual(item['style'],'roar'); self.assertNotIn('barrage',item)
            self.assertEqual(''.join(b['text'] for b in item['text_blocks']),item['caption'])
            job['items'][0].update(layout='split',caption_parts=['HEL','LO!'])
            other=r.compile_job(job,root)['items'][0]
            self.assertNotEqual(item['head_center'],other['head_center'])
            job['items'][0]['caption_parts']=['WRONG','TEXT']
            with self.assertRaisesRegex(ValueError,'caption'): r.compile_job(job,root)

    def test_prepare_and_build(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.fixture(root); path=root/'job.json'; path.write_text(json.dumps(job))
            r.prepare(path,root/'prep')
            record=json.loads((root/'prep/generation_record.json').read_text())
            self.assertEqual(record['pipeline']['id'],'roar_v1')
            report=r.build(path,root/'run'); self.assertEqual(report['pipeline_id'],'roar_v1')
            self.assertTrue((root/'run/result/stickers.zip').is_file())

    def test_count_and_layout_errors(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.fixture(root)
            job['items'][0]['layout']='unknown'
            with self.assertRaisesRegex(ValueError,'layout'): r.compile_job(job,root)
            job['items']=[dict(self.fixture(root)['items'][0],slug=f'i{i}') for i in range(13)]
            with self.assertRaisesRegex(ValueError,'12'): r.compile_job(job,root)

    def test_heavy_ink_and_large_caption_wrap(self):
        normal=text_tile('HA',(200,180),font_size=70)
        heavy=text_tile('HA',(200,180),font_size=70,ink_spread=2)
        def black(im): return sum(1 for y in range(im.height) for x in range(im.width) if (px:=im.getpixel((x,y)))[3]>128 and max(px[:3])<30)
        self.assertGreater(black(heavy),black(normal)*1.15)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); job=self.fixture(root)
            job['items'][0].update(layout='split',caption_parts=['HEL','LO!'])
            item=r.compile_job(job,root)['items'][0]
            self.assertIn('\n',item['text_blocks'][0]['text'])
            self.assertGreaterEqual(item['text_blocks'][0]['ink_spread'],2)

    def test_reference_and_extended_template_catalog(self):
        self.assertTrue(hasattr(r,'CATALOG'),'Need reusable reference composition templates')
        catalog=json.loads(r.CATALOG.read_text(encoding='utf-8'))['templates']
        self.assertEqual(sum(t['origin']=='reference' for t in catalog.values()),12)
        self.assertGreaterEqual(sum(t['origin']=='extension' for t in catalog.values()),4)
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            for key,t in catalog.items():
                job=self.fixture(root); item=job['items'][0]; item.pop('layout')
                item.update(template=key,caption=t['caption'],caption_parts=t['parts'])
                cfg=r.compile_job(job,root)['items'][0]
                self.assertEqual(cfg['template'],key)
                self.assertEqual(''.join(b['text'] for b in cfg['text_blocks']),t['caption'])
                self.assertTrue(all(b['fit']=='glyph_box' for b in cfg['text_blocks']))
                ascii_parts=['H'*len(part) for part in t['parts']]
                item.update(caption=''.join(ascii_parts),caption_parts=ascii_parts)
                test_item=r.compile_job(job,root)['items'][0]
                frames=render([Image.open(root/'head.png')],test_item,size=240,frame_count=24)
                self.assertEqual(len(frames),24)
            item['caption_parts']=['wrong']
            with self.assertRaisesRegex(ValueError,'caption'): r.compile_job(job,root)

    def test_thanks_uses_grateful_smile_instead_of_kiss(self):
        templates=json.loads(r.CATALOG.read_text(encoding='utf-8'))['templates']
        example=json.loads((r.ROOT/'assets/examples/roar_v1_12.json').read_text(encoding='utf-8'))
        thanks=next(i for i in example['items'] if i['template']=='ref_thanks')
        self.assertNotEqual(templates['ref_thanks']['emotion'],'kiss')
        self.assertNotEqual(thanks['emotion'],'kiss')
        self.assertIn('grateful',thanks['expression'])


if __name__=='__main__': unittest.main()
