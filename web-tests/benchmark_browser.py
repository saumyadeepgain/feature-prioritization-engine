"""Desktop and mobile checks for the publicly served model studies."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base=sys.argv[1] if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'web').as_uri()+'/'
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.getenv('CHROME'),args=['--no-sandbox','--disable-gpu'])
    errors=[]
    for width in [1366,390]:
        t=b.new_page(viewport={'width':width,'height':910})
        t.set_default_timeout(8500)
        t.on('pageerror',lambda e:errors.append(str(e)))
        def visit(k):
            t.goto(base+'models/'+k+'.html',timeout=70000)
            assert t.evaluate("document.documentElement.scrollWidth")<=width+2,k+' overflow'
            print('loaded',width,k,flush=True)
        visit('rag')
        assert 'Eight speakers' in t.inner_text('#answer')
        t.locator('summary').first.click()
        t.fill('#sources','Window inspection was completed on Tuesday.\\n\\nThe roof needs no repairs.'.replace('\\n','\n'))
        t.fill('#q','When was the window inspection completed?')
        t.locator('#query button').click()
        assert 'Tuesday' in t.inner_text('#answer')
        for method in ['coverage','broad','precise','lookup','tree','balanced']:
            t.select_option('#method',method)
            assert t.inner_text('#answer')
        t.fill('#q','When was the roof replaced?')
        t.locator('#query button').click()
        assert 'Abstained' in t.text_content('#outcome')
        assert 'SELECTED' not in t.inner_text('#citations')
        visit('vision')
        t.locator('#compressed').click()
        assert '59.77%' in t.inner_text('#jpegResult')
        assert not t.locator('#cleanResult').is_visible()
        t.locator('#normal').click()
        assert '75.49%' in t.inner_text('#cleanResult')
        visit('speech')
        assert '52 of 72' in t.inner_text('main')
        t.get_by_text('Inspect the six-group confusion matrix',exact=True).click()
        assert t.locator('.matrix6 tbody tr').count()==6
        t.close()
    b.close()
    assert not errors,errors
print('All paired model checks passed.')
