#!/usr/bin/env python3
"""Publish a Groopy catalog archive sent by the GitHub deploy workflow."""

import fcntl
import filecmp
import http.client
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile


BASE = Path('/opt/groopy-catalog/auto')
RELEASES = BASE / 'releases'
ASSETS = BASE / 'shared' / 'assets'
REPOSITORY = 'https://github.com/shaharsolutions/Groopy.git'
HOST = 'groopy.shaharsolutions.com'
RELEASE_FILE = '_groopy-release.json'
REVISION = re.compile(r'[0-9a-f]{40}')
BUNDLE = re.compile(r'<script\b[^>]*\bsrc="(?:\./|/)(assets/[A-Za-z0-9_.-]+\.js)"')
PUBLIC_TYPES = {'.avif', '.css', '.gif', '.html', '.ico', '.jpeg', '.jpg', '.js', '.json',
                '.mjs', '.mp4', '.pdf', '.png', '.svg', '.webmanifest', '.webp', '.woff',
                '.woff2'}


def require_main_head(revision):
    result = subprocess.run(
        ['git', 'ls-remote', '--exit-code', REPOSITORY, 'refs/heads/main'],
        check=True, text=True, capture_output=True, timeout=20,
        env={'PATH': '/usr/bin:/bin', 'GIT_TERMINAL_PROMPT': '0', 'GIT_CONFIG_NOSYSTEM': '1'},
    )
    if result.stdout.split()[0] != revision:
        raise RuntimeError('The revision is no longer at the head of main')


def unpack(site):
    total_size = 0
    with tarfile.open(fileobj=sys.stdin.buffer, mode='r|gz') as archive:
        for count, member in enumerate(archive, start=1):
            total_size += member.size
            if count > 1500 or total_size > 256 * 1024 * 1024:
                raise RuntimeError('The catalog archive exceeds its file or size limit')
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or any(part.startswith('.') for part in relative.parts):
                raise RuntimeError('The catalog archive contains an invalid path')
            if member.isdir():
                continue
            if not member.isfile() or relative.name == RELEASE_FILE or relative.suffix not in PUBLIC_TYPES:
                raise RuntimeError('The catalog archive contains an unsupported entry')
            destination = site / relative
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as data, destination.open('xb') as output:
                shutil.copyfileobj(data, output)


def verify_build(site):
    html = (site / 'index.html').read_text(encoding='utf-8')
    bundle = BUNDLE.search(html)
    if not bundle or f'href="https://{HOST}/"' not in html:
        raise RuntimeError('The catalog HTML is missing the bundle or the canonical URL')
    script = (site / bundle[1]).read_bytes()
    if b'https://server.shaharsolutions.com/groopy-api' not in script:
        raise RuntimeError('The catalog bundle is missing the existing Groopy API')
    if b'https://groopy-seven.vercel.app/#/admin' not in script:
        raise RuntimeError('The catalog bundle is missing the existing admin sign-in')
    json.loads((site / 'manifest.json').read_bytes())
    with (site / 'catalog2026' / 'CatalogWeb 2026.pdf').open('rb') as pdf:
        if pdf.read(5) != b'%PDF-':
            raise RuntimeError('The 2026 catalog PDF is missing or invalid')


def share_assets(site):
    build_assets = site / 'assets'
    for source in build_assets.rglob('*'):
        if not source.is_file():
            continue
        target = ASSETS / source.relative_to(build_assets)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            if not filecmp.cmp(source, target, shallow=False):
                raise RuntimeError(f'An existing cached asset has changed: {target.name}')
            source.unlink()
            os.link(target, source)
        else:
            os.link(source, target)


def set_current(release):
    pending = BASE / '.next'
    pending.unlink(missing_ok=True)
    pending.symlink_to(release.relative_to(BASE))
    pending.replace(BASE / 'current')


def request(method, path):
    connection = http.client.HTTPConnection('172.18.0.1', 8147, timeout=8)
    try:
        connection.request(method, path, headers={'Host': HOST})
        response = connection.getresponse()
        if response.status != 200:
            raise RuntimeError(f'Groopy returned HTTP {response.status} for {path}')
        return response.read(256 * 1024), response.getheader('Content-Type', '')
    finally:
        connection.close()


def smoke(revision):
    html, content_type = request('GET', '/')
    bundle = BUNDLE.search(html.decode('utf-8'))
    if not bundle or not content_type.startswith('text/html'):
        raise RuntimeError('Groopy did not return a catalog document')
    _, content_type = request('HEAD', '/' + bundle[1])
    if 'javascript' not in content_type:
        raise RuntimeError('Groopy did not serve its JavaScript bundle')
    data, _ = request('GET', '/' + RELEASE_FILE)
    if json.loads(data).get('commit') != revision:
        raise RuntimeError('Groopy did not serve the expected revision')


def prune(current, previous):
    releases = sorted(
        (path for path in RELEASES.iterdir() if REVISION.fullmatch(path.name)),
        key=lambda path: path.stat().st_mtime, reverse=True,
    )
    for old in releases[5:]:
        if old not in (current, previous):
            shutil.rmtree(old)
    for asset in ASSETS.rglob('*'):
        if asset.is_file() and asset.stat().st_nlink == 1:
            asset.unlink()


def deploy(revision):
    current = BASE / 'current'
    previous = current.resolve(strict=True)
    if previous.parent != RELEASES or not REVISION.fullmatch(previous.name):
        raise RuntimeError('The Groopy release pointer is invalid')
    require_main_head(revision)
    with tempfile.TemporaryDirectory(prefix='.upload-', dir=BASE) as temporary:
        site = Path(temporary) / 'site'
        site.mkdir()
        unpack(site)
        verify_build(site)
        (site / RELEASE_FILE).write_text(json.dumps({'commit': revision}) + '\n', encoding='utf-8')
        require_main_head(revision)
        if previous.name == revision:
            smoke(revision)
            print(f'Groopy is already serving {revision}')
            return
        share_assets(site)
        release = RELEASES / revision
        if release.exists():
            shutil.rmtree(release)
        site.rename(release)

    set_current(release)
    try:
        smoke(revision)
    except (OSError, ValueError, RuntimeError, http.client.HTTPException):
        set_current(previous)
        smoke(previous.name)
        raise
    print(f'Published Groopy revision {revision}', flush=True)
    prune(release, previous)


if __name__ == '__main__':
    revision = os.environ.get('SSH_ORIGINAL_COMMAND', '')
    if not REVISION.fullmatch(revision):
        sys.exit('This key accepts only a Groopy revision and catalog archive')
    os.umask(0o022)
    with (BASE / '.deploy.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        deploy(revision)
