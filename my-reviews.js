'use strict';
// ELI reviews are formative; historic human feedback remains visible.
(()=>{
 if(!window.CWE_ACCOUNT)return;
 const previous=render;let csrfToken='',items=[],busy=false,loading=false,loaded=false,error='',selected='',comment='',epoch=0,liveEnabled=false,liveConsent=false,providerId='openai',providerName='OpenAI',configurationError='',notice='';
 const logout=$('#workplaceLogout');logout.hidden=false;
 function choices(){
  return [...MISSIONS.filter(m=>reviewOf(m)&&typeof reviewOf(m).complete==='boolean').map(m=>({key:'assignment:'+m.id,kind:'assignment',workId:m.id,title:m.title,criteria:m.tasks||[],snapshot:{...reviewOf(m),tests:existing(m).testsCode===reviewOf(m).code?existing(m).tests:null}})),
    ...PROJECTS.filter(p=>typeof state.repos[p.id]?.reviews?.at(-1)?.complete==='boolean').map(p=>({key:'project:'+p.id,kind:'project',workId:p.id,title:p.name,criteria:p.criteria||[],snapshot:state.repos[p.id].reviews.at(-1)}))];
 }
 function current(){return choices().find(x=>x.key===selected);}
 function reportView(f){
  const r=f.report;
  if(!r||!Array.isArray(r.findings))return '<p class="review-text">'+esc(f.text)+'</p>';
  const labels={changes_requested:'Changes requested',no_blocking_findings:'No blocking findings identified',insufficient_evidence:'Insufficient evidence'};
  return '<div class="review-verdict"><strong>'+esc(labels[r.verdict]||'Advisory review')+'</strong><p>'+esc(r.summary)+'</p></div>'+
   r.findings.map(item=>'<article class="review-finding"><div class="sectionhead"><strong>'+esc(item.title)+'</strong><span class="tag '+(item.severity==='blocking'||item.severity==='major'?'progress':'')+'">'+esc(item.severity)+'</span></div><p class="muted">'+esc(item.category)+(item.file?' · '+esc(item.file)+':'+esc(item.line):'')+'</p><div class="review-evidence">'+esc(item.evidence)+'</div><p><strong>Recommended change:</strong> '+esc(item.recommendation)+'</p></article>').join('')+
   '<div class="review-next"><strong>Next step</strong><p>'+esc(r.next_step)+'</p></div>';
 }
 function savedView(x){
  const rev=x.revision?' · Submitted '+x.revision.slice(0,16).replace('T',' '):'';
  return '<div class="review-item"><h3>'+esc(x.title)+'</h3><p class="muted">'+esc(x.created)+esc(rev)+'</p>'+
   x.feedback.map(f=>'<div class="review-feedback"><strong>'+esc(f.mentor)+(f.source==='live'?' · Live AI':f.source==='local'?' · Offline evidence checks':' · Human review')+'</strong>'+reportView(f)+'</div>').join('')+
   (x.retryLive&&liveEnabled&&state.mode!=='assessment'?'<button class="btn" data-review-retry="'+esc(x.id)+'" '+(busy||!csrfToken?'disabled':'')+'>Retry live review</button><p class="muted">Review the original saved snapshot. Offline feedback remains if the request fails.</p>':'')+'</div>';
 }
 function viewPage(){
  view='reviews';updateChrome();$('#crumb').textContent='AI Code Review';
  const work=choices();if(!work.some(x=>x.key===selected))selected=work[0]?.key||'';
  const option=current(),disabled=state.mode==='assessment';
  root.innerHTML=page('AI Code Review','Submit your implementation, review the findings, make improvements and request another review.','ENGINEERING QUALITY',btn('All AI tools','ai-tools'))+
   '<div class="grid2"><article class="card"><h2>Request a review</h2>'+
   (disabled?'<div class="callout">Mentor reviews are disabled in independent assessment mode. Switch to learning or workplace practice to request feedback.</div>':work.length?'<div class="review-controls"><label for="reviewChoice">Submitted assignment or project</label><select id="reviewChoice" '+(busy?'disabled':'')+'>'+work.map(x=>'<option value="'+esc(x.key)+'" '+(x.key===selected?'selected':'')+'>'+esc(x.workId+' · '+x.title)+'</option>').join('')+'</select><div class="review-summary"><strong>Latest submitted revision</strong><p>'+esc(option?.snapshot?.at||'')+' · '+(option?.snapshot?.complete?'Practice checks passed':'Changes requested by practice checks')+'</p><p>ELI examines the saved source, notes, requirements and recorded tests, not unsaved changes. After editing, run checks and submit the new revision in your workspace.</p><button type="button" class="btn" data-review-task="'+esc(selected)+'" '+(busy?'disabled':'')+'>Return to task</button><p>Only the selected work is saved to your account; it is shared with '+esc(providerName)+' only if you consent to live feedback. Do not include passwords or real personal records. Exact AI responses may be privately cached for up to one hour.</p></div><label for="reviewComment">Comments for ELI (optional)</label><textarea id="reviewComment" rows="3" maxlength="2000" '+(busy?'disabled':'')+'>'+esc(comment)+'</textarea>'+(liveEnabled?'<label class="option"><input type="checkbox" id="eliLiveConsent" '+(liveConsent?'checked':'')+' '+(busy?'disabled':'')+'> Allow ELI to review the selected source and evidence using '+esc(providerName)+'. Without consent, only offline evidence checks are available.</label>':'<p class="muted">'+esc(configurationError||'Live AI is not configured.')+' Offline checks can report supplied evidence but cannot review code intelligently.</p>')+'<button class="btn primary" id="reviewSend" '+(busy||!csrfToken?'disabled':'')+'>'+(busy?'Reviewing…':'Request review')+'</button></div>':'<div class="empty"><h3>No submitted work yet</h3><p>Run the practice checks and submit an assignment or project first. Failed submissions can also be reviewed.</p>'+btn('Continue learning','roadmap','primary')+'</div>')+
   '<p class="review-state muted" id="reviewStatus" role="status">'+esc(error||notice|| (loading?'Loading reviews…':''))+'</p><p class="muted">Practice results are not verified qualifications. ELI provides formative feedback, not verified professional qualifications.</p></article><article class="card"><div class="sectionhead"><h2>Review history</h2><button class="btn" id="reviewRefresh" '+(loading||busy?'disabled':'')+'>Refresh</button></div><div class="review-list">'+(items.length?items.map(savedView).join(''): '<p>'+ (loaded?'No submissions yet.':'Loading your submissions…')+'</p>')+'</div></article></div>';
 }
 async function load(){
  if(loading||busy)return;loading=true;error='';const token=++epoch;if(view==='reviews')viewPage();
  try{const res=await fetch('/api/reviews',{cache:'no-store'}),data=await res.json();if(!res.ok)throw Error(data.error||'Unable to load reviews.');if(token===epoch){items=data.items;csrfToken=data.csrf;liveEnabled=!!data.liveEnabled;if(providerId!==(data.provider||'openai'))liveConsent=false;providerId=data.provider||'openai';providerName=data.providerName||'OpenAI';configurationError=data.configurationError||'';loaded=true;}}
  catch(e){error=String(e.message||'Unable to load reviews.');csrfToken='';}
  finally{loading=false;if(view==='reviews')viewPage();}
 }
 render=function(next=view){if(next==='reviews'){viewPage();if(!loaded&&!loading&&!busy)load();return;}previous(next);const key=view==='repo'?'project:'+state.repo:view==='workspace'?'assignment:'+state.current:'';if(key&&choices().some(x=>x.key===key)&&state.mode!=='assessment')root.insertAdjacentHTML('afterbegin','<div class="ai-shortcut"><div><strong>AI Code Review</strong><span>Review your latest submitted revision</span></div><button class="btn" data-code-review="'+esc(key)+'">Open code review</button></div>');};
 root.addEventListener('change',e=>{if(view==='reviews'&&e.target.id==='reviewChoice'){selected=e.target.value;liveConsent=false;viewPage();}if(view==='reviews'&&e.target.id==='eliLiveConsent')liveConsent=e.target.checked;});
 root.addEventListener('input',e=>{if(view==='reviews'&&e.target.id==='reviewComment')comment=e.target.value;});
 root.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b)return;if(b.dataset.codeReview&&!busy){selected=b.dataset.codeReview;comment='';liveConsent=false;navigate('reviews');return;}if(view!=='reviews')return;
  if(b.dataset.reviewTask&&!busy){const [kind,id]=b.dataset.reviewTask.split(':');if(kind==='assignment')openMission(id);else if(kind==='project')openRepo(id);return;}
  if(b.id==='reviewRefresh'){load();return;}const retry=Number(b.dataset.reviewRetry||0);if((b.id!=='reviewSend'&&!retry)||busy||!csrfToken||state.mode==='assessment')return;
  const work=current();if(!retry&&!work)return;
  if(retry&&(!liveEnabled||!items.some(x=>x.id===retry&&x.retryLive)))return;
  const live=retry>0||!!(liveEnabled&&liveConsent);
  if(!confirm(live?'Send the selected submitted work, source code, notes and comments to '+providerName+' for ELI code review?':'Save this snapshot and receive offline evidence checks (not a live code review)?'))return;
  busy=true;error='';notice='';viewPage();
  try{const res=await fetch('/api/mentor/review',{method:'POST',headers:{'Content-Type':'application/json','X-CWE-CSRF':csrfToken},body:JSON.stringify(retry?{retryId:retry,trainingMode:state.mode,liveConsent:true,consentProvider:providerId}:{kind:work.kind,workId:work.workId,title:work.title.slice(0,60),snapshot:work.snapshot,criteria:work.criteria,trainingMode:state.mode,liveConsent:live,consentProvider:providerId,comment})});const data=await res.json();if(!res.ok)throw Error(data.error||'Unable to submit work.');notice=data.notice?'Offline checks saved. '+data.notice:(live?'Live review saved.':'Offline checks saved.');comment='';liveConsent=false;loaded=false;toast('ELI feedback saved.');}
  catch(e){error=String(e.message||'Unable to submit work.');}
  finally{busy=false;if(view==='reviews')viewPage();if(!loaded)load();}
 });
 logout.addEventListener('click',async()=>{if(logout.disabled)return;logout.disabled=true;try{const auth=await fetch('/api/reviews',{cache:'no-store'});if(auth.status===403){location.replace('/portal');return;}if(!auth.ok)throw Error('Could not check session.');const data=await auth.json();const response=await fetch('/logout',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf:data.csrf})});if(!response.ok)throw Error('Sign out failed.');location.replace('/portal');}catch(e){toast('Sign out failed. Try again.');logout.disabled=false;}});
})();
