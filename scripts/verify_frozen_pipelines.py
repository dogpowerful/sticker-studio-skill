"""Verify frozen assets and implementation; detect unintended baseline changes."""
import argparse
import hashlib
import json
from pathlib import Path


def digest(path):
    data=Path(path).read_bytes()
    if Path(path).suffix in ('.json','.py','.txt','.md','.yaml'):
        data=data.replace(b'\r\n',b'\n')
    return hashlib.sha256(data).hexdigest()


def verify(root):
    root=Path(root).resolve()
    manifest=json.loads((root/'assets/pipelines/frozen-baselines.json').read_text(encoding='utf-8'))
    checked=[]
    for key,record in manifest['pipelines'].items():
        for name,expected in record['files'].items():
            path=(root/name).resolve()
            if not path.is_relative_to(root) or not path.is_file() or digest(path)!=expected:
                raise ValueError(f'Frozen baseline drift in {key}: {name}; restore baseline or create a new pipeline version')
        checked.append(key)
    return {'status':'passed','pipelines':checked,'hash_mode':'SHA256 with CRLF normalized to LF for text files'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parent.parent)
    args=parser.parse_args(); print(json.dumps(verify(args.root),ensure_ascii=False))
