"""Reproducible synthetic engineering demo. No real identity or image-model call."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageSequence
from photo_head import build, split_grid, write_json


def synthetic_head(emotion=0, blink=0):
    im=Image.new('RGBA',(256,256)); d=ImageDraw.Draw(im)
    # Geometric white cat, deliberately not a photograph.
    d.polygon([(48,100),(40,30),(100,65),(156,65),(216,30),(208,110)],fill='white',outline='#343434',width=3)
    d.ellipse((38,54,218,222),fill='#fff9eb',outline='#343434',width=3)
    for x in (88,164):
        if blink or emotion==0:
            d.arc((x-13,105,x+13,128),180,350,fill='#343434',width=5)
        else: d.ellipse((x-6,108,x+6,124),fill='#343434')
    d.polygon([(120,136),(136,136),(128,146)],fill='#d48b9c')
    if emotion==0: d.ellipse((110,151,146,180),fill='#613c38')
    elif emotion==1: d.ellipse((123,156,135,169),outline='#343434',width=3)
    elif emotion==2:
        d.line((71,97,104,108),fill='#343434',width=5); d.line((153,108,185,97),fill='#343434',width=5)
        d.arc((110,162,146,180),180,360,fill='#343434',width=4)
    else:
        d.ellipse((114,155,142,182),fill='#613c38')
        d.ellipse((78,128,87,161),fill='#61bff2'); d.ellipse((168,128,177,161),fill='#61bff2')
    return im


def run(root,font):
    root=Path(root); root.mkdir(parents=True,exist_ok=False)
    source=root/'sources'; source.mkdir()
    captions=['哈哈哈哈','？？？？','气气气气','哭哭哭哭']
    motions=['bounce','rotate','shake','sway']
    for i in range(4): synthetic_head(i).save(source/f'head-{i}.png')
    font_meta={'path':str(Path(font).resolve()),'source':'https://github.com/notofonts/noto-cjk',
               'license':'SIL Open Font License 1.1; installed Noto font; not redistributed',
               'sha256':hashlib.sha256(Path(font).read_bytes()).hexdigest()}
    common={'size':240,'frames':12,'duration_ms':80,'webp':True,'font':font_meta}
    items=[{'slug':f'e{i+1}','asset':f'sources/head-{i}.png','caption':c,'style':'barrage',
            'head_motion':{'name':motions[i],'amplitude':4},
            'text_blocks':[{'text':c,'box':[.10,.08+r*.205,.80,.18],'stroke':1} for r in range(4)]}
           for i,c in enumerate(captions)]
    write_json(root/'a.json',dict(common,items=items))
    a=build(root/'a.json',root/'a')
    temporal=Image.new('RGBA',(768,768))
    for i in range(9): temporal.alpha_composite(synthetic_head(0,blink=i in (3,4)),((i%3)*256,(i//3)*256))
    temporal.save(source/'temporal.png')
    bitem=dict(items[0],slug='laugh-b',asset='sources/temporal.png',grid={'rows':3,'cols':3,'kind':'animation'},head_motion={'name':'bounce','amplitude':3})
    write_json(root/'b.json',dict(common,items=[bitem],frames=9)); b=build(root/'b.json',root/'b')
    grids=[]
    for rows,cols in ((2,2),(2,3),(3,4)):
        grid=Image.new('RGBA',(256*cols,256*rows))
        for i in range(rows*cols): grid.alpha_composite(synthetic_head(i%4),((i%cols)*256,(i//cols)*256))
        grid.save(source/f'emotions-{rows}x{cols}.png')
        cells=split_grid(grid,rows,cols,'emotions')
        for i,cell in enumerate(cells): cell.save(source/f'grid-{rows}x{cols}-{i}.png')
        grids.append({'rows':rows,'cols':cols,'count':len(cells),'kind':'emotions','content':'synthetic repeated expressions; not a diversity experiment'})
    citem=dict(items[0],slug='laugh-c',asset='sources/grid-2x2-0.png')
    write_json(root/'c.json',dict(common,items=[citem])); c=build(root/'c.json',root/'c')
    page='<!doctype html><meta charset="utf-8"><title>合成工程对比</title><style>body{font-family:sans-serif}main{display:flex;gap:20px}.dark{background:#191919}</style><h1>A/B/C 合成工程对比</h1><p>几何猫测试素材，模型调用0次；不代表真人、宝宝或宠物生成效果。B的眨眼由代码绘制，C网格由代码合成。</p><main>'
    for label,path in [('A 静态素材＋程序动画','a/gif/e1.gif'),('B 人工九帧＋独立文字','b/gif/laugh-b.gif'),('C 人工情绪网格拆分＋程序动画','c/gif/laugh-c.gif')]:
        page+=f'<article><h2>{label}</h2><img src="{path}"><div class="dark"><img src="{path}"></div></article>'
    page+='</main><p><a href="a/preview.html">四张弹幕样品</a> · D：未运行AI对照 · 真实身份／生成耗时／模型成功率／生图调用成本：未验证</p>'
    (root/'comparison.html').write_text(page,encoding='utf-8')
    write_json(root/'experiment_report.json',{'subject_type':'synthetic_geometry_cat','model_calls':0,'A':a,'B':b,'C':c,'emotion_grids':grids,'D':'not_run','identity_comparison':'not_applicable','model_route_recommendation':'undetermined_without_real_photo_trials'})
    paths=sorted(root.glob('*/gif/*.gif'))
    qa=Image.new('RGB',(12*100,len(paths)*220),'#777777'); draw=ImageDraw.Draw(qa)
    for row,path in enumerate(paths):
        with Image.open(path) as im: frames=[f.convert('RGBA') for f in ImageSequence.Iterator(im)]
        draw.text((4,row*220+2),str(path.relative_to(root)),fill='white')
        for col,frame in enumerate(frames):
            for bg_index,color in enumerate(('#ededed','#191919')):
                tile=Image.new('RGBA',frame.size,color); tile.alpha_composite(frame)
                qa.paste(tile.convert('RGB').resize((100,100)),(col*100,row*220+20+100*bg_index))
    qa.save(root/'decoded_frames.jpg',quality=95)
    return root


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--out',required=True,type=Path); p.add_argument('--font',required=True,type=Path)
    args=p.parse_args(); print(run(args.out,args.font))
