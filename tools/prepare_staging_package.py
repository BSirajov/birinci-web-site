"""Prepare a runtime-only staging ZIP from an already validated online bundle.

Hostinger's existing .htpasswd stays on the server. Never install this package
on the production site: it carries a staging-only origin and authentication path.
"""
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

from runtime_bundle import allowed, SECRET

ROOT = Path(__file__).resolve().parents[1]
AUTH = '''# DO NOT REMOVE THIS LINE AND THE LINES BELOW PWPROTECTID:1U29FzmzV9
AuthType Basic
AuthName "Restricted Access"
AuthUserFile /home/u259564502/domains/staging.birinci.cloud/public_html/.htpasswd
Require valid-user
# DO NOT REMOVE THIS LINE AND THE LINES ABOVE 1U29FzmzV9:PWPROTECTID
'''
SOURCE = ROOT / 'releases/online-candidate-20261130.tar'
OUTPUT = ROOT / 'releases/staging-birinci-20261130.zip'


def overlay(name, data):
    if name == '.htaccess':
        return (AUTH + '\n' + data.decode('utf-8') + '''
# Staging only: prevent indexing and web access to authentication files.
<IfModule mod_headers.c>
  Header always set X-Robots-Tag "noindex, nofollow, noarchive"
</IfModule>
<FilesMatch "^\\.ht">
  Require all denied
</FilesMatch>
''').encode('utf-8')
    if name == 'robots.txt':
        return b'User-agent: *\nDisallow: /\n'
    if name.endswith('/mail-feedback.php'):
        from prepare_staging_smtp_patch import add_staging_smtp
        old = b"['https://birinci.cloud', 'https://www.birinci.cloud']"
        assert data.count(old) == 1, f'Unexpected origin guard: {name}'
        text = data.replace(old, b"['https://staging.birinci.cloud']").decode('utf-8')
        return add_staging_smtp(text).encode('utf-8')
    return data


def main():
    files = {}; changed = []
    with tarfile.open(SOURCE, 'r|') as source, zipfile.ZipFile(
        OUTPUT, 'w', compression=zipfile.ZIP_STORED, allowZip64=True
    ) as target:
        members = iter(source)
        first = next(members)
        assert first.name == 'release-manifest.json'
        manifest = json.load(source.extractfile(first))
        for member in members:
            name = member.name
            assert member.isfile() and name not in files and allowed(name, 'online'), name
            data = source.extractfile(member).read()
            original = manifest['files'][name]
            assert len(data) == original['bytes']
            assert hashlib.sha256(data).hexdigest() == original['sha256'], name
            updated = overlay(name, data)
            if updated != data:
                changed.append(name)
            if Path(name).suffix in {'.html', '.css', '.js', '.json', '.php', '.txt'}:
                assert not SECRET.search(updated), f'Credential signature: {name}'
            target.writestr(name, updated)
            files[name] = {'bytes': len(updated), 'sha256': hashlib.sha256(updated).hexdigest()}
    assert set(files) == set(manifest['files'])
    assert set(changed) == {'.htaccess', 'robots.txt'} | {
        f'{lang}/mail-feedback.php' for lang in ('az', 'en', 'ru', 'ky', 'de')}
    # Independently verify the completed ZIP, including every member's hash.
    with zipfile.ZipFile(OUTPUT) as bundle:
        assert len(bundle.namelist()) == len(files)
        assert set(bundle.namelist()) == set(files)
        for item in bundle.infolist():
            with bundle.open(item) as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
            assert actual == files[item.filename]['sha256'], item.filename
            assert item.file_size == files[item.filename]['bytes']
        htaccess = bundle.read('.htaccess').decode('utf-8')
        assert AUTH in htaccess and 'Require valid-user' in htaccess
        assert 'X-Robots-Tag' in htaccess and '.htpasswd' not in bundle.namelist()
    evidence = {'baseRevision': manifest['revision'], 'baseEdition': 'online',
                'target': 'https://staging.birinci.cloud', 'files': files,
                'overlays': changed, 'serverPreservedFiles': ['.htpasswd'],
                'zipBytes': OUTPUT.stat().st_size, 'hashesVerified': True,
                'uploaded': False, 'liveChecksComplete': False}
    OUTPUT.with_suffix('.json').write_text(json.dumps(evidence, indent=2), encoding='utf-8')
    print(json.dumps({k:v for k,v in evidence.items() if k != 'files'}, indent=2))
    print(f'Validated {len(files)} runtime files: {OUTPUT}')


if __name__ == '__main__':
    main()
