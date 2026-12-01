'use strict';
// Optional live coaching; no API key in browser, no automatic data transmission.
(()=>{
 const modes={mentor:['Mentor conversation','Ask a role-specific question about your engineering work.'],debug:['Debugging coach','Investigate failing checks with hypotheses and focused experiments.'],review:['Code review','Get formative feedback on current code and engineering reasoning.'],qa:['Test design','Find missing boundary, negative and regression cases.'],career:['Learning coach','Plan your next steps using recorded competency evidence.'],incident:['Incident coach','Practice investigation, recovery and prevention.']};
 const oldRender=render;
 let draft={mode:'mentor',role:'DK',context:'none',question:'',include:false,follow:true}, connection=null,busy=false,reply=null,err='',requestVersion=0,returnView='home',consent=false,advanced=false,lastLive='';
 const suggestions={mentor:'What should I investigate next, and why?',debug:'Help me isolate the cause of these failures without giving me the full fix.',review:'Review my current implementation and reasoning. What should I improve?',qa:'Suggest additional tests for the acceptance criteria.',career:'Which three unfinished tasks should I prioritize based on my evidence?',incident:'Help me identify the next safe investigation step.'};
 const currentTests=(r,code,field)=>({fresh:!!r?.tests&&r?.[field]===code,results:r?.tests?.map(t=>({label:t.label,pass:!!t.pass,error:String(t.error||'').slice(0,300)}))||[]});
 function context(){let c={simulation:true,trainingMode:state.mode};const [type,id]=draft.context.split(':');
  if(type==='repo'){const p=P(id),r=state.repos[p.id];const files=r?.files||p.files;Object.assign(c,{project:p.name,issue:p.issue,brief:p.brief,criteria:p.criteria,logs:p.log,tests:currentTests(r,Object.values(files).join('\n'),'testSource')});if(draft.include){c.files=files;c.notes=r?.notes||'';}}
  else if(type==='ticket'){const m=mission(id),r=existing(m);Object.assign(c,{ticket:m.id,title:m.title,brief:m.brief,acceptance:m.tasks,tests:currentTests(r,r.code,'testsCode')});if(draft.include){c.code=r.code??m.starter??'';c.notes=r.notes||'';}}
  else if(type==='progress'){c.tracks=TRACKS.map((name,i)=>({name,assessed:MISSIONS.filter(m=>m.track===i&&reviewOf(m)).length,mean:avg(MISSIONS.filter(m=>m.track===i&&reviewOf(m)).map(m=>reviewOf(m).score))}));c.unfinished=MISSIONS.filter(m=>status(m)!=='Complete').map(m=>({id:m.id,title:m.title,discipline:TRACKS[m.track],status:status(m)}));c.repositories=PROJECTS.map(p=>({name:p.name,reviewPassed:repoDone(p)}));}
  else if(type==='incident'){const i=state.incident;c.incident={id:'INC-0042',inspected:i.inspected,actions:i.actions,fixed:i.fixed,verified:i.verified,closed:i.closed};if(draft.include)c.incident.report=i.report;}
  if(draft.follow)c.conversation=history().filter(x=>x.kind==='live'&&x.context===draft.context).slice(-3).map(x=>({question:x.question.slice(0,1000),answer:x.answer.slice(0,2200)}));
  return c;
 }
 function choices(){return [['none','No workplace context'],...PROJECTS.map(p=>['repo:'+p.id,p.name+' repository']),...MISSIONS.map(m=>['ticket:'+m.id,m.id+' · '+m.title]),['progress','Competency evidence'],['incident','Production incident']];}
 function history(){return Array.isArray(state.eliChat)?state.eliChat.filter(x=>x&&typeof x.question==='string'&&typeof x.answer==='string'&&['live','local'].includes(x.kind)).slice(-20):[];}
 const opts=(items,v)=>items.map(([k,l])=>`<option value="${esc(k)}" ${k===v?'selected':''}>${esc(l)}</option>`).join('');
 function payload(){return {mode:draft.mode,role:draft.role,trainingMode:state.mode,question:draft.question.trim(),context:context(),consent:true};}
 function localAdvice(){
  const c=context(), lines=['ELI — LOCAL RULE-BASED GUIDANCE (not a live AI answer)'];
  if(c.project||c.ticket)lines.push('Current work: '+(c.project||c.ticket+' — '+c.title));
  if(c.tests?.results?.length){const failed=c.tests.results.filter(t=>!t.pass);lines.push('Recorded checks: '+failed.length+' failing of '+c.tests.results.length+(c.tests.fresh?' (current source).':' (may be stale; rerun them).'));if(failed.length)lines.push('First failing check: '+failed[0].label+(failed[0].error?' — '+failed[0].error:''));}
  if(draft.mode==='career'){const next=recommend();lines.push('Next recommended task: '+next.id+' — '+next.title+'. Review acceptance criteria and submit verifiable evidence.');}
  else if(draft.mode==='incident')lines.push('1. Inspect logs, metrics and recent releases.\n2. Separate observations from hypotheses.\n3. Choose a reversible mitigation.\n4. Verify recovery and record prevention actions.');
  else if(draft.mode==='qa')lines.push('1. Identify each acceptance criterion.\n2. Write one normal, boundary, invalid-input and regression case.\n3. Specify inputs, expected results and evidence.');
  else if(draft.mode==='review')lines.push('1. Compare changed code with acceptance criteria.\n2. Inspect input validation, error handling and edge cases.\n3. Run tests and document concrete findings, not assumptions.');
  else if(draft.mode==='mentor'&&!c.project&&!c.ticket)lines.push('Local guidance cannot interpret an arbitrary question. For a workplace problem, identify the expected outcome, what you observed, and what you have already tried. Choose a relevant assignment or project in context settings for more specific guidance.');
  else lines.push('1. Reproduce the smallest failing case.\n2. Compare expected versus actual behavior.\n3. Form one hypothesis and identify an experiment.\n4. Make a focused change and rerun checks.');
  return lines.join('\n\n');
 }
 function paint(){
  if(view!=='ai')return;
  updateChrome();$('#crumb').textContent='ELI mentor';
  const disabled=state.mode==='assessment', configured=!!connection?.enabled, messages=history();
  const status=disabled?'Mentoring disabled in assessment mode':busy?'ELI is responding…':lastLive==='failed'?'Live request unsuccessful':lastLive==='ok'?'Live AI responded successfully':connection===null?'Checking connection…':configured?'Live AI configured · not yet verified':connection?.reason==='session'?'Sign in again':'Local guidance only';
  const ctxLabel=choices().find(x=>x[0]===draft.context)?.[1]||'General engineering';
  root.innerHTML=page('ELI','Your virtual senior software engineer. Ask a question about computer science or your internship work.','MENTOR',btn(returnView==='home'?'Back to home':'Back to your work',returnView))+
   '<article class="card eli-chat"><div class="eli-chat-head"><div class="eli-avatar" aria-hidden="true">E</div><div class="eli-identity"><h2>ELI</h2><p>'+esc(status)+'</p></div><button class="btn" type="button" data-ai="clear" '+(busy?'disabled':'')+'>Clear chat</button></div>'+
   (disabled?'<div class="callout">Live AI and local coaching are disabled in independent assessment mode. This is a practice restriction, not secure proctoring.</div>':
   '<div class="eli-thread" id="eliThread" aria-live="polite" aria-label="Mentor conversation">'+
   (!messages.length?'<div class="eli-bubble eli-assistant"><strong>ELI</strong><p>What are you working on? Ask a question or describe a problem you want to understand.</p><div class="eli-prompts">'+[['Explain a concept','mentor','Explain the concept I am struggling with.'],['Help me debug','debug',suggestions.debug],['Review my approach','review',suggestions.review],['What should I learn next?','career',suggestions.career]].map(([label,mode,q])=>'<button type="button" class="btn" data-eli-prompt="'+mode+'" data-question="'+esc(q)+'">'+label+'</button>').join('')+'</div></div>':messages.map(m=>'<div class="eli-bubble eli-you"><strong>You</strong><p>'+esc(m.question)+'</p></div><div class="eli-bubble eli-assistant"><strong>ELI <small>· '+(m.kind==='live'?'Live AI':'Local rules (not AI)')+'</small></strong><p class="eli-answer">'+esc(m.answer)+'</p>'+(m.incomplete?'<p class="muted">Response incomplete.</p>':'')+'</div>').join(''))+
   (busy?'<div class="eli-bubble eli-assistant" role="status">Generating a response…</div>':'')+'</div>'+
   '<div class="eli-composer"><p class="eli-context-label">Context: '+esc(ctxLabel)+'</p>'+
   '<details class="eli-context" '+(advanced?'open':'')+'><summary>Context & privacy</summary><label for="eliMode">Type of help</label><select id="eliMode">'+opts(Object.entries(modes).map(([k,v])=>[k,v[0]]),draft.mode)+'</select><label for="aiContext">Workplace context</label><select id="aiContext">'+opts(choices(),draft.context)+'</select><label class="option"><input type="checkbox" id="aiInclude" '+(draft.include?'checked':'')+'> Include source code and written notes</label><label class="option"><input type="checkbox" id="aiFollow" '+(draft.follow?'checked':'')+'> Include up to three recent live exchanges from this context for follow-up questions</label><p class="muted">Conversation history is saved in this browser and included in optional account backups. Clear chat removes the local conversation; existing backups are not changed.</p></details>'+
   (window.CWE_ACCOUNT?'<label class="option eli-consent"><input id="aiConsent" type="checkbox" '+(consent?'checked':'')+'> Allow ELI to send my questions and selected context to OpenAI for this chat session.</label>':'')+
   '<label class="sr-only" for="aiQuestion">Your message</label><textarea id="aiQuestion" rows="3" maxlength="2000" placeholder="Ask ELI about your work…">'+esc(draft.question)+'</textarea><div class="eli-send-row"><button class="btn" type="button" data-ai="offline" '+(busy?'disabled':'')+'>Local guidance</button><button class="btn primary" type="button" data-ai="send" '+(busy?'disabled':'')+'>'+(busy?'Sending…':'Send message')+'</button></div>'+
   (err?'<p class="eli-error" role="alert">'+esc(err)+'</p>':'')+
   (window.CWE_ACCOUNT?'<button class="eli-reconnect" type="button" data-ai="retry" '+(busy?'disabled':'')+'>Check AI connection</button>':'')+
   '<p class="muted eli-disclosure">Do not include passwords, API keys or real personal records. ELI gives formative guidance, not verified grades.</p></div>')+'</article>';
  if(busy)root.querySelectorAll('input,select,textarea').forEach(x=>x.disabled=true);
  const thread=$('#eliThread');if(thread)thread.scrollTop=thread.scrollHeight;
 }
 async function check(){if(!window.CWE_ACCOUNT){connection={enabled:false};paint();return;}try{const res=await fetch('/api/ai/status',{credentials:'same-origin',cache:'no-store'});if(!res.ok){connection={enabled:false,reason:res.status===403?'session':'unavailable'};}else{const data=await res.json();connection={...data,reason:data.enabled?'ready':'not-configured'};}}catch{connection={enabled:false,reason:'unavailable'};}paint();}
 function open(mode,ctx){if(busy){navigate('ai');return;}returnView=view==='ai'?'home':view;draft={...draft,mode,role:mode==='qa'?'NM':'DK',context:ctx,question:'',include:false,follow:true};consent=false;err='';navigate('ai');}
 render=function(next=view){if(next==='ai'){view=next;paint();if(connection===null&&window.CWE_ACCOUNT)check();return;}oldRender(next);const links={repo:['debug','repo:'+state.repo],workspace:['mentor','ticket:'+state.current],skills:['career','progress'],incident:['incident','incident'],sprint:['career','progress'],team:['mentor','repo:'+state.repo],roadmap:['career','progress']};if(links[view]){const [m,c]=links[view];root.insertAdjacentHTML('afterbegin','<div class="ai-shortcut"><div><strong>ELI · Engineering mentor</strong><span>'+ (state.mode==='assessment'?'Disabled in assessment mode':'Ask about your current task')+'</span></div><button class="btn" data-ai-open="'+m+'" data-ai-context="'+esc(c)+'">Ask ELI</button></div>');}};
 function setMode(mode){draft.mode=mode;draft.role=mode==='qa'?'NM':'DK';if(mode==='career')draft.context='progress';if(mode==='incident')draft.context='incident';if((mode==='debug'||mode==='review'||mode==='qa')&&draft.context==='none')draft.context='repo:'+state.repo;consent=false;err='';}
 root.addEventListener('toggle',e=>{if(e.target.matches?.('.eli-context'))advanced=e.target.open;},true);
 root.addEventListener('input',e=>{if(view==='ai'&&e.target.id==='aiQuestion'&&!busy)draft.question=e.target.value;});
 root.addEventListener('change',e=>{if(view!=='ai'||busy)return;const el=e.target;if(el.id==='aiConsent'){consent=el.checked;return;}if(el.id==='eliMode')setMode(el.value);else if(el.id==='aiContext')draft.context=el.value;else if(el.id==='aiInclude')draft.include=el.checked;else if(el.id==='aiFollow')draft.follow=el.checked;else return;consent=false;advanced=true;paint();});
 root.addEventListener('keydown',e=>{if(view==='ai'&&e.target.id==='aiQuestion'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();root.querySelector('[data-ai=send]')?.click();}});
 function logUse(sent){const id=sent.context.project?PROJECTS.find(p=>p.name===sent.context.project)?.id:sent.context.ticket;const entry={at:new Date().toISOString(),mode:sent.mode,context:id|| (sent.context.incident?'incident':sent.context.tracks?'progress':'none'),provider:'OpenAI'};state.aiUsage=[...(state.aiUsage||[]),entry].slice(-200);if(sent.context.project&&id)R(P(id)).aiAssisted=true;if(sent.context.ticket&&id)record(mission(id)).aiAssisted=true;save();}
 function append(sent,answer,kind,incomplete=false){state.eliChat=[...history(),{question:sent.question,answer:String(answer).slice(0,12000),kind,context:draft.context,at:new Date().toISOString(),incomplete}].slice(-20);draft.question='';save();}
 root.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b)return;
  if(b.dataset.aiOpen){open(b.dataset.aiOpen,b.dataset.aiContext);return;}
  if(view!=='ai'||busy)return;
  if(b.dataset.eliPrompt){setMode(b.dataset.eliPrompt);draft.question=b.dataset.question;paint();$('#aiQuestion')?.focus();return;}
  const cmd=b.dataset.ai;if(!cmd)return;err='';
  if(cmd==='retry'){connection=null;lastLive='';paint();await check();return;}
  if(cmd==='clear'){if(history().length&&!confirm('Clear this conversation from this browser?'))return;state.eliChat=[];draft.question='';consent=false;lastLive='';save();paint();return;}
  if(state.mode==='assessment')return;
  if(!draft.question.trim()){err='Enter a message first.';paint();$('#aiQuestion')?.focus();return;}
  if(cmd==='offline'){append({question:draft.question.trim()},localAdvice(),'local');paint();return;}
  if(cmd!=='send')return;
  if(!connection?.enabled){err='Live AI is unavailable. You can check the connection or choose local guidance.';paint();return;}
  if(!consent){err='Allow ELI to send the selected context before sending your message.';paint();$('#aiConsent')?.focus();return;}
  const sent=payload();while(new TextEncoder().encode(JSON.stringify(sent.context)).length>24000&&sent.context.conversation?.length)sent.context.conversation.shift();
  if(new TextEncoder().encode(JSON.stringify(sent.context)).length>24000){err='Selected context is too large. Disable source code and notes or choose a smaller task.';paint();return;}
  busy=true;const owner=state,version=++requestVersion;paint();
  try{
   const res=await fetch('/api/ai/ask',{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CWE-CSRF':connection.csrf},body:JSON.stringify(sent)});
   const data=await res.json();if(!res.ok)throw Error(data.error||'Live AI request failed.');
   if(typeof data.answer!=='string'||!data.answer.trim())throw Error('ELI returned an empty response.');
   if(owner===state&&version===requestVersion){logUse(sent);append(sent,data.answer,'live',!!data.incomplete);lastLive='ok';}
  }catch(ex){if(owner===state&&version===requestVersion){lastLive='failed';err=String(ex.message||'Live AI unavailable.')+' Your message is still here. Retry or choose local guidance.';}}
  finally{busy=false;paint();}
 });
 document.addEventListener('click',e=>{if(e.target.closest('#resetAll')&&!state.onboardingComplete){consent=false;draft.question='';err='';lastLive='';requestVersion++;}});
})();
