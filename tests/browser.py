import functools, http.server, os, threading
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
root = Path(__file__).resolve().parents[1]
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
host=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=str(root/'docs')))
threading.Thread(target=host.serve_forever,daemon=True).start()
shots=os.environ.get('MINIDB_SCREENSHOTS')
with sync_playwright() as p:
    browser=p.chromium.launch(channel=os.environ.get('MINIDB_BROWSER') or None)
    for w,h in [(1440,900),(390,844),(320,700)]:
        page=browser.new_page(viewport={'width':w,'height':h},is_mobile=w<500,has_touch=w<500,reduced_motion='reduce')
        errors=[]; page.on('pageerror',lambda err: errors.append(str(err)))
        response=page.goto(os.environ.get('MINIDB_BASE_URL') or f'http://127.0.0.1:{host.server_port}/')
        assert response and response.ok
        expect(page.get_by_role('heading',name='The Record Room.')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth === innerWidth')
        assert page.locator('#step').bounding_box()['y']+44 < h
        if w>=500:
            page.get_by_role('button',name='Next step').focus();page.keyboard.press('Enter')
        else:
            page.get_by_role('button',name='Next step').tap()
        expect(page.locator('#index-log')).to_contain_text('Probe next.')
        expect(page.locator('#scan-count')).to_have_text('1 record read')
        page.get_by_role('button',name='Show result').click()
        expect(page.locator('#status')).to_contain_text('1 indexed vs 5 sequential record reads')
        expect(page.locator('#fields')).to_contain_text('01 00 01 00')
        expect(page.locator('#fields')).to_contain_text('63 65 64 61 72')
        if shots:
            page.screenshot(path=str(Path(shots)/f'minidb-{w}.png'),full_page=True)
        page.get_by_role('combobox',name='Fixture key').select_option('98305')
        page.get_by_role('button',name='Show result').click()
        expect(page.locator('#status')).to_contain_text('0 indexed vs 6 sequential record reads')
        expect(page.locator('#index-log')).to_contain_text('Empty slot')
        page.get_by_role('button',name='Reset trace').click()
        expect(page.locator('#index-log')).to_contain_text('No steps run yet')
        page.get_by_role('combobox',name='Inspect record').select_option('42')
        expect(page.locator('#fields')).to_contain_text('2A 00 00 00')
        assert not errors, errors
        page.close(); print(f'PASS {w}x{h}: collision, trace, missing, reset, byte encoding and layout')
    browser.close()
