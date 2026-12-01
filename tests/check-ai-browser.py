"""Browser fixture; mock AI transport and browser storage, no provider billing."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
 opts={'headless':True};exe=os.environ.get('CHROMIUM_PATH')
 if exe:opts['executable_path']=exe
 b=p.chromium.launch(**opts);page=b.new_page(viewport={'width':1440,'height':1000});page.set_default_timeout(6000);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.set_content((root/'index.html').read_text().replace('<meta http-equiv="Content-Security-Policy"','<meta data-disabled="Content-Security-Policy"').replace('defer src=','data-unused='))
 page.evaluate("""()=>{Object.defineProperty(window,'localStorage',{value:{_data:{},getItem(k){return this._data[k]||null},setItem(k,v){this._data[k]=v}}});window.scrollTo=()=>{};window.requests=[];window.fetch=async(url,opt)=>{if(url.endsWith('/status'))return {ok:true,json:async()=>({enabled:true,model:'mock-model',csrf:'mock-csrf'})};window.requests.push(JSON.parse(opt.body));return {ok:true,json:async()=>({answer:'Check the smallest failing case. <script>not executable</script>',model:'mock-model',incomplete:false})}}}""")
 page.add_script_tag(content='window.CWE_ACCOUNT={id:1,name:"Test Student"}')
 page.add_style_tag(content=(root/'styles.css').read_text()+'\n'+(root/'easy-workplace.css').read_text())
 for js in ['missions.js','projects.js','app.js','workplace.js','team-engine.js','ai-lab.js','onboarding.js','cloud-backup.js','easy-workplace.js']:page.add_script_tag(content=(root/js).read_text())
 page.locator('[data-view=ai]').click();page.get_by_text('Live AI configured · not yet verified').wait_for()
 page.locator('#aiQuestion').fill('Explain a race condition')
 page.locator('[data-ai=send]').click();assert page.evaluate('requests.length===0')
 page.locator('#aiConsent').check();page.locator('[data-ai=send]').click()
 page.get_by_text('Check the smallest failing case.',exact=False).wait_for();assert page.evaluate('requests.length===1 && state.eliChat.length===1')
 assert page.locator('.eli-answer script').count()==0
 page.locator('#aiQuestion').fill('How can I prevent that?');page.locator('[data-ai=send]').click()
 page.wait_for_function('state.eliChat.length===2')
 assert page.evaluate('requests[1].context.conversation[0].question==="Explain a race condition"')
 assert page.evaluate('!requests[0].context.files && !requests[0].context.code')
 page.locator('.eli-context summary').click();page.locator('#aiContext').select_option('repo:campusflow');page.locator('#aiInclude').check()
 page.locator('#aiQuestion').fill('Review this project');page.locator('#aiConsent').check();page.locator('[data-ai=send]').click()
 page.wait_for_function('state.eliChat.length===3')
 assert page.evaluate('!!requests[2].context.files && state.repos.campusflow.aiAssisted')
 page.evaluate("window.fetch=async()=>({ok:false,status:429,json:async()=>({error:'Mock provider quota'})})")
 page.locator('#aiQuestion').fill('Why is this broken?');page.locator('[data-ai=send]').click()
 page.get_by_text('Mock provider quota',exact=False).wait_for();assert page.locator('#aiQuestion').input_value()=='Why is this broken?'
 assert page.evaluate('state.eliChat.length===3')
 page.locator('[data-ai=offline]').click();assert page.evaluate('state.eliChat.at(-1).kind==="local"')
 page.locator('[data-view=roadmap]').click();page.locator('#trainingMode').select_option('assessment');page.locator('[data-view=ai]').click()
 assert page.locator('[data-ai=send]').count()==0 and page.locator('.eli-answer').count()==0
 page.locator('[data-view=roadmap]').click();page.locator('#trainingMode').select_option('workplace');page.locator('[data-view=ai]').click()
 page.evaluate('window.confirm=()=>true');page.locator('[data-ai=clear]').click()
 assert page.evaluate('state.eliChat.length===0');assert not errors,errors;b.close()
 print('PASS: simple mentor conversation, consent, contextual follow-up, safe rendering, provider failure, explicit local guidance and assessment restriction (mocked).')
