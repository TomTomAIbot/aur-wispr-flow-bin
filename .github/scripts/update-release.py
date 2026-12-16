"""Pin only stable releases signed by Wispr's Linux release or backup key."""
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

FEED = 'https://dl.wisprflow.com/wispr-flow/linux/x64/latest.json'
# Pinned from https://dl.wisprflow.com/linux/install.sh on 2026-12-16.
KEYS = (
    'MCowBQYDK2VwAyEAwjuFOxA9xGRHOuuH22w4OECjO+KCW5vAssjJ3wVQ4d4=',
    'MCowBQYDK2VwAyEAdtOefxgGsjyKjjPtoy8G0bZ/rtAtOB5lkofYFblT4Lk=',
)
VERSION = r'[0-9]+\.[0-9]+\.[0-9]+'


def verify(feed):
    version, url, digest = feed['version'], feed['url'], feed['sha256']
    if (not re.fullmatch(VERSION, version) or url != f'WisprFlow-{version}-x64.AppImage'
            or not re.fullmatch('[a-f0-9]{64}', digest)):
        raise ValueError('Unexpected stable release metadata')
    statement = f'wispr-flow-linux-update-v1\narch=x64\nversion={version}\nurl={url}\nsha256={digest}\n'
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'message').write_text(statement)
        (path / 'sig').write_bytes(base64.b64decode(feed['signature'], validate=True))
        for key in KEYS:
            (path / 'key').write_bytes(base64.b64decode(key))
            result = subprocess.run(['openssl', 'pkeyutl', '-verify', '-pubin', '-keyform', 'DER',
                                     '-inkey', 'key', '-rawin', '-in', 'message', '-sigfile', 'sig'],
                                    cwd=path, capture_output=True)
            if result.returncode == 0:
                return version, digest
    raise ValueError('Invalid Wispr release signature')


def update(recipe, version, digest):
    old, = re.findall(rf'^pkgver=({VERSION})$', recipe, re.M)
    release, = re.findall(r'^pkgrel=([0-9]+)$', recipe, re.M)
    checksum, = re.findall(r"^sha256sums=\('([a-f0-9]{64})'\)$", recipe, re.M)
    if version == old and digest == checksum:
        return recipe
    if subprocess.check_output(['vercmp', version, old], text=True).strip() != '1':
        raise ValueError('Downgrade or replaced release')
    return (recipe.replace(f'pkgver={old}\n', f'pkgver={version}\n')
            .replace(f'pkgrel={release}\n', 'pkgrel=1\n').replace(checksum, digest))


def self_test():
    feed = json.loads(Path(__file__).with_name('signed-release.json').read_text())
    version, digest = verify(feed)
    recipe = f"pkgver={version}\npkgrel=2\nsha256sums=('{digest}')\n"
    assert update(recipe, version, digest) == recipe
    assert update(recipe, '2.0.0', 'a'*64) == f"pkgver=2.0.0\npkgrel=1\nsha256sums=('{ 'a'*64 }')\n"
    for reject in (lambda: verify(dict(feed, sha256='0'*64)),
                   lambda: verify(dict(feed, url='other.AppImage')),
                   lambda: update(recipe, '1.0.0', digest),
                   lambda: update(recipe, version, '0'*64)):
        try:
            reject()
        except ValueError:
            continue
        raise AssertionError('Accepted invalid release')
    print('PASS signed feed, metadata update, tampering and rollback checks')


if __name__ == '__main__':
    if sys.argv[1:] == ['--self-test']:
        self_test()
    else:
        feed = subprocess.check_output(["curl", "-fsSL", "--retry", "3", "--max-time", "60", FEED])
        version, digest = verify(json.loads(feed))
        path = Path('PKGBUILD')
        recipe = path.read_text()
        updated = update(recipe, version, digest)
        if updated != recipe:
            path.write_text(updated)
            Path('.SRCINFO').write_bytes(subprocess.check_output(['makepkg', '--printsrcinfo']))
        print(f'Verified Wispr Flow {version}', 'updated' if updated != recipe else 'already current')
