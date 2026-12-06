"""Build a small staging-only feedback update. Never packages credentials."""
import hashlib
import json
from pathlib import Path
import zipfile

from runtime_bundle import allowed

ROOT = Path(__file__).resolve().parents[1]
LANGS = ('az', 'de', 'en', 'ky', 'ru')
NAMESPACE = '<?php\nnamespace Birinci\\Feedback;\n'
SEND = "$ok = @mail($to, '=?UTF-8?B?' . base64_encode($mailSubject) . '?=', $payload, implode(\"\\r\\n\", $headers));"


def add_staging_smtp(text):
    text = text.replace('\r\n', '\n')
    assert text.startswith(NAMESPACE)
    if 'function feedback_smtp_send(' in text:
        assert '$ok = feedback_smtp_send(' in text and '@mail(' not in text
        return text
    assert text.count(SEND) == 1
    assert text.count("$from = 'noreply@birinci.cloud';") == 1
    helper = (ROOT / 'tools/feedback_smtp_transport.php').read_text(encoding='utf-8')
    assert helper.startswith(NAMESPACE)
    text = text.replace(NAMESPACE, NAMESPACE + '\n' + helper[len(NAMESPACE):] + '\n', 1)
    text = text.replace("$from = 'noreply@birinci.cloud';", "$from = 'info@birinci.cloud';", 1)
    return text.replace(SEND, SEND.replace('@mail(', 'feedback_smtp_send('), 1)


def main():
    dest = ROOT / 'releases/staging-smtp-update-20261130.zip'
    files = {}
    with zipfile.ZipFile(ROOT / 'releases/staging-birinci-20261130.zip') as old, \
         zipfile.ZipFile(dest, 'w', compression=zipfile.ZIP_DEFLATED) as patch:
        for lang in LANGS:
            name = f'{lang}/mail-feedback.php'
            text = add_staging_smtp(old.read(name).decode('utf-8'))
            assert "['https://staging.birinci.cloud']" in text
            assert '@mail(' not in text
            assert allowed(name, 'online')
            data = text.encode('utf-8')
            patch.writestr(name, data)
            files[name] = {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}
    with zipfile.ZipFile(dest) as patch:
        assert set(patch.namelist()) == set(files)
        for name, meta in files.items():
            assert hashlib.sha256(patch.read(name)).hexdigest() == meta['sha256']
    dest.with_suffix('.json').write_text(json.dumps({
        'stagingOnly': True, 'host': 'smtp.hostinger.com', 'port': 465,
        'username': 'info@birinci.cloud', 'files': files,
        'credentialIncluded': False, 'uploaded': False,
        'liveSmtpVerified': False,
    }, indent=2), encoding='utf-8')
    print(f'Validated {len(files)} runtime handlers; {dest.stat().st_size} bytes: {dest}')


if __name__ == '__main__':
    main()
