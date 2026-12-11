"""Behavior tests using artificial shapes, never private identity photos."""
import importlib.util
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence

SPEC = importlib.util.find_spec('photo_head')
if SPEC:
    import photo_head as p


def head(shift=0):
    im = Image.new('RGBA', (100, 100))
    ImageDraw.Draw(im).ellipse((25+shift, 20, 70+shift, 80), fill='white')
    return im


class PhotoHeadTests(unittest.TestCase):
    def setUp(self):
        self.assertIsNotNone(SPEC, 'photo_head module must implement photo mode')

    def test_white_fur_preserved_and_opaque_requires_mask(self):
        self.assertEqual(p.extract_head(head()).getpixel((45, 45)), (255,255,255,255))
        with self.assertRaises(ValueError):
            p.extract_head(Image.new('RGB', (100,100), 'white'))
        mask = head().getchannel('A')
        cut = p.extract_head(Image.new('RGB', (100,100), 'white'), mask=mask)
        self.assertEqual(cut.getpixel((45,45)), (255,255,255,255))
        with self.assertRaises(ValueError):
            p.extract_head(head(), mask=Image.new('L', (20,20)))

    def test_grid_distinguishes_emotions_from_animation(self):
        im = Image.new('RGBA', (60,40), 'red')
        cells = p.split_grid(im, rows=2, cols=3, kind='emotions')
        self.assertEqual(len(cells), 6)
        self.assertEqual(cells[0].size, (20,20))
        with self.assertRaises(ValueError):
            p.split_grid(im, rows=2, cols=3, kind='animation')

    def test_alignment_preserves_motion_only_when_requested(self):
        frames=[head(-8),head(8)]
        unchanged=p.align_heads(frames, mode='none')
        fixed=p.align_heads(frames, mode='head_center')
        self.assertNotEqual(unchanged[0].getbbox(), unchanged[1].getbbox())
        self.assertEqual(fixed[0].getbbox(), fixed[1].getbbox())
        fixed=p.align_heads(frames, mode='anchors', anchors=[[.395,.5],[.555,.5]])
        self.assertEqual(fixed[0].getbbox(), fixed[1].getbbox())

    def test_loop_transform_is_periodic(self):
        for name in p.MOTIONS:
            self.assertEqual(p.motion(name, 0, 8), p.motion(name, 1, 8))

    def test_personal_single_and_multiple_and_private_zip(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); head().save(root/'asset.png')
            for count in (1,3):
                config={'size':240,'frames':12,'duration_ms':80,'items':[
                    {'slug':f's{i}', 'asset':'asset.png','caption':'test',
                     'style':'barrage','head_motion':{'name':'bounce','amplitude':5}}
                    for i in range(count)]}
                (root/'input.json').write_text(json.dumps(config))
                out=root/f'v{count}'
                report=p.build(root/'input.json', out)
                self.assertEqual(report['count'],count)
                self.assertEqual(report['identity_review'],'pending')
                with Image.open(out/'gif/s0.gif') as im:
                    frames=[f.convert('RGBA') for f in ImageSequence.Iterator(im)]
                    self.assertGreater(len(frames),1)
                    self.assertEqual(im.info['loop'],0)
                    self.assertEqual(sum(f.info.get('duration',0) for f in ImageSequence.Iterator(im)),960)
                self.assertGreater(len({f.tobytes() for f in frames}),1)
                self.assertEqual(frames[0].getchannel('A').getextrema(),(0,255))
                with zipfile.ZipFile(out/'stickers.zip') as z:
                    self.assertTrue(all(n.startswith(('gif/','png/','webp/')) or n=='preview.html' for n in z.namelist()))
                with self.assertRaises(ValueError): p.build(root/'input.json',out)

    def test_frozen_and_unsafe_input_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unknown motion'): p.render([head()], {'caption':'test','head_motion':{'name':'invalid'}}, size=240)
        with self.assertRaisesRegex(ValueError, 'Frozen'): p.render([head()], {'caption':'test'}, size=240)

    def test_chinese_requires_font_and_motion_clipping_rejected(self):
        with self.assertRaisesRegex(ValueError, 'CJK font'):
            p.render([head()], {'caption':'哈哈','head_motion':{'name':'bounce'}},size=240)
        with self.assertRaisesRegex(ValueError, 'clip'):
            p.render([head()], {'caption':'test','head_motion':{'name':'bounce','amplitude':200}},size=240)

    def test_text_z_order_and_roar_requires_explicit_layout(self):
        with self.assertRaisesRegex(ValueError, 'Roar requires'):
            p.render([head()], {'caption':'test','style':'roar'},size=240)
        base={'caption':'test','style':'roar','head_motion':{'name':'bounce','amplitude':2},
              'text_blocks':[{'text':'TEST','box':[.2,.3,.6,.4],'z':0}]}
        behind=p.render([head()],base,size=240)[0]
        base['text_blocks'][0]['z']=20
        front=p.render([head()],base,size=240)[0]
        self.assertNotEqual(behind.tobytes(),front.tobytes())

    def test_direction_axes_and_decoration_loop(self):
        layer=Image.new('RGBA',(240,240)); layer.alpha_composite(head(),(70,70))
        default=p.transform(layer,{'name':'bounce','amplitude':5},.5).getbbox()
        vertical=p.transform(layer,{'name':'bounce','amplitude':5,'direction':'y'},.5).getbbox()
        self.assertEqual(default,vertical)
        for name in ('tears','hearts'):
            self.assertEqual(p.decoration(name,240,0).tobytes(),p.decoration(name,240,1).tobytes())
            self.assertNotEqual(p.decoration(name,240,0).tobytes(),p.decoration(name,240,.3).tobytes())

    def test_barrage_text_scrolls_and_wraps_without_loop_seam(self):
        self.assertTrue(hasattr(p, 'barrage_layer'), 'Need a periodic tiled text viewport')
        item={'caption':'HA','barrage':{'rows':5,'font_size':32,'gap':8,'stroke':1}}
        first=p.barrage_layer(item,240,None,0)
        self.assertEqual(first.tobytes(),p.barrage_layer(item,240,None,1).tobytes())
        self.assertNotEqual(first.tobytes(),p.barrage_layer(item,240,None,.3).tobytes())
        box=first.getchannel('A').getbbox()
        self.assertGreaterEqual(min(box[0],box[1],240-box[2],240-box[3]),6)
        # Text alone must animate even when the head has no motion.
        frames=p.render([head()],item,size=240)
        self.assertGreater(len({f.tobytes() for f in frames}),1)


if __name__ == '__main__': unittest.main()
