"""Local photo-head experiments. No model calls, face detection or color keying."""
import argparse
import hashlib
import html
import json
import math
import re
import shutil
import time
import zipfile
from pathlib import Path
from statistics import median
from PIL import Image, ImageDraw, ImageFont, ImageChops, ImageSequence, ImageFilter
from pack_wechat import save_transparent_gif

MOTIONS = ('none', 'bounce', 'shake', 'sway', 'scale', 'rotate', 'breathe', 'scroll', 'pulse')


def extract_head(image, mask=None, crop=None):
    """Apply a supplied semantic matte; crop alone never segments a photograph."""
    out = image.convert('RGBA')
    if mask is not None:
        if mask.size != out.size:
            raise ValueError('Mask must match original image dimensions')
        out.putalpha(ImageChops.multiply(out.getchannel('A'), mask.convert('L')))
    if crop is not None:
        if len(crop) != 4 or not (0 <= crop[0] < crop[2] <= out.width and 0 <= crop[1] < crop[3] <= out.height):
            raise ValueError('Crop must be an in-bounds pixel box')
        out = out.crop(tuple(crop))
    alpha = out.getchannel('A')
    if not alpha.getbbox() or alpha.getextrema()[0] != 0:
        raise ValueError('Head requires real alpha or a reviewed head mask; opaque rectangular crops are insufficient')
    return out


def split_grid(image, rows, cols, kind):
    if kind not in ('animation', 'emotions'):
        raise ValueError('Grid kind must explicitly be animation or emotions')
    if kind == 'animation' and (rows, cols) != (3, 3):
        raise ValueError('Animation experiments currently require a 3x3 temporal sheet')
    if kind == 'emotions' and (rows, cols) not in ((2,2), (2,3), (3,4)):
        raise ValueError('Emotion grids support rows x cols: 2x2, 2x3, 3x4')
    if image.width % cols or image.height % rows:
        raise ValueError('Grid dimensions must divide exactly; inspect or pad explicitly')
    w, h = image.width // cols, image.height // rows
    if w != h:
        raise ValueError('Expected equal square cells')
    return [image.crop((c*w,r*h,(c+1)*w,(r+1)*h)) for r in range(rows) for c in range(cols)]


def align_heads(frames, mode='none', anchors=None):
    if mode not in ('none', 'head_center', 'anchors'):
        raise ValueError('Use none, head_center or anchors for heads, never torso')
    if len({f.size for f in frames}) != 1:
        raise ValueError('All head frames need equal source canvas dimensions')
    if mode == 'none':
        return [f.copy() for f in frames]
    if mode == 'anchors':
        if not anchors or len(anchors) != len(frames) or any(len(a)!=2 or any(not 0<=v<=1 for v in a) for a in anchors):
            raise ValueError('Provide one normalized [x,y] stable facial anchor per frame')
        centers = [(x*f.width,y*f.height) for f,(x,y) in zip(frames,anchors)]
    else:
        boxes = [f.getchannel('A').getbbox() for f in frames]
        if not all(boxes): raise ValueError('Empty head frame')
        centers = [((b[0]+b[2])/2,(b[1]+b[3])/2) for b in boxes]
    target = [median(c[i] for c in centers) for i in (0,1)]
    # Expand all canvases equally to retain hair and ears during correction.
    pad = math.ceil(max(abs(c[i]-target[i]) for c in centers for i in (0,1))) + 2
    out=[]
    for f,center in zip(frames,centers):
        canvas=Image.new('RGBA',(f.width+pad*2,f.height+pad*2))
        canvas.alpha_composite(f,(pad+round(target[0]-center[0]),pad+round(target[1]-center[1])))
        out.append(canvas)
    return out


def normalize_heads(frames, size, fraction=.56, center=(.5,.5)):
    boxes=[f.getchannel('A').getbbox() for f in frames]
    if not all(boxes): raise ValueError('Empty head')
    union=(min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes))
    w,h=union[2]-union[0],union[3]-union[1]
    if not .1<=fraction<=.85 or len(center)!=2 or not all(0<=v<=1 for v in center):
        raise ValueError('Invalid head fraction/center')
    scale=size*fraction/max(w,h)
    wh=(max(1,round(w*scale)),max(1,round(h*scale)))
    result=[]
    for frame in frames:
        layer=Image.new('RGBA',(size,size))
        pos=(round(size*center[0]-wh[0]/2),round(size*center[1]-wh[1]/2))
        if pos[0]<0 or pos[1]<0 or pos[0]+wh[0]>size or pos[1]+wh[1]>size:
            raise ValueError('Head placement clips source')
        layer.alpha_composite(frame.crop(union).resize(wh,Image.Resampling.LANCZOS),pos)
        result.append(layer)
    return result


