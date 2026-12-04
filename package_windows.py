"""Package the tested Windows binary, documentation and runtime notices."""
import hashlib
import json
import importlib.metadata as md
from pathlib import Path
import shutil
import sys
import zipfile

NAME = 'gitvault'
VERSION = '0.1.0-beta'
base = Path('dist') / NAME
if not (base / (NAME + '.exe')).is_file():
    raise SystemExit('Missing Windows executable')
# Fail closed if a future PyInstaller hook reintroduces OpenSSL.
for item in base.rglob('*'):
    name = item.name.lower()
    if item.is_file() and (name.startswith(('libcrypto', 'libssl', '_ssl.', '_hashlib.', 'ssleay', 'libeay'))):
        raise SystemExit(f'Unexpected OpenSSL dependency: {item}')
if sys.version_info[:3] != (3, 14, 10):
    raise SystemExit('Unexpected Python build runtime')
for filename in ['README.md', 'LICENSE', 'CHANGELOG.md', 'SECURITY.md', 'BUILD.md']:
    shutil.copy2(filename, base / filename)
notices = base / 'third-party-licenses'
notices.mkdir(exist_ok=True)
# CPython Windows installer supplies the complete LICENSE.txt.
python_license = Path(sys.base_prefix) / 'LICENSE.txt'
if not python_license.is_file():
    raise SystemExit('CPython license missing; do not distribute')
shutil.copy2(python_license, notices / 'CPython-LICENSE.txt')
# Include license and notice files of installed build/runtime packages.
for dist in md.distributions():
    for file in dist.files or []:
        if any(word in file.name.lower() for word in ('license', 'copying', 'notice')):
            source = Path(dist.locate_file(file))
            if source.is_file():
                target = notices / dist.metadata['Name'] / str(file).replace('..', '_')
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
if NAME == 'disk-explorer':
    shutil.copy2('Start-Disk-Explorer.cmd', base / 'Start-Disk-Explorer.cmd')
if not any(p.is_file() and 'license' in p.name.lower() and 'pyinstaller' in str(p.relative_to(notices)).lower() for p in notices.rglob('*')):
    raise SystemExit('PyInstaller license missing; do not distribute')
(base / 'BUILD-INFO.json').write_text(json.dumps({
    'python': sys.version.split()[0],
    'pyinstaller': md.version('pyinstaller'),
    'platform': sys.platform,
    'openssl_policy': 'Excluded: ssl, _ssl, _hashlib; package fails on OpenSSL DLLs',
    'dependencies': sorted(
        [{'name': dist.metadata['Name'], 'version': dist.version} for dist in md.distributions()],
        key=lambda row: row['name'].lower()
    ),
}, indent=2) + '\n', encoding='utf-8')
output = Path('release-assets')
output.mkdir(exist_ok=True)
archive = output / f'{NAME}-{VERSION}-windows-x64.zip'
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
    for item in sorted(base.rglob('*')):
        if item.is_file():
            z.write(item, item.relative_to(base))
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
(output / 'SHA256SUMS.txt').write_text(f'{checksum}  {archive.name}\n', encoding='ascii')
print(archive)
