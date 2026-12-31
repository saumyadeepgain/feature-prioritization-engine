"""Browser checks. Run from the release root with CHROME=/absolute/path/to/chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,tempfile
root=Path(__file__).resolve().parents[2]/'web'/'architecture'
screens=Path(os.getenv('SCREENS',tempfile.mkdtemp()))
def change(p,id,v):
    p.locator('#'+id).evaluate('(el,v)=>{el.value=v;el.dispatchEvent(new Event("input"))}',v)
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROME'),args=['--no-sandbox','--disable-gpu'])
    p=browser.new_page(reduced_motion='reduce',viewport={'width':1320,'height':890})
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('requestfailed',lambda r:errors.append(r.url))
    for width in (1320,390,320,768):
        p.set_viewport_size(dict(width=width,height=890))
        for path in sorted(root.glob('*.html')):
            k=path.stem
            p.goto(path.as_uri(),wait_until='load')
            bound=p.evaluate('document.documentElement.scrollWidth')
            if bound>width:errors.append((width,k,bound))
            assert p.evaluate('[...document.images].every(i=>!i.getAttribute("src")||i.loading==="lazy"||i.naturalWidth>0)')
            if width in [390,1320]:p.screenshot(path=str(screens/(k+str(width)+'.png')),full_page=(width==390))
            if k=='index':
                p.locator('[data-img="forest"]').focus()
                assert 'forest.webp' in p.locator('#preview img').get_attribute('src')
            if k in ['urban','school','forest','steel']:
                p.locator('[data-zoom]').first.click()
                assert p.locator('dialog').is_visible()
                p.keyboard.press('Escape')
                assert not p.locator('dialog').is_visible()
            if k=='urban':
                p.locator('#routes button').nth(2).click()
                assert p.locator('.dim').count()==2
                change(p,'far',3)
                assert '636,000' in p.locator('#area').inner_text()
            if k=='steel':
                change(p,'wave',0)
                assert p.locator('#holes circle').count()==420
                assert '41.5%' in p.locator('#openarea').inner_text()
            if k=='school':
                p.locator('#seasons button').nth(1).click()
                assert p.locator('#wet').is_visible() and not p.locator('#dry').is_visible()
            if k=='forest':
                change(p,'compare',10)
                assert '10%' in p.locator('#compareout').inner_text()
            if k=='occupancy':
                assert '65.8%' in p.locator('#reading').inner_text()
                p.locator('#day button').nth(1).click()
                assert '27.1%' in p.locator('#reading').inner_text()
                change(p,'hour',0)
                assert '00:00' in p.locator('#hourout').inner_text()
            print(k,width,bound,flush=True)
    print('Errors',errors)
    assert not errors
    browser.close()