def motion(name, t, amplitude=6):
    if name not in MOTIONS: raise ValueError(f'Unknown motion: {name}')
    t=t%1
    s=math.sin(2*math.pi*t); c=math.cos(2*math.pi*t)
    a=float(amplitude)
    dx=dy=angle=0.; scale=1.
    if name=='bounce': dy=-a*(1-c)/2
    elif name=='shake': dx=a*math.sin(6*math.pi*t)
    elif name=='sway': dx=a*s
    elif name in ('scale','breathe'): scale=1+a/100*s
    elif name=='rotate': angle=a*s
    elif name=='scroll': dy=a*s  # reversible periodic scroll, no wrap seam
    elif name=='pulse': scale=1+a/100*((1-c)/2)**3
    return (round(dx,6),round(dy,6),round(scale,6),round(angle,6))


def transform(layer, spec, t, margin=6):
    spec=spec or {}
    phase=(t-float(spec.get('delay',0)))%1
    easing=spec.get('easing','linear')
    if easing not in ('linear','cosine'): raise ValueError('Unknown easing')
    if easing=='cosine': phase=phase-math.sin(2*math.pi*phase)/(2*math.pi)
    dx,dy,scale,angle=motion(spec.get('name','none'),phase,spec.get('amplitude',6))
    direction=spec.get('direction','default')
    if direction not in ('default','x','y','reverse'): raise ValueError('Unknown direction')
    if direction=='x': dx,dy=dx+dy,0
    elif direction=='y': dx,dy=0,dx+dy
    elif direction=='reverse': dx,dy,angle=-dx,-dy,-angle
    if scale<=0: raise ValueError('Motion scale must be positive')
    n=layer.width
    wh=(max(1,round(n*scale)),max(1,round(n*scale)))
    moved=layer.resize(wh,Image.Resampling.LANCZOS).rotate(angle,Image.Resampling.BICUBIC,expand=True)
    x=round((n-moved.width)/2+dx); y=round((n-moved.height)/2+dy)
    box=moved.getchannel('A').point(lambda a:255 if a>=145 else 0).getbbox()
    if box and min(x+box[0],y+box[1],n-x-box[2],n-y-box[3])<margin:
        raise ValueError('Animation would clip content or violate safe margin; reduce amplitude/font/head size')
    out=Image.new('RGBA',layer.size); out.alpha_composite(moved,(x,y))
    return out


def text_tile(text, box, font_path=None, font_size=72, stroke=0, spacing=0, line_spacing=4, angle=0, ink_spread=0):
    if any(ord(c)>127 for c in text) and not font_path:
        raise ValueError('Chinese text requires an explicit licensed CJK font')
    w,h=map(int,box)
    if not text or min(w,h)<1: raise ValueError('Empty text or region')
    for px in range(int(font_size),5,-1):
        font=ImageFont.truetype(str(font_path),px) if font_path else ImageFont.load_default(size=px)
        lines=text.split('\n')
        widths=[sum(font.getlength(c) for c in line)+spacing*max(0,len(line)-1) for line in lines]
        line_h=max(font.getbbox(line or ' ')[3]-font.getbbox(line or ' ')[1] for line in lines)
        pad=stroke+ink_spread
        tile=Image.new('RGBA',(max(1,math.ceil(max(widths)))+2*pad+4, (line_h+line_spacing+ink_spread*2)*len(lines)+2*pad+4))
        d=ImageDraw.Draw(tile)
        for i,line in enumerate(lines):
            x=(tile.width-widths[i])/2
            for ch in line:
                pos=(x,2+pad+i*(line_h+line_spacing+ink_spread*2))
                d.text(pos,ch,font=font,fill='black',anchor='lt',stroke_width=pad,stroke_fill='white')
                if ink_spread:
                    d.text(pos,ch,font=font,fill='black',anchor='lt',stroke_width=ink_spread,stroke_fill='black')
                x+=font.getlength(ch)+spacing
        tile=tile.rotate(angle,Image.Resampling.BICUBIC,expand=True)
        if ink_spread and tile.getchannel('A').getbbox(): tile=tile.crop(tile.getchannel('A').getbbox())
        if tile.width<=w and tile.height<=h: return tile
    raise ValueError('Text does not fit region; shorten caption or enlarge region')


