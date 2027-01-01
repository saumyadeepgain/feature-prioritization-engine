"""Browser regression checks on a static copy, using generated data only."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os,sys
base=sys.argv[1] if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'web').as_uri()+'/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 for width in [390,1366]:
  page=b.new_page(viewport=dict(width=width,height=840))
  errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.set_default_timeout(5000)
  def visit(name):
   page.goto(base+name+'.html')
   assert page.evaluate('document.documentElement.scrollWidth')<=width+1
  def click(text):page.get_by_text(text,exact=True).first.click()
  visit('work')
  page.locator('#sign').click()
  assert 'released' in page.inner_text('#effect')
  page.locator('.tools').get_by_text('Architecture',exact=True).click()
  assert page.locator('.row:visible').count()==5
  page.fill('#search','school')
  assert page.locator('.row:visible').count()==1
  click('All')
  page.fill('#search','')
  assert page.locator('.row:visible').count()==23
  visit('sitefold')
  click('Delay simulator')
  page.select_option('select[name=Days]','14')
  assert '2 downstream' in page.inner_text('.scenario')
  click('Assistant')
  click('Vendor deliveries')
  assert 'procurement' in page.inner_text('#root')
  visit('accesspath')
  assert '57 m' in page.inner_text('#result')
  page.check('#closed')
  assert 'No connected' in page.inner_text('#result')
  page.check('#repair');page.check('#ramp')
  assert '35 m' in page.inner_text('#result')
  visit('delivery')
  page.select_option('#period','August')
  assert 'Investigate' in page.inner_text('#alert')
  page.select_option('#period','July')
  assert 'Within selected' in page.inner_text('#alert')
  visit('cartscope')
  page.select_option('#device','0')
  click('Plan an experiment →')
  assert '2,948' in page.inner_text('#audience')
  page.locator('#simulate').click()
  assert page.input_value('#k')=='4273'
  before=page.inner_text('#verdict')
  click('Resample')
  assert page.inner_text('#verdict')!=before
  for name in ['rfm','retention']:
   visit(name);s=page.inner_text('#decision')
   page.select_option('#seg',index=1)
   assert s!=page.inner_text('#decision')
  visit('fieldnotes')
  click('Hisaab')
  page.fill('#seconds','62')
  page.fill('#note','Fictional test')
  page.check('#consent')
  click('Log task')
  assert '62 s' in page.inner_text('#results')
  click('Remove last entry')
  assert page.is_disabled('#export')
  assert not errors,errors
  print('Workflow checks passed',width)
  page.close()
 b.close()
