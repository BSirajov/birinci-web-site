"""Staging overlay checks and isolated PHP transport tests; never sends email."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

import pytest

from prepare_staging_smtp_patch import ROOT, add_staging_smtp
import prepare_staging_smtp_patch as builder

PHP = os.environ.get('PHP_BIN') or shutil.which('php')


def test_overlay_preserves_validation_and_mime():
    source = (ROOT / 'tools/mail_feedback.php').read_text(encoding='utf-8')
    result = add_staging_smtp(source)
    assert result == source
    assert result.count('function feedback_smtp_send(') == 1
    assert '$ok = feedback_smtp_send(' in result
    assert '@mail(' not in result
    assert "CURLOPT_SSL_VERIFYPEER => true" in result
    assert "CURLOPT_SSL_VERIFYHOST => 2" in result
    assert "dirname(__DIR__, 2) . '/private-feedback/smtp-password.txt'" in result


def test_production_handlers_use_smtp_without_staging_settings():
    source = (ROOT / 'tools/mail_feedback.php').read_text(encoding='utf-8')
    helper = (ROOT / 'tools/feedback_smtp_transport.php').read_text(encoding='utf-8')
    assert helper.split('namespace Birinci\\Feedback;\n', 1)[1].strip() in source
    assert "['https://birinci.cloud', 'https://www.birinci.cloud']" in source
    assert 'https://staging.birinci.cloud' not in source
    assert "'AuthUserFile'" not in source
    for lang in ('az', 'de', 'en', 'ky', 'ru'):
        assert (ROOT / lang / 'mail-feedback.php').read_text(encoding='utf-8') == source


def test_update_zip_contains_only_verified_handlers(tmp_path, monkeypatch):
    (tmp_path / 'tools').mkdir()
    (tmp_path / 'releases').mkdir()
    shutil.copyfile(ROOT / 'tools/feedback_smtp_transport.php', tmp_path / 'tools/feedback_smtp_transport.php')
    text = (ROOT / 'tools/mail_feedback.php').read_text(encoding='utf-8').replace(
        "['https://birinci.cloud', 'https://www.birinci.cloud']", "['https://staging.birinci.cloud']")
    with zipfile.ZipFile(tmp_path / 'releases/staging-birinci-20261130.zip', 'w') as base:
        for lang in ('az', 'de', 'en', 'ky', 'ru'):
            base.writestr(f'{lang}/mail-feedback.php', text)
    monkeypatch.setattr(builder, 'ROOT', tmp_path)
    builder.main()
    manifest = json.loads((tmp_path / 'releases/staging-smtp-update-20261130.json').read_text())
    with zipfile.ZipFile(tmp_path / 'releases/staging-smtp-update-20261130.zip') as patch:
        assert set(patch.namelist()) == {f'{lang}/mail-feedback.php' for lang in ('az', 'de', 'en', 'ky', 'ru')}
        for name in patch.namelist():
            data = patch.read(name)
            assert hashlib.sha256(data).hexdigest() == manifest['files'][name]['sha256']
            assert b"['https://staging.birinci.cloud']" in data
            assert b"$from = 'info@birinci.cloud';" in data
            assert b'@mail(' not in data


@pytest.mark.skipif(not PHP, reason='PHP runtime required for intercepted SMTP tests')
@pytest.mark.parametrize('scenario', ['success', 'reject', 'missing', 'invalid-password', 'unsupported'])
def test_transport_without_network(tmp_path, scenario):
    probe = subprocess.run([PHP, '-r', 'exit(extension_loaded("curl") ? 0 : 1);'], capture_output=True)
    if probe.returncode:
        pytest.skip('PHP cURL extension required')
    home = tmp_path / 'domain'
    handler = home / 'public_html' / 'az' / 'transport.php'
    handler.parent.mkdir(parents=True)
    shutil.copyfile(ROOT / 'tools/feedback_smtp_transport.php', handler)
    private = home / 'private-feedback'
    private.mkdir()
    if scenario != 'missing':
        (private / 'smtp-password.txt').write_text(
            'bad\npassword' if scenario == 'invalid-password' else 'unit-test-only\n', encoding='utf-8')
    script = tmp_path / 'test.php'
    script.write_text('''<?php
namespace Birinci\\Feedback;
$scenario = ''' + json.dumps(scenario) + ''';
$calls = 0; $options = [];
function curl_version(){global $scenario;return ['protocols'=>$scenario==='unsupported'?[]:['smtps']];}
function curl_init($url){if($url!=='smtps://smtp.hostinger.com:465')throw new \\Exception('host');return new \\stdClass();}
function curl_setopt_array($handle,$values){global $options;$options=$values;return true;}
function curl_exec($handle){global $calls;$calls++;return '';}
function curl_getinfo($handle,$key){global $scenario;return $scenario==='reject'?535:250;}
function curl_errno($handle){return 0;}
function curl_close($handle){}
require ''' + json.dumps(str(handler).replace('\\', '/')) + ''';
$result=feedback_smtp_send('info@birinci.cloud','Test subject','Body',
    "From: <info@birinci.cloud>\\r\\nReply-To: visitor@example.org\\r\\nMIME-Version: 1.0\\r\\nContent-Type: text/plain; charset=UTF-8");
if($scenario==='success'){
    if(!$result || $calls!==1 || $options[CURLOPT_PASSWORD]!=='unit-test-only' ||
       $options[CURLOPT_USERNAME]!=='info@birinci.cloud' ||
       $options[CURLOPT_MAIL_FROM]!=='<info@birinci.cloud>' ||
       $options[CURLOPT_MAIL_RCPT]!==['<info@birinci.cloud>'] ||
       $options[CURLOPT_SSL_VERIFYPEER]!==true || $options[CURLOPT_SSL_VERIFYHOST]!==2) exit(2);
}else{if($result)exit(3);if($scenario!=='reject' && $calls!==0)exit(4);}
echo "OK";
''', encoding='utf-8')
    checked = subprocess.run([PHP, str(script)], capture_output=True, text=True, timeout=10)
    assert checked.returncode == 0, checked.stderr
    assert checked.stdout == 'OK'
