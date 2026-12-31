"""Run python verify_cases.py with Playwright and Chromium for local checks."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, json, sys, shutil, zipfile, math
from openpyxl import load_workbook

here=Path(__file__).resolve().parent
web=here.parents[1]/'web/cases'
assets=web/'assets'
chromium=os.environ.get('CHROMIUM') or str(here.parents[2]/'launch/chromium')
chromium=chromium if Path(chromium).is_file() else shutil.which('chromium')

def payload(name):
    return json.loads((assets/(name+'.js')).read_text().partition('=')[2].strip().removesuffix(';'))
def verify_data():
    data=payload('retail')
    totals=[]
    for cube in data['tables']:
        assert min(row[-7] for row in cube)>=10
        assert min(row[-7]-row[-6] for row in cube)>0
        totals.append([round(sum(row[i] for row in cube),2) for i in range(-7,0)])
    assert totals[0]==totals[1] and totals[0][:2]==[3000,1486]
    assert [data['customers'],data['products']]==[3000,870]
    print('DataVerse totals',totals[0])
    d=payload('forecasts')
    assert (len(d['stages']),len(d['rubric']))==(8,13)
    for stage in d['stages']:
        assert len(stage['actual'])==20 and len(stage['forecast'])==4
        assert len(stage['last'])==26
        for j in [0,1]:
            weights=[r[j+3] for r in d['rubric']]
            actual=sum(w*sum(stage['last'][2*i:2*i+2]) for i,w in enumerate(weights))/2/sum(weights)
            assert abs(actual-stage['actual'][-1][j])<.00501
    with zipfile.ZipFile(assets/'Opensoft-model.zip') as z:
        assert z.read('opensoft.py')==(here/'opensoft.py').read_bytes()
    w=load_workbook(assets/'Bihar-2030.xlsx',data_only=True)
    s=w['Scenario']
    for i in range(6):
        assert math.isclose(s[f'B{9+i}'].value,2000*1.28**i*(1+.2*i/5))
        assert math.isclose(s[f'D{9+i}'].value,2000*1.08**i)
    assert w['Sensitivity']['E9'].value==s['B14'].value
    assert len(s.data_validations.dataValidation)==4
    print('Bihar workbook',s['B14'].value,s['E16'].value,s['E18'].value)

def test(p,k):
    loc=p.locator
    def button(sel): loc(sel).click()
    def setval(selector,v):
        loc(selector).evaluate('(el,v)=>{el.value=v;el.dispatchEvent(new Event("input"))}',v)
    def act(name): button('[data-act="'+name+'"]')
    if k!='caresignal' and loc('#panel-toggle').is_visible():
        assert not loc('.aside').is_visible()
        button('#panel-toggle')
        assert loc('.aside').is_visible()
    if k=='bihar':
        assert '8,246' in loc('#stats').inner_text()
        button('#choices button:last-child')
        assert p.input_value('#growth')=='38'
        setval('#growth',5)
        setval('#budget',5000)
        setval('#uplift',0)
        assert '2,553' in loc('#stats').inner_text()
        button('#choices button:nth-child(2)')
        assert len(loc('#years tr').all())==7
        assert '8,246' in loc('#stats').inner_text()
    if k=='opensoft':
        loc('#stage').select_option('6')
        loc('#duration').select_option('20')
        button('#measure button:last-child')
        assert 'Resilience' in loc('#chart-name').inner_text()
        assert loc('#monthly tr').count()==21
        assert loc('#rubric tr').count()==14
        button('#reset')
        assert p.input_value('#stage')=='0' and 'Empathy' in loc('#chart-name').inner_text()
    if k=='dataverse':
        assert '1,514' in loc('#stats').inner_text()
        for i in ['1','0']:
            button('#slice button:nth-child('+str(int(i)+1)+')')
            for j in range(3+int(i)):
                loc('#group').select_option(str(j))
                for sel in loc('#filters select').all(): sel.select_option(index=1)
                for m in [4,5,3,2,1,0]:
                    loc('#metric').select_option(index=m)
                    text=loc('#bars').inner_text()
                    assert text and 'NaN' not in text and 'Infinity' not in text
                assert loc('#stats b').first.inner_text()!='3,000'
                button('#reset')
                assert loc('#stats b').first.inner_text()=='3,000'
    if k=='caresignal':
        if loc('#mobile-case').is_visible():
            loc('#mobile-case').select_option('2')
        else: button('#cases button:nth-child(3)')
        button('#role button:last-child')
        assert loc('[data-act=ask]').count()==0 and 'Verification needed' in loc('#work').inner_text()
        act('nurse');act('verify');act('handoff');act('timeout')
        assert 'Assigned nurse' in loc('.facts').inner_text()
        act('handoff');act('accept')
        assert 'Support nurse' in loc('.facts').inner_text()
        button('#role button:last-child');act('ask');act('nurse')
        assert loc('[data-act=close]').count()==0
        act('answer');act('close');act('member');act('ask');act('nurse')
        assert 'Callback requested' in loc('#work').inner_text()
        button('#restart')
        assert '5 open cases' in loc('#queueHeading').inner_text()
        setval('#mins',0)
        assert loc('#capacity').inner_text().startswith('0.0')
        return
    with p.expect_download(timeout=5000) as dl:
        button('#download' if k=='opensoft' else '#csv')
    assert dl.value.path().stat().st_size>60

def run():
    verify_data()
    errors=[]
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=chromium,headless=True,args=['--no-sandbox','--disable-gpu'])
        page=browser.new_page()
        page.set_default_timeout(4500)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        for k in ['bihar','opensoft','dataverse','caresignal']:
            for width in [1366,940,768,390,320]:
                page.set_viewport_size({'width':width,'height':900})
                page.goto((web/(k+'.html')).as_uri(),wait_until='load')
                page.wait_for_timeout(90)
                overflow=page.evaluate('document.documentElement.scrollWidth-window.innerWidth')
                if overflow>1: errors.append(f'{k} {width} overflow {overflow}')
                if '--shots' in sys.argv and width in (1366,390):
                    page.screenshot(path=here/f'.{k}-{width}.png')
                assert not errors,errors
                if width in [1366,390]: test(page,k)
                page.evaluate("document.querySelectorAll('details').forEach(d=>d.open=true)")
                assert page.evaluate('document.documentElement.scrollWidth-window.innerWidth')<2
            print('Verified',k,flush=True)
        browser.close()
    assert not errors,errors

if __name__=='__main__':
    run()