def text_layers(item,size,font_path):
    style=item.get('style','barrage')
    if style not in ('barrage','roar'): raise ValueError('Only barrage and roar supported')
    blocks=item.get('text_blocks')
    if blocks is None:
        if style=='barrage':
            blocks=[{'text':item.get('caption','')*item.get('repeat',1),'box':[.09,.08+r*.205,.82,.19]} for r in range(4)]
        else:
            raise ValueError('Roar requires independently designed text_blocks and head_center')
    result=[]
    for block in sorted(blocks,key=lambda b:b.get('z',0)):
        x,y,w,h=block['box']
        if min(x,y)<0 or min(w,h)<=0 or x+w>1 or y+h>1: raise ValueError('Text region outside canvas')
        if block.get('fit')=='glyph_box':
            tile=text_tile(block['text'],(size*12,size*12),font_path,font_size=size,spacing=block.get('spacing',0))
            tile=tile.crop(tile.getchannel('A').getbbox()).resize((max(1,round(w*size)),max(1,round(h*size))),Image.Resampling.LANCZOS)
            tile=tile.rotate(block.get('angle',0),Image.Resampling.BICUBIC,expand=True)
            if block.get('stroke',1):
                border=Image.new('RGBA',tile.size,'white')
                border.putalpha(tile.getchannel('A').filter(ImageFilter.MaxFilter(3)))
                border.alpha_composite(tile); tile=border
        else:
            tile=text_tile(block.get('text',item.get('caption','')),(w*size,h*size),font_path,
                           block.get('font_size',72),block.get('stroke',0),block.get('spacing',0),block.get('line_spacing',4),block.get('angle',0),block.get('ink_spread',0))
        layer=Image.new('RGBA',(size,size))
        layer.alpha_composite(tile,(round((x+w/2)*size-tile.width/2),round((y+h/2)*size-tile.height/2)))
        result.append((block.get('z',0),layer,block.get('motion',item.get('text_motion',{}))))
    return result


def barrage_layer(item,size,font_path,t):
    """Tile exact text through an inset viewport; only intended edge text is cropped."""
    spec=item['barrage']
    rows=spec.get('rows',5); margin=spec.get('margin',10)
    cycles=spec.get('cycles',1); gap=spec.get('gap',6)
    direction=spec.get('direction','left')
    if not isinstance(rows,int) or not 1<=rows<=12 or not isinstance(cycles,int) or not 1<=cycles<=4:
        raise ValueError('Barrage requires 1..12 rows and 1..4 integral cycles')
    if not 6<=margin<size/3 or gap<0 or direction not in ('left','right','alternating'):
        raise ValueError('Invalid barrage margin, gap or direction')
    width=size-2*margin; row_h=(size-2*margin)/rows
    tile=text_tile(item['caption'],(size*4,row_h-2),font_path,
                   spec.get('font_size',36),spec.get('stroke',1),spec.get('spacing',0),0)
    period=tile.width+gap
    viewport=Image.new('RGBA',(width,size-2*margin))
    for row in range(rows):
        sign=1 if direction=='right' or (direction=='alternating' and row%2) else -1
        phase=((t%1)*cycles*sign+row*spec.get('stagger',.22))%1
        offset=round(phase*period)
        y=round(row*row_h+(row_h-tile.height)/2)
        for x in range(offset-period,width+period,period):
            viewport.alpha_composite(tile,(x,y))
    layer=Image.new('RGBA',(size,size)); layer.alpha_composite(viewport,(margin,margin))
    return layer


def decoration(name,size,t):
    """Small optional symbols, separately animated without changing identity."""
    if name not in ('tears','hearts'): raise ValueError('Unknown decoration')
    t=t%1; wave=math.sin(2*math.pi*t)
    layer=Image.new('RGBA',(size,size)); d=ImageDraw.Draw(layer)
    for cx in (.26,.74):
        x=cx*size; y=(.52+.03*wave)*size; r=.022*size
        if name=='tears':
            d.ellipse((x-r,y-r,x+r,y+2*r),fill='#64bff0')
        else:
            y=(.27+.025*wave)*size
            d.ellipse((x-2*r,y-r,x,y+r),fill='#ef638e')
            d.ellipse((x,y-r,x+2*r,y+r),fill='#ef638e')
            d.polygon([(x-2*r,y),(x+2*r,y),(x,y+3*r)],fill='#ef638e')
    return layer


