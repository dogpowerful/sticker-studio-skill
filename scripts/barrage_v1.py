"""Pinned barrage_v1 preparation and composition. Image generation stays tool-driven."""
import argparse
import copy
import hashlib
import json
import re
import shutil
from pathlib import Path
from PIL import Image
from photo_head import build as compose, split_grid, extract_head, write_json

ROOT=Path(__file__).resolve().parent.parent
PROFILE=ROOT/'assets/pipelines/barrage_v1.json'
TEMPLATE=ROOT/'assets/prompts/barrage_v1.txt'
EMOTIONS={
    'laugh':'joyful laughter, smiling eyes and naturally open mouth',
    'question':'puzzled, subtle brow asymmetry and questioning eyes',
    'angry':'comically annoyed, brows drawn inward, closed gently pursed lips',
    'cry':'sad, inner brows raised, downturned mouth and small natural tear streaks',
    'neutral':'natural attentive expression',
    'sleepy':'sleepy, eyelids gently lowered and a small natural yawn',
    'hungry':'eager anticipation of food, focused eyes and slightly parted mouth',
    'pout':'feeling wronged, soft brows and a slight pout',
    'kiss':'affectionate kiss expression, gently pursed lips; pets use a relaxed affectionate muzzle',
    'love':'warm affectionate expression, softened eyes and gentle smile',
    'agree':'agreeing with a confident friendly expression and slight chin dip',
    'received':'attentive acknowledgement, alert eyes and a slight friendly smile'
}


def resolve(base,path):
    p=Path(path); return p.resolve() if p.is_absolute() else (base/p).resolve()


def compile_job(job,base):
    base=Path(base)
    allowed={'subject_type','reference_photos','identity_constraints','font','items','sheet','generation_records'}
    if set(job)-allowed: raise ValueError('barrage_v1 is fixed; unsupported fields: '+', '.join(sorted(set(job)-allowed)))
    if job.get('subject_type') not in ('baby','adult','cat','dog'): raise ValueError('subject_type must be baby, adult, cat or dog')
    refs=job.get('reference_photos',[])
    if not 1<=len(refs)<=3 or not all(resolve(base,p).is_file() for p in refs): raise ValueError('Provide 1..3 existing identity reference photos')
    items=job.get('items',[])
    profile=json.loads(PROFILE.read_text(encoding='utf-8'))
    limits=profile['limits']
    if not limits['min_items']<=len(items)<=limits['max_items']: raise ValueError('barrage_v1 supports 1..12 items per set')
    if len({i['slug'] for i in items})!=len(items): raise ValueError('Need unique items')
    for item in items:
        if set(item)-{'slug','caption','emotion','expression','asset'}: raise ValueError('Item layout is fixed by barrage_v1')
        if not re.fullmatch('[A-Za-z0-9_-]+',item['slug']): raise ValueError('Unsafe slug')
        if not isinstance(item.get('caption'),str) or not item['caption'].strip(): raise ValueError('Need a nonempty caption')
        if item.get('emotion') not in EMOTIONS: raise ValueError('Unknown emotion; choose from '+', '.join(EMOTIONS))
        if 'expression' in item and (not isinstance(item['expression'],str) or not item['expression'].strip()):
            raise ValueError('Custom expression must be a nonempty description matching the caption')
    sheet=job.get('sheet')
    if sheet:
        if sheet.get('kind')!='emotions': raise ValueError('barrage_v1 requires emotions, not animation grids')
        shape=(sheet.get('rows'),sheet.get('cols'))
        if shape not in ((2,2),(2,3),(3,4)) or shape[0]*shape[1]!=len(items): raise ValueError('Emotion grid must match item count (4/6/12)')
        if any(i.get('asset') for i in items): raise ValueError('Choose sheet or individual assets, not both')
    cfg=copy.deepcopy(profile['output']); cfg['items']=[]
    if job.get('font'):
        cfg['font']=copy.deepcopy(job['font']); cfg['font']['path']=str(resolve(base,cfg['font']['path']))
        font_path=Path(cfg['font']['path'])
        if not font_path.is_file(): raise ValueError('Configured font file does not exist')
        if not all(cfg['font'].get(k) for k in ('source','license')): raise ValueError('Record font source and license')
        cfg['font']['sha256']=hashlib.sha256(font_path.read_bytes()).hexdigest()
    cfg['generation_records']=copy.deepcopy(job.get('generation_records',[]))
    cfg['pipeline']={'id':profile['id'],'revision':profile['revision'],
                     'profile_sha256':hashlib.sha256(PROFILE.read_bytes()).hexdigest(),
                     'prompt_template_sha256':hashlib.sha256(TEMPLATE.read_bytes()).hexdigest()}
    for item in items:
        entry=copy.deepcopy(profile['layout']); entry.update(slug=item['slug'],caption=item['caption'])
        entry['barrage']=copy.deepcopy(profile['barrage'])
        entry['head_motion']=copy.deepcopy(profile['head_motions'][item['emotion']])
        entry['emotion']=item['emotion']
        entry['expression']=item.get('expression',EMOTIONS[item['emotion']])
        if item.get('asset'): entry['asset']=str(resolve(base,item['asset']))
        cfg['items'].append(entry)
    return cfg


