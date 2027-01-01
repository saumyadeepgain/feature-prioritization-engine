"""Offline browser tests using fictional cases only. Pass base URL to check release."""
import os,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
base=sys.argv[1] if len(sys.argv)>1 else (Path(__file__).resolve().parents[1]/'web').as_uri()+'/'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.getenv('CHROME'))
 errors=[]
 for width in [1366,390]:
  t=b.new_page(viewport={'width':width,'height':910})
  t.set_default_timeout(5500)
  t.on('pageerror',lambda e:errors.append(str(e)))
  def visit(path):
   t.goto(base+path,timeout=30000)
   if t.evaluate("document.documentElement.scrollWidth")>width+2:errors.append((width,path,"overflow"))
   print('opened',width,path,flush=True)
  def click(s):t.get_by_text(s,exact=True).first.click()
  def run():
   t.locator('details.session summary').click()
   click('Start test')
  visit('sitefold.html')
  run()
  for action in ['Request changes','Issue R4','Approve']:
   t.locator('tr').filter(has_text='Window schedule').first.get_by_text('Review',exact=True).click()
   click(action)
  assert 'Task complete' in t.inner_text('#trialStatus')
  visit('cases/caresignal.html')
  run()
  if width==390:t.select_option('#mobile-case','2')
  else:t.locator('[data-profile="2"]').click()
  click('Member companion')
  assert not t.locator('[data-act="ask"]').count()
  click('Nurse workbench')
  for a in ['verify','handoff','accept','close']:t.locator('[data-act="'+a+'"]').click()
  assert 'Task complete' in t.inner_text('#trialStatus')
  visit('cases/opensoft.html')
  assert '8,309' in t.text_content('main')
  visit('models/rag.html')
  assert t.inner_text('#answer').strip()
  print('Default',t.inner_text('#answer'),flush=True)
  t.locator('summary').first.click()
  t.fill('#sources','Window inspection was completed on Tuesday.\n\nThe roof needs no repairs.')
  t.fill('#q','When was the window inspection completed?')
  t.locator('#query button').click()
  assert 'Tuesday' in t.inner_text('#answer')
  t.select_option('#method','strict')
  t.fill('#q','What about Mars?')
  t.locator('#query button').click()
  assert 'No supporting' in t.text_content('#outcome')
  for name in ['speech','caption','vision']:visit('models/'+name+'.html')
  visit('validation.html#cart')
  assert '2,756,101' in t.inner_text('main')
  t.select_option('select','2015-05')
  assert '457,015' in t.inner_text('.stats')
  visit('validation.html#delivery')
  t.select_option('select','pickup')
  assert '261,801' in t.inner_text('main')
  visit('validation.html#monitor')
  def upload(rows):
   from datetime import datetime,timezone
   utc=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
   text='event_id,scored_at,probability,late\n'+'\n'.join(f'{i},{utc},{row}' for i,row in enumerate(rows))
   t.set_input_files('#snapshot',dict(name='test.csv',mimeType='text/csv',buffer=text.encode()))
  upload(['0.8,1','0.8,'])
  t.get_by_text('0.0400 to 0.3400',exact=False).wait_for()
  upload(['0.5,'])
  t.get_by_text('0.2500 to 0.2500',exact=False).wait_for()
  upload(['2,0'])
  t.get_by_text('Invalid or duplicate event',exact=False).wait_for()
  t.close()
 b.close()
 assert not errors,errors
 print('All scenarios passed')