def render(heads,item,size=240,frame_count=12,font_path=None):
    if not 4<=frame_count<=120 or not 96<=size<=2048: raise ValueError('Invalid size/frame count')
    if len(heads)>1 and len(heads)!=frame_count: raise ValueError('Temporal sources require one source per output frame')
    heads=normalize_heads(align_heads(heads,item.get('align','none'),item.get('anchors')),size,item.get('head_fraction',.56),item.get('head_center',[.5,.5]))
    if item.get('barrage') is not None and item.get('style','barrage')!='barrage':
        raise ValueError('Scrolling barrage configuration requires barrage style')
    layers=[] if item.get('barrage') is not None else text_layers(item,size,font_path)
    margin=item.get('margin',6)
    frames=[]
    for i in range(frame_count):
        t=i/frame_count
        all_layers=layers+[(item.get('head_z',10),heads[i%len(heads)],item.get('head_motion',{}))]
        if item.get('barrage') is not None:
            all_layers.append((item['barrage'].get('z',0),barrage_layer(item,size,font_path,t),{}))
        if item.get('decoration'):
            all_layers.append((item.get('decoration_z',30),decoration(item['decoration'],size,t),item.get('decoration_motion',{})))
        canvas=Image.new('RGBA',(size,size))
        for _,layer,spec in sorted(all_layers,key=lambda x:x[0]):
            canvas.alpha_composite(transform(layer,spec,t,margin))
        frames.append(canvas)
    if len({f.tobytes() for f in frames})<2: raise ValueError('Frozen animation: select a motion or changing temporal source')
    return frames


