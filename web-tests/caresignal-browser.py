"""Run against the offline fictional exercise: CHROME=/path/to/chromium python web-tests/caresignal-browser.py"""
import os,json
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
uri=(root/'web/cases/caresignal.html').as_uri()
evidence=Path(os.environ.get('EVIDENCE','/tmp'))
checks=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROME'),headless=True,args=['--no-sandbox','--disable-setuid-sandbox','--disable-dev-shm-usage','--no-zygote','--single-process'])
 page=browser.new_page(viewport={'width':1440,'height':1000},accept_downloads=True)
 errors=[]; remote=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:remote.append(r.url) if not r.url.startswith(('file:','data:','blob:')) else None)
 page.goto(uri);page.locator('.session summary').click()
 click=lambda name:page.get_by_role('button',name=name,exact=True).click()
 def profile(i):
  if page.locator('#mobile-case').is_visible():page.locator('#mobile-case').select_option(str(i))
  else:page.locator(f'[data-profile="{i}"]').click()
 def start(task):
  page.locator('#trialTask').select_option(task);click('Start test')
 def complete(task):
  assert 'Task complete' in page.locator('#trialStatus').inner_text();page.locator('#trialEase').select_option('6')
  with page.expect_download() as info:click('Export local result')
  payload=json.loads(info.value.path().read_text());assert payload['completed'] and payload['task']==task and payload['ease']==6 and payload['evidenceType']=='self-administered-fictional-task';assert payload['seconds']>=0
  checks.append(task+' complete/export');click('Withdraw & erase');assert not page.locator('#trialExport').is_visible()
 start('A03');profile(2);click('Member companion');assert not page.get_by_role('button',name='Request a callback').is_visible();assert 'Admission feed' not in page.locator('#work').inner_text();click('Nurse workbench');click('Simulate identity clearance');click('Request handoff');page.get_by_role('button',name='Simulate acceptance by Support nurse').click();click('Review note & close');complete('A03')
 start('A01');click('Confirm source check');click('Request handoff');click('Simulate timeout');assert '08:15' in page.locator('#clock').inner_text();assert 'Assigned nurse' in page.locator('#work').inner_text();page.get_by_role('button',name='Acknowledge Handoff expired').click();complete('A01')
 page.screenshot(path=str(evidence/'caresignal-desktop.png'),full_page=True)
 page.set_viewport_size({'width':390,'height':844});start('A04');profile(3);click('Simulate voice consent');click('Member companion');click('Request a callback');click('Withdraw contact permission');click('Nurse workbench');assert not page.get_by_role('button',name='Record callback completed').is_visible();assert page.get_by_role('button',name='Review note & close').is_disabled();click('Member companion');click('Opt back into verified contact');click('Nurse workbench');click('Record callback completed');click('Review note & close');complete('A04')
 click('Reset simulation');profile(4);click('+30 min');assert 'Shift assignment review' in page.locator('#work').inner_text();assert 'Assigned nurse' in page.locator('#work').inner_text();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.screenshot(path=str(evidence/'caresignal-mobile.png'),full_page=True);page.set_viewport_size({'width':360,'height':800});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');checks.append('shift and mobile widths 390/360')
 start('A03');click('Stop here');assert 'Stopped before completion' in page.locator('#trialStatus').inner_text();click('Withdraw & erase');assert not page.locator('#trialRating').is_visible();checks.append('stop and withdrawal')
 assert page.evaluate('localStorage.length===0 && sessionStorage.length===0');assert not errors,errors;assert not remote,remote;checks.append('zero storage and remote requests; zero page errors')
 browser.close()
print(json.dumps({'checks':checks,'pass':True,'evidenceType':'automated synthetic browser QA, not human research'},indent=2))
