"""Render previews with a headless Chromium (software GL). Usage: shoot.py '<view.html query>'  or  shoot.py --app out_prefix [WxH]"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ['PLAYWRIGHT_BROWSERS_PATH'] = ROOT + '/.venv/browsers'
from playwright.sync_api import sync_playwright
B = 'http://127.0.0.1:%s' % os.environ.get('PORT', '8197')
with sync_playwright() as p:
    b = p.chromium.launch(args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'])
    if sys.argv[1] != '--app':
        pg = b.new_page()
        pg.on('pageerror', lambda e: print('ERR', e)); pg.on('console', lambda m: print('CON', m.text))
        pg.goto(f'{B}/preview-tool/view.html?{sys.argv[1]}')
        pg.wait_for_function('window.done', timeout=280000); print(pg.evaluate('window.done'))
    else:
        w, h = map(int, (sys.argv[3] if len(sys.argv) > 3 else '1280x800').split('x'))
        pg = b.new_page(viewport={'width': w, 'height': h}, reduced_motion='reduce')
        pg.on('pageerror', lambda e: print('ERR', e)); pg.on('console', lambda m: print('CON', m.type, m.text))
        pg.goto(f'{B}/app/static/index.html'); pg.wait_for_selector('#loading', state='hidden', timeout=120000); pg.wait_for_timeout(3000)
        print('flat fallback:', pg.evaluate("document.body.classList.contains('flat')"))
        for v in ['all', 'server', 'ender', 'centauri']:
            if v != 'all': pg.click(f'#tags button[data-machine={v}]', force=True); pg.wait_for_timeout(2500)
            pg.screenshot(path=f'{ROOT}/previews/{sys.argv[2]}{v}.png', timeout=120000)
            if v != 'all': pg.click('#close'); pg.wait_for_timeout(1500)
    b.close()
