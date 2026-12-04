# Aeropink GitVault — 0.1.0-beta

Create independently verified Git bundles of GitHub repositories without changing remote repositories.

## Quick start / Inicio rápido

Requires Python 3.10+, Git, and a current GitHub CLI (`gh`) with `--slurp` support for account-wide inventory. Private GitHub cloning requires access to those repos through Git's existing credentials. To configure the official GitHub CLI credential helper, run `gh auth setup-git` if needed. This changes your local Git credential configuration; the tool does not run it automatically.

```powershell
gh auth status
python gitvault.py backup --all --output "$HOME\GitHub-Backups" --dry-run
python gitvault.py backup --repo Aeropink130/Aeropink130 --output "$HOME\GitHub-Backups"
python gitvault.py backup --public --output "$HOME\GitHub-Backups"
python gitvault.py verify path\to\file.bundle
python gitvault.py restore path\to\file.bundle restored.git
```

`--all` inventories repos owned by the authenticated account (including forks and private repositories it can access); it does not include all organization or collaborator repos. `--public` restricts that inventory to public repos. Repeat `--repo` to select multiple repos. `--dry-run` lists targets without creating backups. The backup destination must have enough free space for a source mirror, independent verification and bundles. Each run creates a separate timestamped directory and manifest; trust only verified entries. Restore creates a local bare mirror, not a GitHub repo. For a working copy, use `git clone restored.git work`.

Every bundle is restored to an isolated temporary repository, checked using `git fsck --full`, and compared against the source refs before it is written. SHA-256 is recorded; `verify --sha256 HASH` also compares a known checksum. Empty repositories and failed backups are reported rather than marked verified. Temporary files and partial output may remain after abnormal termination. No remote delete, force-push, visibility change or credential storage. GitHub inventory names and backup contents may be private; keep the folder secure and copy to encrypted/offline storage as appropriate.

**Scope:** Git objects reachable from available refs, not complete GitHub backups. Does not separately back up LFS payloads, submodule repositories, wikis, issue/PR metadata, Actions secrets, settings, packages or release assets. No automatic retention or deletion. Live remote authentication and platform-specific behavior are not covered by the automated fixtures.

## Español

Respalda repositorios de GitHub en archivos `.bundle` con historial, ramas y etiquetas accesibles. Comprueba cada respaldo mediante una restauración independiente y registra SHA-256. No borra ni modifica repositorios remotos. No incluye archivos externos LFS, releases, configuraciones ni metadatos completos de GitHub. El comando `restore` crea un espejo local sin modificar el remoto.

## Tests / Pruebas

```shell
python -m unittest -v
```

Beta: local Git fixtures tested on Linux; no real GitHub repository backups have been performed during these tests. Licensed under MIT (see LICENSE).

## Downloads / Descargas

Windows x64 portable builds are prepared by CI; releases are published separately after validation. Extract the ZIP and check the SHA-256 checksum. The executable is unsigned; verify its origin and do not bypass organizational security controls. No Python installation is needed for the bundled executable. Other platforms can run the Python source.

Los ejecutables portables de Windows x64 se preparan mediante CI. Extrae el ZIP y verifica su SHA-256. El ejecutable no tiene firma digital. Para otras plataformas utiliza el código Python.

The portable executable still requires Git and GitHub CLI installed and configured. / El ejecutable portable todavía requiere Git y GitHub CLI.

## Support / Apoyo

Free to use, no telemetry. [Aeropink](https://aeropink.dev) · [Buy Me a Coffee](https://buymeacoffee.com/aeropink) (optional).
