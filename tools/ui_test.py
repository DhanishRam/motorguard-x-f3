from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
assert __debug__
with sync_playwright() as p:
 b=p.chromium.launch(channel='chrome',headless=True)
 for width in (1440,360):
  q=b.new_page(viewport={'width':width,'height':960})
  errors=[];q.on('pageerror',lambda x:errors.append(str(x)))
  q.set_default_timeout(3000)
  q.goto((Path.cwd()/'Dashboard.html').as_uri())
  click=lambda name:q.get_by_role('button',name=name,exact=True).click()
  if len(sys.argv)>1:q.screenshot(path=sys.argv[1]+'/dash'+str(width)+'.png',full_page=True)
  for name in ['T3 · Three phase','RX · Receiver','S1 · Single phase']:
   click(name);click('Show top routing');click('Show 3D view')
   assert 'Altium 26.12.2 · Passed' in q.inner_text('#page')
   for kind in ('ERC','DRC'):
    link=q.get_by_role('link',name=kind+' report').get_attribute('href')
    assert ('MGX-'+name[:2]+'-F3.html') in link and Path(link.replace('%20',' ')).is_file()
   assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
  for name in ['Review','Assembly','Motors','Issues','Tests','Risks','Power','Costs','Score','Receiver']:
   click(name)
   assert q.evaluate('document.documentElement.scrollWidth<=innerWidth'),name
   if name=='Review':
    q.locator('#pack').evaluate('(e)=>e.parentNode.open=true')
    assert '17.95 h' in q.inner_text('#energy') and 'unverified' in q.inner_text('#ranges')
    for idx in range(4):
     q.select_option('#case',index=idx)
     assert 'False clear' in q.inner_text('#faultResult') and 'Evidence withheld' in q.inner_text('#faultResult')
     assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
    q.select_option('#radio','sustained_alarm');q.select_option('#stress','120')
    assert '28.2% left' in q.inner_text('#energy')
    q.select_option('#radio','weak');q.select_option('#stress','100');q.select_option('#traffic','batch')
    assert '9.3% left' in q.inner_text('#energy')
    assert '0.64 Wh' in q.inner_text('#day') and 'False clear' in q.inner_text('#faultResult')
    q.select_option('#pack','degraded');assert '18.78 h' in q.inner_text('#day')
    q.select_option('#case','A_weld');assert 'No modeled energy' in q.inner_text('#faultResult')
    q.select_option('#point',index=next(i for i,t in enumerate(q.locator('#point option').all_text_contents()) if t.startswith('23 ·')))
    assert 'Reject pipe mismatch' in q.inner_text('#ranges')
    assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if name=='Assembly':
    assert '20 / 277' in q.inner_text('#ar') and '0.55838' in q.inner_text('#ar')
    assert '1,47,558.78' in q.inner_text('#scrap')
    q.select_option('#foil','150');assert '0 / 277' in q.inner_text('#ar')
    q.select_option('#assy','RX');assert '0 / 138' in q.inner_text('#ar')
    q.select_option('#yieldRate','100');q.select_option('#setup','0')
    assert '1,44,515.79' in q.inner_text('#scrap')
    q.locator('details summary').click()
    assert q.locator('img').evaluate('img=>img.naturalWidth>0')
    assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if name=='Motors':
    q.fill('#search','KDS-325++');assert q.inner_text('#count')=='2 records'
   if name=='Costs':
    q.select_option('#option','Carrier + Discovery');assert '66,918.76' in q.inner_text('#price')
    q.select_option('#quantity','1000');q.select_option('#scope','30 panels + RX')
   if name=='Score':assert '7.03 / 10' in q.inner_text('#page')
   if name=='Power':
    assert '4.8104' in q.inner_text('#page')
    q.locator('#duty').press('End');assert '100%' in q.inner_text('#estimate')
  for i in range(7):
   q.select_option('#language',index=i);q.select_option('#pump','30')
   for state in ['Offline','Low water']:
    q.select_option('#condition',state)
    q.click('#mute');q.click('#stop')
    assert q.get_attribute('#mute','aria-pressed')=='true'
    assert q.evaluate('document.documentElement.scrollWidth<=innerWidth')
  assert not errors,errors
  print('PASS Chrome',width,'px, 11 sections including assembly, 3 board pairs, filter, quantity, retry, 7 languages x 2 states, mute and simulated stop')
  q.goto((Path.cwd()/'Board-explorer.html').as_uri())
  for k in ['S1','RX','T3']:q.click('[data-id="'+k+'"]')
  assert not errors,errors
  q.close()
 b.close()
