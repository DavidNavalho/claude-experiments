#!/usr/bin/env python3
"""
Sakura Flowering Meter - Feasibility Probe
Run this locally to check if we can extract images from n-kishou.com
"""

import urllib.request
import re
import json
from html.parser import HTMLParser

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/120.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,"
              "image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
}

URLS = {
    "main_en": "https://n-kishou.com/corp/news-contents/sakura/?lang=en",
    "detail_jp": "https://s.n-kishou.co.jp/w/sp/sakura/sakura_yosou?f=cn_tn260305&fla=1",
    "sakura_navi": "https://sakuranavi.n-kishou.co.jp/en/",
}


class ImageExtractor(HTMLParser):
    """Extract all image sources and their attributes from HTML."""

    def __init__(self):
        super().__init__()
        self.images = []
        self.scripts = []
        self.in_script = False
        self.current_script = ""

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "img":
            self.images.append(attrs_dict)
        if tag == "script":
            self.in_script = True
            self.current_script = ""

    def handle_endtag(self, tag):
        if tag == "script" and self.in_script:
            self.in_script = False
            self.scripts.append(self.current_script)

    def handle_data(self, data):
        if self.in_script:
            self.current_script += data


def fetch_page(url, label):
    """Fetch a URL and return status + content."""
    print(f"\n{'='*60}")
    print(f"Probing: {label}")
    print(f"URL: {url}")
    print(f"{'='*60}")

    req = urllib.request.Request(url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            status = resp.status
            content_type = resp.headers.get("Content-Type", "")
            body = resp.read()
            encoding = "utf-8"
            if "charset=" in content_type:
                encoding = content_type.split("charset=")[-1].strip()
            html = body.decode(encoding, errors="replace")
            print(f"  Status: {status}")
            print(f"  Content-Type: {content_type}")
            print(f"  Body length: {len(html)} chars")
            return html
    except urllib.error.HTTPError as e:
        print(f"  HTTP Error: {e.code} {e.reason}")
        return None
    except Exception as e:
        print(f"  Error: {e}")
        return None


def analyze_images(html, base_url):
    """Find all images in the HTML."""
    parser = ImageExtractor()
    parser.feed(html)

    print(f"\n  Found {len(parser.images)} <img> tags:")
    for i, img in enumerate(parser.images):
        src = img.get("src", img.get("data-src", "N/A"))
        alt = img.get("alt", "")
        width = img.get("width", "?")
        height = img.get("height", "?")
        print(f"    [{i+1}] src={src}")
        if alt:
            print(f"         alt=\"{alt}\"")
        print(f"         size={width}x{height}")

    # Look for image URLs in inline styles / CSS backgrounds
    bg_images = re.findall(r'url\(["\']?([^"\')\s]+\.(png|jpg|jpeg|gif|svg|webp))["\']?\)', html, re.I)
    if bg_images:
        print(f"\n  Found {len(bg_images)} CSS background images:")
        for url, _ in bg_images:
            print(f"    - {url}")

    # Look for image URLs in JavaScript
    js_images = set()
    for script in parser.scripts:
        found = re.findall(r'["\']([^"\']*\.(png|jpg|jpeg|gif|svg|webp))["\']', script, re.I)
        for url, _ in found:
            js_images.add(url)
    if js_images:
        print(f"\n  Found {len(js_images)} image URLs in <script> tags:")
        for url in sorted(js_images):
            print(f"    - {url}")

    # Look for JSON data or API endpoints in scripts
    print(f"\n  Scanning {len(parser.scripts)} <script> blocks for data/APIs...")
    for i, script in enumerate(parser.scripts):
        if any(kw in script.lower() for kw in ["sakura", "flower", "bloom", "meter", "forecast", "kaika"]):
            preview = script.strip()[:200]
            print(f"    [Script {i+1}] Contains sakura-related keyword:")
            print(f"      {preview}...")

        # Look for fetch/XHR/API calls
        api_patterns = re.findall(r'(?:fetch|XMLHttpRequest|axios|\.get|\.post|\.ajax)\s*\(\s*["\']([^"\']+)["\']', script)
        if api_patterns:
            print(f"    [Script {i+1}] API calls found:")
            for api in api_patterns:
                print(f"      -> {api}")

    return parser.images


def test_image_fetch(img_url):
    """Try to fetch an image directly."""
    print(f"\n  Testing direct image fetch: {img_url}")
    req = urllib.request.Request(img_url, headers=HEADERS)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            content_type = resp.headers.get("Content-Type", "")
            content_length = resp.headers.get("Content-Length", "unknown")
            print(f"    Status: {resp.status}")
            print(f"    Content-Type: {content_type}")
            print(f"    Content-Length: {content_length}")
            print(f"    -> SUCCESS: Image is directly fetchable!")
            return True
    except urllib.error.HTTPError as e:
        print(f"    HTTP Error: {e.code} - Image NOT directly fetchable")
        return False
    except Exception as e:
        print(f"    Error: {e}")
        return False


def main():
    print("Sakura Flowering Meter - Feasibility Probe")
    print("=" * 60)

    results = {}

    for label, url in URLS.items():
        html = fetch_page(url, label)
        if html:
            images = analyze_images(html, url)
            results[label] = {"fetchable": True, "images": images, "html_length": len(html)}

            # Try fetching the first few sakura-related images
            for img in images[:5]:
                src = img.get("src", img.get("data-src", ""))
                if src and ("sakura" in src.lower() or "flower" in src.lower()
                           or "meter" in src.lower() or "map" in src.lower()
                           or "forecast" in src.lower()):
                    if src.startswith("/"):
                        from urllib.parse import urljoin
                        src = urljoin(url, src)
                    if src.startswith("http"):
                        test_image_fetch(src)
        else:
            results[label] = {"fetchable": False}

    # Summary
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    for label, result in results.items():
        status = "ACCESSIBLE" if result["fetchable"] else "BLOCKED"
        print(f"  {label}: {status}")
        if result["fetchable"]:
            print(f"    HTML size: {result['html_length']} chars")
            print(f"    Images found: {len(result['images'])}")

    print("\nDone! Review the output above to assess feasibility.")


if __name__ == "__main__":
    main()
