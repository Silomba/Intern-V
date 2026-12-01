'use strict';
// ELI reviews are formative; historic human feedback remains visible.
(()=>{
 if(!window.CWE_ACCOUNT)return;
 const previous=render;let csrfToken='',items=[],busy=false,loading=false,loaded=false,error='',selected='',comment='',epoch=0,liveEnabled=false,liveConsent=false,notice='';
 const menu=$('#reviewsNav'),logout=$('#workplaceLogout');menu.hidden=false;logout.hidden=false;
 function choices(){
  return [...MISSIONS.filter(m=>existing(m).status==='Complete'&&reviewOf(m)?.complete).map(m=>({key:'assignment:'+m.id,kind:'assignment',workId:m.id,title:m.title,criteria:m.tasks||[],snapshot:{...reviewOf(m),tests:existing(m).testsCode===reviewOf(m).code?existing(m).tests:null}})),
    ...PROJECTS.filter(p=>state.repos[p.id]?.reviews?.at(-1)?.complete).map(p=>({key:'project:'+p.id,kind:'project',workId:p.id,title:p.name,criteria:p.criteria||[],snapshot:state.repos[p.id].reviews.at(-1)}))];
 }
 function current(){return choices().find(x=>x.key===selected);}
 function viewPage(){
  view='reviews';updateChrome();$('#crumb').textContent='ELI reviews';
  const work=choices();if(!work.some(x=>x.key===selected))selected=work[0]?.key||'';
  const option=current(),disabled=state.mode==='assessment';
  root.innerHTML=page('ELI reviews','Get immediate engineering feedback from ELI on your completed practice work.','ENGINEERING MENTOR')+
   '<div class="grid2"><article class="card"><h2>Review with ELI</h2>'+
   (disabled?'<div class="callout">Mentor reviews are disabled in independent assessment mode. Switch to learning or workplace practice to request feedback.</div>':work.length?'<div class="review-controls"><label for="reviewChoice">Completed assignment or project</label><select id="reviewChoice" '+(busy?'disabled':'')+'>'+work.map(x=>'<option value="'+esc(x.key)+'" '+(x.key===selected?'selected':'')+'>'+esc(x.workId+' · '+x.title)+'</option>').join('')+'</select><div class="review-summary"><strong>Included automatically</strong><p>Completed practice review, investigation notes, source code and test evidence where available.</p><p>Only the selected work is saved to your account; it is shared with OpenAI only if you consent to live feedback. Do not include passwords or real personal records.</p></div><label for="reviewComment">Comments for ELI (optional)</label><textarea id="reviewComment" rows="3" maxlength="2000" '+(busy?'disabled':'')+'>'+esc(comment)+'</textarea>'+(liveEnabled?'<label class="option"><input type="checkbox" id="eliLiveConsent" '+(liveConsent?'checked':'')+' '+(busy?'disabled':'')+'> Allow live AI to review this selected evidence using OpenAI. Otherwise ELI uses local rules.</label>':'<p class="muted">Live AI is unavailable. ELI can provide immediate local rule-based feedback.</p>')+'<button class="btn primary" id="reviewSend" '+(busy||!csrfToken?'disabled':'')+'>'+(busy?'Reviewing…':'Review with ELI')+'</button></div>':'<div class="empty"><h3>No completed work yet</h3><p>Finish an assignment or pass a project practice review first.</p>'+btn('Continue learning','roadmap','primary')+'</div>')+
   '<p class="review-state muted" id="reviewStatus" role="status">'+esc(error||notice|| (loading?'Loading reviews…':''))+'</p><p class="muted">Practice results are not verified qualifications. ELI provides formative feedback, not verified professional qualifications.</p></article><article class="card"><div class="sectionhead"><h2>Saved feedback</h2><button class="btn" id="reviewRefresh" '+(loading||busy?'disabled':'')+'>Refresh</button></div><div class="review-list">'+(items.length?items.map(x=>'<div class="review-item"><h3>'+esc(x.title)+'</h3><p>'+esc(x.created)+' · '+(x.feedback.length?'Feedback received':'Earlier human-review submission')+'</p>'+x.feedback.map(f=>'<div class="note review-feedback"><strong>'+esc(f.mentor)+(f.source==='live'?' · Live AI':f.source==='local'?' · Local rules':' · Human review')+'</strong><p>'+esc(f.text)+'</p><small>'+esc(f.created)+'</small></div>').join('')+'</div>').join(''): '<p>'+ (loaded?'No submissions yet.':'Loading your submissions…')+'</p>')+'</div></article></div>';
 }
 async function load(){
  if(loading||busy)return;loading=true;error='';const token=++epoch;if(view==='reviews')viewPage();
  try{const res=await fetch('/api/reviews',{cache:'no-store'}),data=await res.json();if(!res.ok)throw Error(data.error||'Unable to load reviews.');if(token===epoch){items=data.items;csrfToken=data.csrf;liveEnabled=!!data.liveEnabled;loaded=true;}}
  catch(e){error=String(e.message||'Unable to load reviews.');csrfToken='';}
  finally{loading=false;if(view==='reviews')viewPage();}
 }
 render=function(next=view){if(next==='reviews'){viewPage();if(!loaded&&!loading&&!busy)load();return;}previous(next);};
 root.addEventListener('change',e=>{if(view==='reviews'&&e.target.id==='reviewChoice'){selected=e.target.value;liveConsent=false;viewPage();}if(view==='reviews'&&e.target.id==='eliLiveConsent')liveConsent=e.target.checked;});
 root.addEventListener('input',e=>{if(view==='reviews'&&e.target.id==='reviewComment')comment=e.target.value;});
 root.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b||view!=='reviews')return;
  if(b.id==='reviewRefresh'){load();return;}if(b.id!=='reviewSend'||busy||!csrfToken||state.mode==='assessment')return;
  const work=current();if(!work)return;
  if(!confirm(liveConsent?'Send the selected completed work, source code, notes and comments to OpenAI for ELI feedback?':'Save the selected work to your account and receive ELI local rule-based feedback?'))return;
  busy=true;error='';notice='';viewPage();
  try{const res=await fetch('/api/mentor/review',{method:'POST',headers:{'Content-Type':'application/json','X-CWE-CSRF':csrfToken},body:JSON.stringify({kind:work.kind,workId:work.workId,title:work.title.slice(0,60),snapshot:work.snapshot,criteria:work.criteria,trainingMode:state.mode,liveConsent:!!(liveEnabled&&liveConsent),comment})});const data=await res.json();if(!res.ok)throw Error(data.error||'Unable to submit work.');comment='';liveConsent=false;notice=data.notice||'ELI feedback saved.';loaded=false;toast('ELI feedback saved.');}
  catch(e){error=String(e.message||'Unable to submit work.');}
  finally{busy=false;if(view==='reviews')viewPage();if(!loaded)load();}
 });
 logout.addEventListener('click',async()=>{if(logout.disabled)return;logout.disabled=true;try{const auth=await fetch('/api/reviews',{cache:'no-store'});if(auth.status===403){location.replace('/portal');return;}if(!auth.ok)throw Error('Could not check session.');const data=await auth.json();const response=await fetch('/logout',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf:data.csrf})});if(!response.ok)throw Error('Sign out failed.');location.replace('/portal');}catch(e){toast('Sign out failed. Try again.');logout.disabled=false;}});
})();
