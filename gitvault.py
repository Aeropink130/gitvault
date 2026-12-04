#!/usr/bin/env python3
"""Aeropink GitVault: non-destructive GitHub repository bundles."""
import argparse

VERSION = "0.1.0-beta"
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+\Z')

def repo_name(s):
    if not NAME.fullmatch(s) or s.split('/')[1] in ('.','..'): raise ValueError('Expected owner/repository')
    return s

def run(*args, cwd=None):
    env = dict(os.environ, GIT_TERMINAL_PROMPT='0')
    if getattr(sys, 'frozen', False) and os.name == 'nt':
        # External Git/gh must not inherit PyInstaller's DLL lookup directory.
        import ctypes
        ctypes.windll.kernel32.SetDllDirectoryW(None)
    r = subprocess.run(args, cwd=cwd, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode: raise RuntimeError(f'{args[0]} {args[1]} failed (exit {r.returncode}); check authentication, repository access, disk space and Git setup')
    return r.stdout

def owned_repos(public=False):
    # Paginate the authenticated account's owned repositories only.
    pages=json.loads(run('gh','api','--hostname','github.com','--paginate','--slurp','/user/repos?affiliation=owner&per_page=100'))
    return sorted({repo_name(r['full_name']) for page in pages for r in page if not public or not r['private']},key=str.casefold)

def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def refs(repo):
    return set(run('git','-C',str(repo),'for-each-ref','--format=%(objectname) %(refname)').splitlines())

def verify_bundle(bundle, expected=None):
    bundle=Path(bundle).absolute()
    if not bundle.is_file(): raise ValueError('Bundle not found')
    with tempfile.TemporaryDirectory(prefix='gitvault-verify-') as tmp:
        repo=Path(tmp)/'restored.git'
        run('git','clone','--mirror',str(bundle),str(repo))
        run('git','-C',str(repo),'fsck','--full')
        actual=refs(repo)
        if not actual: raise RuntimeError('Bundle has no refs')
        if expected is not None and actual != expected: raise RuntimeError('Restored refs differ from source')
    return {'sha256':digest(bundle),'refs':len(actual),'bytes':bundle.stat().st_size}

def create_bundle(source, destination):
    destination=Path(destination).absolute()
    if destination.exists(): raise FileExistsError(str(destination))
    # Work in a new isolated folder next to output; publish only after independent restore.
    with tempfile.TemporaryDirectory(prefix='gitvault-work-',dir=destination.parent) as tmp:
        mirror=Path(tmp)/'source.git'; bundle=Path(tmp)/'backup.bundle'
        run('git','clone','--mirror',source,str(mirror))
        expected=refs(mirror)
        if not expected: raise RuntimeError('Empty repository: no Git refs to bundle')
        run('git','-C',str(mirror),'bundle','create',str(bundle),'--all')
        info=verify_bundle(bundle,expected)
        # Exclusive output creation; never replace a previous backup.
        with destination.open('xb') as out, bundle.open('rb') as src:
            import shutil
            shutil.copyfileobj(src,out)
        if digest(destination)!=info['sha256']: raise RuntimeError('Written bundle checksum mismatch')
        return info

def backup(names, output):
    root=Path(output).expanduser().absolute(); root.mkdir(parents=True,exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    session=root/stamp; session.mkdir(); rows=[]
    manifest=session/'manifest.json'
    for i,name in enumerate(names,1):
        # Prefix filenames with numeric ID to avoid Windows reserved names and collisions.
        owner,repo=repo_name(name).split('/'); dest=session/f'{i:04d}-{owner}-{repo}.bundle'
        print(f'[{i}/{len(names)}] {name}',flush=True)
        row={'repository':name,'file':dest.name}
        try: row.update(create_bundle(f'https://github.com/{name}.git',dest),status='verified')
        except (RuntimeError,OSError,ValueError) as e: row.update(status='failed',error=str(e)); print('  Failed:',e,file=sys.stderr)
        rows.append(row)
        temporary_manifest = session / 'manifest.tmp'
        temporary_manifest.write_text(json.dumps(rows, indent=2), encoding='utf-8')
        os.replace(temporary_manifest, manifest)
    print('Backup folder:',session); print(f"Verified {sum(r['status']=='verified' for r in rows)}/{len(rows)}")
    return int(any(r['status']!='verified' for r in rows))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('--version', action='version', version=VERSION); sub=p.add_subparsers(dest='command',required=True)
    b=sub.add_parser('backup'); group=b.add_mutually_exclusive_group(required=True); group.add_argument('--all',action='store_true'); group.add_argument('--public',action='store_true'); group.add_argument('--repo',action='append'); b.add_argument('--output',required=True); b.add_argument('--dry-run',action='store_true')
    v=sub.add_parser('verify'); v.add_argument('bundle'); v.add_argument('--sha256')
    r=sub.add_parser('restore'); r.add_argument('bundle'); r.add_argument('destination')
    a=p.parse_args()
    try:
        if a.command=='backup':
            names=sorted({repo_name(x) for x in a.repo},key=str.casefold) if a.repo else owned_repos(a.public)
            if not names: print('No matching repositories'); return 0
            if a.dry_run: print('\n'.join(names)); return 0
            return backup(names,a.output)
        info=verify_bundle(a.bundle)
        if a.command=='verify':
            if a.sha256 and info['sha256'].lower()!=a.sha256.lower(): raise RuntimeError('Checksum mismatch')
            print(json.dumps(info,indent=2)); return 0
        dest=Path(a.destination).absolute()
        if dest.exists(): raise FileExistsError('Destination already exists')
        run('git','clone','--mirror',str(Path(a.bundle).absolute()),str(dest)); print('Restored mirror:',dest); return 0
    except (OSError,ValueError,RuntimeError) as e: print(f'Error: {e}',file=sys.stderr); return 1
    except KeyboardInterrupt: print('\nCancelled; only entries marked verified in manifest should be trusted.',file=sys.stderr); return 130

if __name__=='__main__': sys.exit(main())
