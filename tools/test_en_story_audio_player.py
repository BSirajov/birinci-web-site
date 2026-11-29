# -*- coding: utf-8 -*-
"""Playwright: EN Wisdom Audio button — MP3 play/pause/resume/restart/stop/switch.

Uses a generated WAV response at test MP3 URLs; production recordings and
installed system speech voices are not required. Browser playback stays real.
"""
from __future__ import annotations

import threading
import io
import wave
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATEGORY = "en/categories/iman-ve-meneviyyat.html"
STEM_A = "honestly-earned-morsel"
STEM_B = "adversity-and-blessing"


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, fmt, *args):  # noqa: A003
        return


def _start_server() -> tuple[ThreadingHTTPServer, str]:
    handler = partial(_QuietHandler, directory=str(ROOT))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address[:2]
    return server, f"http://{host}:{port}"


def main() -> None:
    from playwright.sync_api import sync_playwright

    server, origin = _start_server()
    url = f"{origin}/{CATEGORY}"
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            # Deterministic three-second PCM fixture, served only by Playwright.
            payload = io.BytesIO()
            with wave.open(payload, "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(16000)
                wav.writeframes(b"\0\0" * 16000 * 3)
            page.route("**/__qa_audio_*.mp3", lambda route: route.fulfill(
                status=200, content_type="audio/wav", body=payload.getvalue()))
            page.route("**/__missing-en-test__.mp3", lambda route: route.fulfill(status=404))
            page.add_init_script(
                """
                (() => {
                  window.__birinciTtsSpeakCount = 0;
                  const voice = {name:'QA English',lang:'en-US',localService:true};
                  Object.defineProperty(window, 'SpeechSynthesisUtterance', {
                    configurable:true, value:class {constructor(text){this.text=text;}}
                  });
                  Object.defineProperty(window, 'speechSynthesis', {
                    configurable:true, value:{
                      speaking:false,paused:false,
                      getVoices:()=>[voice],addEventListener:()=>{},
                      cancel(){this.speaking=false;},
                      speak(u){window.__birinciTtsSpeakCount++;this.speaking=true;
                        window.__qaLastUtterance=u;u.onstart?.();}
                    }
                  });
                })();
                """
            )
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_selector(f"article.story#{STEM_A} [data-tts-mode='listen']")
            page.evaluate("""([a,b]) => {
              for (const stem of [a,b]) document.getElementById(stem).setAttribute(
                'data-audio', '/__qa_audio_'+stem+'.mp3');
            }""", [STEM_A, STEM_B])

            def listen(stem: str):
                return page.locator(f"article.story#{stem} [data-tts-mode='listen']")

            def stop(stem: str):
                return page.locator(f"article.story#{stem} [data-tts-mode='stop']")

            def audio_state():
                return page.evaluate(
                    """() => {
                      const el = document.querySelector("[data-audio-el]");
                      const count = window.__birinciTtsSpeakCount || 0;
                      if (!el) return { hasEl: false, tts: count };
                      return {
                        hasEl: true,
                        src: el.currentSrc || el.src || "",
                        paused: el.paused,
                        ended: el.ended,
                        time: el.currentTime || 0,
                        tts: count,
                      };
                    }"""
                )

            listen(STEM_A).click()
            page.wait_for_function(
                """() => {
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && el.src && !el.paused);
                }""",
                timeout=15000,
            )
            playing = audio_state()
            assert STEM_A in playing["src"], playing
            assert playing["tts"] == 0, playing

            page.locator("[data-audio-play]").click()
            page.wait_for_function(
                """() => {
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && el.src && el.paused && !el.ended);
                }""",
                timeout=8000,
            )
            paused = audio_state()
            assert paused["tts"] == 0, paused

            page.locator("[data-audio-play]").click()
            page.wait_for_function(
                """() => {
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && !el.paused);
                }""",
                timeout=8000,
            )
            resumed = audio_state()
            assert resumed["tts"] == 0, resumed

            # Natural completion avoids relying on preview-server range support.
            page.wait_for_function(
                """() => {
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && el.ended);
                }""",
                timeout=15000,
            )
            listen(STEM_A).click()
            page.wait_for_function(
                """() => {
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && !el.paused && el.currentTime < 2);
                }""",
                timeout=8000,
            )
            restarted = audio_state()
            assert restarted["tts"] == 0, restarted

            listen(STEM_B).click()
            page.wait_for_function(
                f"""() => {{
                  const el = document.querySelector("[data-audio-el]");
                  return !!(el && el.currentSrc.includes("{STEM_B}") && !el.paused && el.readyState >= 2);
                }}""",
                timeout=15000,
            )
            switched = audio_state()
            assert STEM_B in switched["src"], switched
            assert switched["tts"] == 0, switched

            stop(STEM_B).click()
            page.wait_for_function(
                """() => {
                  const shell = document.querySelector(".audio-player");
                  const el = document.querySelector("[data-audio-el]");
                  const hidden = !shell || shell.hidden || shell.hasAttribute("hidden");
                  return hidden && (!el || !el.src || el.paused);
                }""",
                timeout=8000,
            )
            stopped = audio_state()
            assert stopped["tts"] == 0, stopped

            # Missing MP3 → browser TTS only.
            page.evaluate(
                f"""() => {{
                  const story = document.getElementById("{STEM_A}");
                  if (story) story.setAttribute("data-audio", "wisdom-stories/audio/__missing-en-test__.mp3");
                }}"""
            )
            listen(STEM_A).click()
            page.wait_for_function(
                "() => (window.__birinciTtsSpeakCount || 0) > 0",
                timeout=12000,
            )
            fallback = audio_state()
            assert fallback["tts"] >= 1, fallback
            assert page.evaluate("window.__qaLastUtterance.lang") == "en-US"

            # Explicitly unavailable speech API must show readable feedback.
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector(f"article.story#{STEM_A} [data-tts-mode='listen']")
            page.evaluate("""() => {
              Object.defineProperty(window,'speechSynthesis',{configurable:true,value:null});
            }""")
            listen(STEM_A).focus()
            page.keyboard.press("Enter")
            page.wait_for_function("""stem => {
              const note=document.querySelector(`article.story#${stem} [data-story-tts-note]`);
              return note && !note.hidden && getComputedStyle(note).display !== 'none'
                && note.textContent.trim().length > 0;
            }""", arg=STEM_A)
            assert page.evaluate("window.__birinciTtsSpeakCount") == 0

            for width in (390, 1280):
                for scheme in ("light", "dark"):
                    context = browser.new_context(
                        viewport={"width": width, "height": 900}, color_scheme=scheme)
                    context.add_init_script("""Object.defineProperty(window,'speechSynthesis',{
                      configurable:true,value:null});""")
                    sample = context.new_page()
                    for lang in ("az", "en", "ru", "ky", "de"):
                        sample.goto(f"{origin}/{lang}/index.html?view=list", wait_until="domcontentloaded")
                        button = sample.locator('article.story:visible [data-tts-mode="listen"]').first
                        button.wait_for()
                        button.evaluate('(b)=>b.closest("article").removeAttribute("data-audio")')
                        button.focus()
                        sample.keyboard.press("Enter")
                        sample.locator('article.story [data-story-tts-note]:visible').first.wait_for()
                        assert sample.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')
                    context.close()

            browser.close()
            print("OK: fixture playback/pause/resume/restart/stop/switch; missing-file TTS; unavailable-API feedback; 20 locale/viewport/theme feedback checks")
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
