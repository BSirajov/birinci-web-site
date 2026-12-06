"""Audio verification must work without a configured synthesis service."""
import json

import generate_story_audio as generator
import verify_story_audio as verifier
import pytest


def test_read_only_configuration_does_not_require_a_voice(monkeypatch):
    for name in ("LANG", "DATA_JS", "AUDIO_DIR", "MANIFEST_JSON", "ASSIGNMENTS_JSON",
                 "DEFAULT_VOICE", "DEFAULT_DIALOGUE_VOICE", "PROSODY_VERSION", "AUDIO_CACHE_TAG"):
        monkeypatch.setattr(generator, name, getattr(generator, name))
    monkeypatch.setitem(generator.TTS_VOICES, "az", "")
    with pytest.raises(SystemExit, match="No Edge/Azure"):
        generator.configure_lang("az")
    generator.configure_lang("az", require_voice=False)
    assert generator.LANG == "az"
    assert generator.DEFAULT_VOICE == ""


def test_verifier_reports_coverage_but_rejects_broken_wiring(tmp_path, monkeypatch):
    audio = tmp_path / "audio"
    audio.mkdir()
    category = tmp_path / "az" / "categories"
    category.mkdir(parents=True)
    page = category / "example.html"
    catalog = {"categories": [{"stories": [{"stem": "example", "hasAudio": False}]}]}
    data = tmp_path / "stories-data.js"

    def write_catalog():
        data.write_text("window.STORIES=" + json.dumps(catalog) + ";", encoding="utf-8")

    write_catalog()
    monkeypatch.setattr(verifier, "ROOT", tmp_path)
    monkeypatch.setattr(verifier, "configure_lang", lambda lang, *, require_voice: None)
    monkeypatch.setattr(verifier, "story_audio_dir", lambda lang: audio)
    monkeypatch.setattr(verifier, "stories_data_path", lambda lang: data)
    monkeypatch.setattr(verifier, "load_stories_catalog", lambda lang: catalog)
    monkeypatch.setattr(verifier, "planned_jobs", lambda _: [])
    assert verifier.verify_lang("az") == []
    assert any("missing MP3" in p for p in verifier.verify_lang("az", require_complete=True))

    (audio / "example.mp3").write_bytes(b"audio" * 100)
    page.write_text('<article class="story" data-stem="example"></article>', encoding="utf-8")
    errors = verifier.verify_lang("az")
    assert any("hasAudio=false" in p for p in errors)
    assert any("missing data-audio" in p for p in errors)
    catalog["categories"][0]["stories"][0]["hasAudio"] = True
    write_catalog()
    page.write_text('<article class="story" data-stem="example" data-audio="../audio/example.mp3"></article>', encoding="utf-8")
    assert verifier.verify_lang("az", require_complete=True) == []
