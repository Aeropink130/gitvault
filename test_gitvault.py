import shutil
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import json
from gitvault import owned_repos, backup
from gitvault import create_bundle, verify_bundle, repo_name, run, refs, digest

@unittest.skipUnless(shutil.which('git'),'Git not installed')
class GitTests(unittest.TestCase):
    def test_bundle_restore_branches_and_tags(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); source=root/'source'; source.mkdir(); run('git','init',str(source))
            run('git','-C',str(source),'config','user.name','Test'); run('git','-C',str(source),'config','user.email','test@example.invalid')
            (source/'file').write_text('hello'); run('git','-C',str(source),'add','file'); run('git','-C',str(source),'commit','-m','initial'); run('git','-C',str(source),'branch','feature'); run('git','-C',str(source),'tag','v1')
            bundle=root/'test.bundle'; info=create_bundle(str(source),bundle)
            self.assertEqual(info['refs'],3); self.assertEqual(info['sha256'],digest(bundle)); self.assertEqual(verify_bundle(bundle),info)
            restored=root/'restored.git'; run('git','clone','--mirror',str(bundle),str(restored)); self.assertEqual(refs(restored),refs(source))
            with self.assertRaises(FileExistsError): create_bundle(str(source),bundle)
    def test_corrupt_bundle(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/'bad.bundle'; path.write_bytes(b'bad')
            with self.assertRaises(RuntimeError): verify_bundle(path)
    def test_empty_repo(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); source=root/'source'; run('git','init',str(source)); output=root/'empty.bundle'
            with self.assertRaises(RuntimeError): create_bundle(str(source),output)
            self.assertFalse(output.exists())
    def test_invalid_repo(self):
        for value in ('../abc','https://github.com/a/b','a/..','a/b/c'):
            with self.assertRaises(ValueError): repo_name(value)
        self.assertEqual(repo_name('owner/repo'),'owner/repo')

    def test_paginated_inventory(self):
        pages = [[{'full_name': 'owner/a', 'private': False}],
                 [{'full_name': 'owner/b', 'private': True}, {'full_name': 'owner/a', 'private': False}]]
        with patch('gitvault.run', return_value=json.dumps(pages)):
            self.assertEqual(owned_repos(), ['owner/a', 'owner/b'])
            self.assertEqual(owned_repos(public=True), ['owner/a'])

    def test_failed_backup_manifest(self):
        with tempfile.TemporaryDirectory() as t:
            with patch('gitvault.create_bundle', side_effect=RuntimeError('test failure')):
                self.assertEqual(backup(['owner/repo'], t), 1)
            manifest = next(Path(t).glob('*/manifest.json'))
            data = json.loads(manifest.read_text())
            self.assertEqual(data[0]['status'], 'failed')
            self.assertFalse((manifest.parent / 'manifest.tmp').exists())

if __name__=='__main__': unittest.main()