def write_json(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')


def inspect_gif(path,size,duration,margin=6):
    with Image.open(path) as im:
        loop=im.info.get('loop'); frames=[f.convert('RGBA') for f in ImageSequence.Iterator(im)]
        im.seek(0)
        total=sum(f.info.get('duration',0) for f in ImageSequence.Iterator(im))
    if loop!=0 or len(frames)<2 or any(f.size!=(size,size) for f in frames): raise ValueError('Invalid GIF geometry/loop/frames')
    if total!=duration: raise ValueError('GIF duration changed during encoding')
    if len({f.tobytes() for f in frames})<2: raise ValueError('Decoded GIF is frozen')
    for frame in frames:
        a=frame.getchannel('A'); b=a.getbbox()
        if a.getextrema()!=(0,255) or not b or min(b[0],b[1],size-b[2],size-b[3])<margin:
            raise ValueError('Decoded GIF transparency/margin failed')
    delta=ImageChops.difference(frames[-1],frames[0]).convert('RGB')
    return {'decoded_frames':len(frames),'duration_ms':total,'bytes':path.stat().st_size,
            'loop_seam_rgb_bbox':delta.getbbox(),'loop_review':'pending',
            'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


def build(manifest,out):
    start=time.monotonic()
    manifest=Path(manifest).resolve(); out=Path(out)
    cfg=json.loads(manifest.read_text(encoding='utf-8')); items=cfg['items']
    if not items or len({i['slug'] for i in items})!=len(items): raise ValueError('Need nonempty unique items')
    if any(not re.fullmatch('[A-Za-z0-9_-]+',i['slug']) for i in items): raise ValueError('Unsafe slug')
    size=cfg.get('size',240); count=cfg.get('frames',12); duration=cfg.get('duration_ms',80)
    if not isinstance(duration,int) or duration<20 or duration%10: raise ValueError('duration_ms must be >=20 and divisible by 10')
    def source(path):
        p=Path(path); return p if p.is_absolute() else manifest.parent/p
    font=source(cfg['font']['path']) if cfg.get('font') else None
    if font and not all(cfg['font'].get(k) for k in ('source','license')): raise ValueError('Record font source and license')
    if out.exists(): raise ValueError('Output exists; use a new version directory')
    prepared=[]
    for item in items:
        image=Image.open(source(item['asset'])).convert('RGBA')
        mask=Image.open(source(item['mask'])) if item.get('mask') else None
        extracted=extract_head(image,mask,item.get('crop'))
        if item.get('grid',{}).get('kind')=='emotions':
            raise ValueError('Emotion grids must be split into separate assets before build, never played as animation')
        heads=split_grid(extracted,**item['grid']) if item.get('grid') else [extracted]
        n=len(heads) if len(heads)>1 else count
        frames=render(heads,item,size,n,font)
        prepared.append((item,heads,frames))
    out.mkdir(parents=True)
    for name in ('gif','png','frames','expression_assets'): (out/name).mkdir()
    if cfg.get('webp'): (out/'webp').mkdir()
    shutil.copy2(manifest,out/'input_manifest.json')
    records=[]; cards=[]
    contact=Image.new('RGB',(size*min(4,len(items)),size*math.ceil(len(items)/4)), '#ededed')
    for index,(item,heads,frames) in enumerate(prepared):
        slug=item['slug']; dest=out/'gif'/f'{slug}.gif'
        kb,colors=save_transparent_gif(frames,dest,duration,max_kb=cfg.get('max_kb',490))
        if dest.stat().st_size>cfg.get('max_kb',490)*1024: raise ValueError('GIF exceeds configured size budget')
        frames[0].save(out/'png'/f'{slug}.png')
        for j,f in enumerate(frames):
            d=out/'frames'/slug; d.mkdir(exist_ok=True); f.save(d/f'{j:03d}.png')
        for j,h in enumerate(heads): h.save(out/'expression_assets'/f'{slug}-{j:03d}.png')
        if cfg.get('webp'): frames[0].save(out/'webp'/f'{slug}.webp',save_all=True,append_images=frames[1:],duration=duration,loop=0,lossless=True)
        record=inspect_gif(dest,size,len(frames)*duration,item.get('margin',6))
        record.update(slug=slug,caption=item.get('caption',''),colors=colors,gif_kb=kb,source_sha256=hashlib.sha256(source(item['asset']).read_bytes()).hexdigest())
        records.append(record)
        bg=Image.new('RGBA',(size,size),'#ededed'); bg.alpha_composite(frames[0]); contact.paste(bg.convert('RGB'),((index%4)*size,(index//4)*size))
        url=f'gif/{slug}.gif?v={record["sha256"][:10]}'
        cards.append(f'<article><h2>{html.escape(item.get("caption",slug))}</h2><div class="pair"><div class="light"><img src="{url}"></div><div class="dark"><img src="{url}"></div></div></article>')
    page='<!doctype html><meta charset="utf-8"><title>大头表情实验预览</title><style>body{font-family:sans-serif;background:#ddd}main{display:flex;flex-wrap:wrap;gap:16px}article{padding:12px;background:white}.pair{display:flex}.light{background:#ededed}.dark{background:#191919}img{width:240px;height:240px}</style><h1>大头表情实验 · 深浅背景</h1><p>自动检查不代表相似度、边缘、首尾或播放验收通过。记录实际观察结果。</p><main>'+''.join(cards)+'</main>'
    (out/'preview.html').write_text(page,encoding='utf-8'); contact.save(out/'contact_sheet.jpg',quality=95)
    report={'technical_validation':'passed','count':len(items),'identity_review':'pending','frame_review':'pending','playback_review':'pending','items':records}
    write_json(out/'quality_report.json',report)
    write_json(out/'generation_log.json',{'mode':'local_composition','model_calls':0,'generation_experiments':cfg.get('generation_records',[]),'font':cfg.get('font'),'parameters':cfg,'processing_seconds':round(time.monotonic()-start,3),'failure_reason':None,'review':report})
    with zipfile.ZipFile(out/'stickers.zip','w',zipfile.ZIP_DEFLATED) as z:
        for folder in ('gif','png','webp'):
            for path in sorted((out/folder).glob('*')): z.write(path,path.relative_to(out))
        z.write(out/'preview.html','preview.html')
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__); sub=parser.add_subparsers(dest='command',required=True)
    b=sub.add_parser('build'); b.add_argument('--manifest',type=Path,required=True); b.add_argument('--out',type=Path,required=True)
    s=sub.add_parser('split'); s.add_argument('--image',type=Path,required=True); s.add_argument('--rows',type=int,required=True); s.add_argument('--cols',type=int,required=True); s.add_argument('--kind',choices=['emotions','animation'],required=True); s.add_argument('--out',type=Path,required=True)
    e=sub.add_parser('extract'); e.add_argument('--image',type=Path,required=True); e.add_argument('--mask',type=Path); e.add_argument('--crop',type=int,nargs=4); e.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists(): raise ValueError('Output exists; choose a new path')
    if args.command=='build': print(json.dumps(build(args.manifest,args.out),ensure_ascii=False))
    elif args.command=='extract':
        im=extract_head(Image.open(args.image),Image.open(args.mask) if args.mask else None,args.crop)
        args.out.parent.mkdir(parents=True,exist_ok=True); im.save(args.out)
    else:
        cells=split_grid(Image.open(args.image),args.rows,args.cols,args.kind)
        args.out.mkdir(parents=True)
        for i,cell in enumerate(cells): cell.save(args.out/f'{i:02d}.png')
        write_json(args.out/'grid.json',{'kind':args.kind,'rows':args.rows,'cols':args.cols,'source':str(args.image),'cell_size':cells[0].size,'review':'pending'})


if __name__=='__main__': main()
