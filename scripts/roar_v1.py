"""Roar head stickers: independent typography layouts, shared photo processing."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import barrage_v1 as common

ROOT=Path(__file__).resolve().parent.parent
PROFILE=ROOT/'assets/pipelines/roar_v1.json'
TEMPLATE=ROOT/'assets/prompts/roar_v1.txt'
CATALOG=ROOT/'assets/templates/roar_templates.json'


def compile_job(job,base):
    cleaned=copy.deepcopy(job)
    for item in cleaned.get('items',[]):
        item.pop('layout',None); item.pop('caption_parts',None); item.pop('template',None)
    cfg=common.compile_job(cleaned,base)
    profile=json.loads(PROFILE.read_text(encoding='utf-8'))
    cfg.update(copy.deepcopy(profile['output']))
    cfg['pipeline']={'id':'roar_v1','revision':profile['revision'],
                     'profile_sha256':hashlib.sha256(PROFILE.read_bytes()).hexdigest(),
                     'prompt_template_sha256':hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()}
    catalog=json.loads(CATALOG.read_text(encoding='utf-8'))['templates']
    cfg['pipeline']['composition_templates_sha256']=hashlib.sha256(CATALOG.read_bytes()).hexdigest()
    for source,item in zip(job['items'],cfg['items']):
        if source.get('template'):
            key=source['template']
            if key not in catalog: raise ValueError('Unknown roar template')
            if 'layout' in source: raise ValueError('Choose template or legacy layout, not both')
            template=catalog[key]
            parts=source.get('caption_parts',template['parts'] if source['caption']==template['caption'] else None)
            if not isinstance(parts,list) or len(parts)!=len(template['slots']) or any(not isinstance(p,str) or not p for p in parts) or ''.join(parts)!=source['caption']:
                raise ValueError('caption_parts must match template slots and concatenate exactly to caption')
            item.pop('barrage',None)
            item.update(style='roar',template=key,head_center=template['head_center'],head_fraction=template['head_fraction'],head_motion={'name':'sway','amplitude':.6})
            item['text_blocks']=[dict(copy.deepcopy(slot),text=part,fit='glyph_box',stroke=1,motion={'name':'scale','amplitude':.7}) for slot,part in zip(template['slots'],parts)]
            continue
        layout_id=source.get('layout','impact')
        if layout_id not in profile['layouts']: raise ValueError('Unknown roar layout')
        layout=copy.deepcopy(profile['layouts'][layout_id])
        parts=source.get('caption_parts')
        slots=len(layout['blocks'])
        if parts is None:
            caption=source['caption']
            if slots==1: parts=[caption]
            else:
                split=max(1,len(caption)//2); parts=[caption[:split],caption[split:]]
        if not isinstance(parts,list) or len(parts)!=slots or any(not isinstance(p,str) or not p for p in parts) or ''.join(parts)!=source['caption']:
            raise ValueError('caption_parts must be nonempty and concatenate exactly to caption; match layout slot count')
        item.pop('barrage',None)
        item.update(style='roar',layout=layout_id,head_center=layout['head_center'],head_fraction=layout['head_fraction'])
        item['head_motion']={'name':'sway','amplitude':1}
        item['text_blocks']=[]
        for part,block in zip(parts,layout['blocks']):
            display=part
            if block.pop('vertical',False): display='\n'.join(part)
            else:
                for index in sorted(block.pop('line_breaks',[]),reverse=True):
                    if 0<index<len(part): display=display[:index]+'\n'+display[index:]
            block.update(text=display,stroke=1,ink_spread=2,line_spacing=0)
            item['text_blocks'].append(block)
    return cfg


def prepare(job_path,out):
    return common.prepare(job_path,out,compiler=compile_job,template=TEMPLATE,pipeline_id='roar_v1')


def build(job_path,out):
    return common.build(job_path,out,compiler=compile_job)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('command',choices=['prepare','build']); p.add_argument('--job',type=Path,required=True); p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); print(json.dumps((prepare if args.command=='prepare' else build)(args.job,args.out),ensure_ascii=False))
