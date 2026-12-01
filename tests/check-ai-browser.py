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
 page.locator('[data-view=ai]').click();page.get_by_text('Live AI available · mock-model').wait_for();page.locator('[data-ai-mode=debug]').click();page.locator('#aiQuestion').fill('Why does the registration fail?');page.locator('[data-ai=preview]').click();assert '"files"' not in page.locator('.ai-payload').inner_text();page.locator('.eli-context summary').click();page.locator('#aiInclude').check();assert not page.locator('.ai-payload').count();page.locator('[data-ai=preview]').click();assert '"files"' in page.locator('.ai-payload').inner_text();assert page.evaluate('requests.length===0');page.locator('#aiConsent').check();page.locator('[data-ai=send]').click();page.get_by_text('Check the smallest failing case.',exact=False).wait_for();assert page.evaluate('requests.length===1 && state.aiUsage.length===1 && state.repos.campusflow.aiAssisted');assert page.locator('.ai-answer script').count()==0
 page.locator('[data-ai-mode=career]').click();page.locator('[data-ai=suggest]').click();page.locator('[data-ai=preview]').click();assert '"tracks"' in page.locator('.ai-payload').inner_text();page.screenshot(path=str(root.parent/'ai-preview.png'));page.locator('[data-view=roadmap]').click();page.locator('#trainingMode').select_option('assessment');page.locator('[data-view=ai]').click();assert page.locator('[data-ai=send]').is_disabled() and page.locator('[data-ai=offline]').is_disabled();assert page.locator('.ai-answer').count()==0
 page.locator('[data-view=roadmap]').click();page.locator('#trainingMode').select_option('workplace');page.locator('[data-view=ai]').click();page.locator('[data-ai=offline]').click();assert 'Next recommended task' in page.locator('.ai-answer').inner_text();assert page.evaluate('requests.length===1');assert not errors,errors;b.close()
 print('PASS: UI context preview, consent, request, rendered text safety, evidence log, progress context, assessment restriction and offline fallback (fixture).')
