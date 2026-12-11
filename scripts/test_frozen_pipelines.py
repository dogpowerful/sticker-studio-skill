import json
import tempfile
import unittest
import importlib.util
from pathlib import Path
SPEC=importlib.util.find_spec('verify_frozen_pipelines')
if SPEC: import verify_frozen_pipelines as f


class FrozenPipelineTests(unittest.TestCase):
    def test_frozen_content_detects_drift(self):
        self.assertIsNotNone(SPEC,'Need verification for frozen pipeline snapshots')
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); (root/'assets/pipelines').mkdir(parents=True)
            source=root/'source.txt'; source.write_bytes(b'fixed\n')
            record={'schema_version':1,'pipelines':{'example':{'files':{'source.txt':f.digest(source)}}}}
            (root/'assets/pipelines/frozen-baselines.json').write_text(json.dumps(record))
            self.assertEqual(f.verify(root)['status'],'passed')
            source.write_bytes(b'fixed\r\n')
            self.assertEqual(f.verify(root)['status'],'passed')
            source.write_bytes(b'changed\n')
            with self.assertRaisesRegex(ValueError,'source.txt'): f.verify(root)


if __name__=='__main__': unittest.main()
