"""Package the tested Windows binary, documentation and runtime notices."""
import hashlib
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
for filename in ['README.md', 'LICENSE', 'CHANGELOG.md', 'SECURITY.md']:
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
