"""Render all 91 presets using downloaded, unmodified Dice So Nice sources.

Requires Python Playwright and Chromium. Upstream code stays outside the pack.
See docs/TECHNICAL.md for acquisition and invocation.
"""
import argparse
import functools
import http.server
import json
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--upstream', type=Path, required=True, help='DsN module source directory')
parser.add_argument('--api', type=Path, required=True, help='Released, bundled api.js')
parser.add_argument('--version', default='6.4.6')
parser.add_argument('--chromium', help='Optional system Chromium path; defaults to Playwright Chromium')
parser.add_argument('--output', type=Path, default=ROOT/'docs/dsn-integration-results.json')
args = parser.parse_args()
upstream = args.upstream.resolve()
api = args.api.resolve()
if not api.is_file() or not (upstream/'engine/DiceFactory.js').is_file():
    parser.error('Supply a real DsN source directory and released api.js')


class Handler(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, url):
        from urllib.parse import unquote, urlsplit
        name = unquote(urlsplit(url).path)
        if name == '/released-api.js':
            return str(api)
        if name.startswith('/upstream/'):
            target = (upstream/name.removeprefix('/upstream/')).resolve()
            if target.is_relative_to(upstream):
                return str(target)
            return str(ROOT/'__invalid_path__')
        return super().translate_path(url)

    def log_message(self, *unused):
        pass


handler = functools.partial(Handler, directory=str(ROOT))
server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=args.chromium, headless=True, args=[
            '--no-sandbox', '--use-gl=angle', '--use-angle=swiftshader',
            '--enable-unsafe-swiftshader', '--disable-dev-shm-usage'])
        page = browser.new_page(viewport={'width': 1100, 'height': 850}, device_scale_factor=1)
        page.set_default_timeout(180000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))

        def console(message):
            if message.type == 'error':
                errors.append(message.text)
            if message.text.startswith('ENGINE PASS'):
                print(message.text, flush=True)

        page.on('console', console)
        page.goto(f'http://127.0.0.1:{server.server_port}/previews/', wait_until='networkidle')
        page.wait_for_function('window.previewReady && window.dicePreview')
        page.evaluate('window.dicePreview.renderer.setAnimationLoop(null); window.dicePreview.manualTime=true')
        result = page.evaluate('''async version => {
          const {verifyUpstream}=await import('/tests/upstream-integration.js');
          return await verifyUpstream('/upstream','/released-api.js',window.dicePreview,version);
        }''', args.version)
        result['browserErrors'] = errors
        if errors:
            raise RuntimeError('\n'.join(errors))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({key: value for key, value in result.items() if key != 'presets'}, indent=2), flush=True)
        page.screenshot(path=str(args.output.with_suffix('.png')))
        browser.close()
finally:
    server.shutdown()