def prepare(job_path,out,*,compiler=compile_job,template=TEMPLATE,pipeline_id='barrage_v1'):
    job_path=Path(job_path).resolve(); out=Path(out)
    job=json.loads(job_path.read_text(encoding='utf-8'))
    cfg=compiler(job,job_path.parent)
    if out.exists(): raise ValueError('Output exists; choose a new version path')
    n=len(job['items']); shape={4:(2,2),6:(2,3),12:(3,4)}.get(n)
    if shape: layout=f'Exactly {shape[0]} rows x {shape[1]} columns of equal SQUARE cells, row-major order.'
    elif n==1: layout='Exactly one photographic head cutout on a square canvas.'
    else: layout='Generate separate head images, one per requested emotion; do not invent an unsupported grid.'
    text=template.read_text(encoding='utf-8')
    replacements={'subject':job['subject_type'],'identity_constraints':job.get('identity_constraints','Preserve the visible reference appearance.'),
                  'layout':layout,'expressions':'\n'.join(f"{i+1}. {item.get('expression',EMOTIONS[item['emotion']])} (intended meaning: {item['caption']})" for i,item in enumerate(job['items']))}
    for key,value in replacements.items(): text=text.replace('{{'+key+'}}',value)
    out.mkdir(parents=True); (out/'input').mkdir(); (out/'prompts').mkdir(); (out/'sources').mkdir()
    snapshot=copy.deepcopy(job); snapshot['reference_photos']=[]
    for i,ref in enumerate(job['reference_photos'],1):
        src=resolve(job_path.parent,ref); relative=Path('input')/f'reference-{i}{src.suffix}'
        shutil.copy2(src,out/relative); snapshot['reference_photos'].append(relative.as_posix())
    if cfg.get('font'): snapshot['font']=cfg['font']
    for item in snapshot['items']:
        if item.get('asset'): item['asset']=str(resolve(job_path.parent,item['asset']))
    if snapshot.get('sheet'): snapshot['sheet']['path']=str(resolve(job_path.parent,snapshot['sheet']['path']))
    (out/'prompts/emotions-v1.txt').write_text(text,encoding='utf-8')
    write_json(out/'job.json',snapshot)
    write_json(out/'generation_record.json',{'pipeline':cfg['pipeline'],'subject_type':job['subject_type'],
               'reference_photos':snapshot['reference_photos'],'prompt':'prompts/emotions-v1.txt',
               'status':'pending_image_generation','tool':None,'input_parameters':None,'output':None,
               'started_at':None,'completed_at':None,'elapsed_seconds':None,'model_calls':0,
               'failure_reason':None,'identity_review':'pending','frame_review':'pending','playback_review':'pending'})
    return {'pipeline_id':pipeline_id,'output':str(out),'next':'Use built-in imagegen with the saved prompt and inspected identity photos; save actual output and update job sources and generation records.'}


def build(job_path,out,*,compiler=compile_job):
    job_path=Path(job_path).resolve(); out=Path(out).resolve()
    job=json.loads(job_path.read_text(encoding='utf-8')); cfg=compiler(job,job_path.parent)
    if out.exists(): raise ValueError('Output exists; choose a new version path')
    sheet=job.get('sheet')
    if sheet:
        path=resolve(job_path.parent,sheet['path'])
        with Image.open(path) as im: cells=split_grid(im.convert('RGBA'),sheet['rows'],sheet['cols'],'emotions')
    else:
        if any('asset' not in item for item in cfg['items']): raise ValueError('Generation pending: provide sheet or every item asset')
        cells=[]
        for item in cfg['items']:
            with Image.open(item['asset']) as im: cells.append(im.convert('RGBA'))
    # Check real alpha before creating any output. Never key out white fur/eyes.
    cells=[extract_head(cell) for cell in cells]
    out.mkdir(parents=True); assets=out/'source_assets'; assets.mkdir()
    for item,cell in zip(cfg['items'],cells):
        path=assets/f"{item['slug']}.png"; cell.save(path); item['asset']=str(path)
    manifest=out/'pipeline_manifest.json'; write_json(manifest,cfg)
    report=compose(manifest,out/'result')
    report['pipeline_id']=cfg['pipeline']['id']; report['pipeline_revision']=cfg['pipeline']['revision']
    write_json(out/'result/quality_report.json',report)
    logpath=out/'result/generation_log.json'; log=json.loads(logpath.read_text(encoding='utf-8'))
    log['pipeline']=cfg['pipeline']; log['review']=report; write_json(logpath,log)
    write_json(out/'pipeline_run.json',{'pipeline':cfg['pipeline'],'subject_type':job['subject_type'],
               'reference_photo_hashes':[hashlib.sha256(resolve(job_path.parent,p).read_bytes()).hexdigest() for p in job['reference_photos']],
               'manifest':'pipeline_manifest.json','result':'result','technical_validation':report['technical_validation']})
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['prepare','build']); parser.add_argument('--job',type=Path,required=True); parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args(); print(json.dumps((prepare if args.command=='prepare' else build)(args.job,args.out),ensure_ascii=False))


if __name__=='__main__': main()
