"""Legal pages stay in development and stay out of the default publish tree."""
from publish_policy import show_legal_enabled
from legal_visibility import (
    DEV_MARKER_TEXT,
    hide_legal_css,
    hide_legal_html,
    hide_legal_i18n,
    hide_legal_js,
    hide_legal_robots,
    hide_legal_site_js,
    hide_legal_sitemap_xml,
)


def test_default_hides_legal(monkeypatch):
    monkeypatch.delenv("BIRINCI_SHOW_LEGAL", raising=False)
    assert show_legal_enabled() is False


def test_unreadable_flag_hides_legal(monkeypatch):
    monkeypatch.setenv("BIRINCI_SHOW_LEGAL", "maybe")
    assert show_legal_enabled() is False


def test_env_enables_legal(monkeypatch):
    monkeypatch.setenv("BIRINCI_SHOW_LEGAL", "1")
    assert show_legal_enabled() is True


def test_hide_legal_html_drops_nav_footer_and_sitemap():
    markup = """
    <div class="nav-dropdown--nested nav-dropdown--has-mega" data-nav-legal-group data-nav-branch="legal">
      <button type="button">Legal</button>
      <div class="nav-dropdown-panel"><a href="privacy-notice.html">Privacy notice</a></div>
    </div>
    <a class="sitemap-jump__chip sitemap-jump__chip--legal" href="#sitemap-legal">Legal</a>
    <section class="sitemap-section sitemap-section--legal" id="sitemap-legal">
      <a href="terms-of-use.html">Terms of use</a>
    </section>
    <nav class="footer-legal" aria-label="Legal documents and sitemap">
      <ul>
        <li><a href="feedback.html">Feedback</a></li>
        <li><a href="privacy-notice.html">Privacy notice</a></li>
        <li><a href="sitemap.html">Sitemap</a></li>
      </ul>
    </nav>
    """
    out = hide_legal_html(markup, lang="en", rel_path="en/index.html")
    assert "privacy-notice.html" not in out
    assert "terms-of-use.html" not in out
    assert "data-nav-legal-group" not in out
    assert "sitemap-section--legal" not in out
    assert "feedback.html" in out
    assert "sitemap.html" in out
    assert "Feedback and sitemap" in out


def test_hide_legal_i18n_and_sitemap():
    js = (
        'window.__BIRINCI_I18N__ = {"lang":"en","ui":{"footer_privacy":"Privacy notice",'
        '"footer_legal_nav":"Legal documents and sitemap","sitemap":{"page_description":'
        '"A map of every live Birİnci page — wisdom stories, discoveries, about, feedback, help, and legal notices — in one place.",'
        '"legal_section":"Legal"}}};\n'
    )
    out = hide_legal_i18n(js)
    assert "Privacy notice" not in out
    assert "legal notices" not in out
    xml = (
        "<urlset>\n  <url>\n    <loc>https://birinci.cloud/en/index.html</loc>\n  </url>\n"
        "  <url>\n    <loc>https://birinci.cloud/en/privacy-notice.html</loc>\n  </url>\n"
        "</urlset>\n"
    )
    stripped = hide_legal_sitemap_xml(xml)
    assert "privacy-notice.html" not in stripped
    assert "en/index.html" in stripped
    robots = hide_legal_robots("User-agent: *\nAllow: /\nSitemap: https://birinci.cloud/sitemap.xml\n")
    assert "Disallow: /en/privacy-notice.html" in robots
    assert DEV_MARKER_TEXT == "hidden in production"


def test_hide_legal_keeps_shared_site_css_and_neutralizes_site_js():
    site_css = (
        "/* Development-only note: legal items stay in locale trees, hidden in production. */\n"
        ".dev-prod-hidden { display: inline-block; }\n"
    )
    assert hide_legal_css(site_css) == site_css
    legal_css = "/* Shared intro-style hero for Feedback + Legal Information pages. */\n"
    assert "Legal Information" not in hide_legal_css(legal_css)
    js = (
        'const legalFiles = new Set(["feedback.html", "privacy-notice.html", '
        '"terms-of-use.html", "cookie-policy.html", "legal-notice.html"]);\n'
    )
    hidden = hide_legal_site_js(js)
    assert "privacy-notice.html" not in hidden
    assert "terms-of-use.html" not in hidden
    assert "cookie-policy.html" not in hidden
    assert "legal-notice.html" not in hidden
    assert "feedback.html" in hidden
    root_home = (
        '    rewriteFooterLink("privacy-notice.html", (aboutMenuItem("privacy") || {}).href, '
        '(aboutMenuItem("privacy") || {}).title);\n'
        '    rewriteFooterLink("terms-of-use.html", (aboutMenuItem("terms") || {}).href, '
        '(aboutMenuItem("terms") || {}).title);\n'
        '    rewriteFooterLink("cookie-policy.html", (aboutMenuItem("cookies") || {}).href, '
        '(aboutMenuItem("cookies") || {}).title);\n'
        '    rewriteFooterLink("legal-notice.html", (aboutMenuItem("imprint") || {}).href, '
        '(aboutMenuItem("imprint") || {}).title);\n'
        '    rewriteFooterLink("feedback.html", feedbackHref, feedbackLabel);\n'
    )
    hidden_root = hide_legal_js(root_home)
    assert "privacy-notice.html" not in hidden_root
    assert "terms-of-use.html" not in hidden_root
    assert "cookie-policy.html" not in hidden_root
    assert "legal-notice.html" not in hidden_root
    assert "feedback.html" in hidden_root
    assert 'rewriteFooterLink("#"' in hidden_root
