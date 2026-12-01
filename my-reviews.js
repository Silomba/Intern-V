'use strict';
// Human review is separate from practice grading. Submitted snapshots are unverified until a human checks them.
(()=>{
 if(!window.CWE_ACCOUNT)return;
 const previous=render;let csrfToken='',items=[],busy=false,loading=false,loaded=false,error='',selected='',comment='',epoch=0;
 const menu=$('#reviewsNav'),logout=$('#workplaceLogout');menu.hidden=false;logout.hidden=false;
 function choices(){
  return [...MISSIONS.filter(m=>existing(m).status==='Complete'&&reviewOf(m)?.complete).map(m=>({key:'assignment:'+m.id,kind:'assignment',workId:m.id,title:m.title,snapshot:{...reviewOf(m),tests:existing(m).testsCode===reviewOf(m).code?existing(m).tests:null}})),
    ...PROJECTS.filter(p=>state.repos[p.id]?.reviews?.at(-1)?.complete).map(p=>({key:'project:'+p.id,kind:'project',workId:p.id,title:p.name,snapshot:state.repos[p.id].reviews.at(-1)}))];
 }
 function current(){return choices().find(x=>x.key===selected);}
 function viewPage(){
  view='reviews';updateChrome();$('#crumb').textContent='My reviews';
  const work=choices();if(!work.some(x=>x.key===selected))selected=work[0]?.key||'';
  const option=current();
  root.innerHTML=page('My reviews','Send completed work to a human mentor. No downloads or JSON uploads needed.','HUMAN FEEDBACK')+
   '<div class="grid2"><article class="card"><h2>Submit for review</h2>'+
   (work.length?'<div class="review-controls"><label for="reviewChoice">Completed assignment or project</label><select id="reviewChoice" '+(busy?'disabled':'')+'>'+work.map(x=>'<option value="'+esc(x.key)+'" '+(x.key===selected?'selected':'')+'>'+esc(x.workId+' · '+x.title)+'</option>').join('')+'</select><div class="review-summary"><strong>Included automatically</strong><p>Completed practice review, investigation notes, source code and test evidence where available.</p><p>Only the selected work is sent. Do not include passwords or real personal records.</p></div><label for="reviewComment">Comments for your mentor (optional)</label><textarea id="reviewComment" rows="3" maxlength="2000" '+(busy?'disabled':'')+'>'+esc(comment)+'</textarea><button class="btn primary" id="reviewSend" '+(busy||!csrfToken?'disabled':'')+'>'+(busy?'Submitting…':'Submit for review')+'</button></div>':'<div class="empty"><h3>No completed work yet</h3><p>Finish an assignment or pass a project practice review first.</p>'+btn('Continue learning','roadmap','primary')+'</div>')+
   '<p class="review-state muted" id="reviewStatus" role="status">'+esc(error|| (loading?'Loading reviews…':''))+'</p><p class="muted">Practice results are not verified qualifications. A mentor must independently assess your work.</p></article><article class="card"><div class="sectionhead"><h2>My submissions</h2><button class="btn" id="reviewRefresh" '+(loading||busy?'disabled':'')+'>Refresh</button></div><div class="review-list">'+(items.length?items.map(x=>'<div class="review-item"><h3>'+esc(x.title)+'</h3><p>'+esc(x.created)+' · '+(x.feedback.length?'Feedback received':'Awaiting mentor review')+'</p>'+x.feedback.map(f=>'<div class="note review-feedback"><strong>'+esc(f.mentor)+'</strong><p>'+esc(f.text)+'</p><small>'+esc(f.created)+'</small></div>').join('')+'</div>').join(''): '<p>'+ (loaded?'No submissions yet.':'Loading your submissions…')+'</p>')+'</div></article></div>';
 }
 async function load(){
  if(loading||busy)return;loading=true;error='';const token=++epoch;if(view==='reviews')viewPage();
  try{const res=await fetch('/api/reviews',{cache:'no-store'}),data=await res.json();if(!res.ok)throw Error(data.error||'Unable to load reviews.');if(token===epoch){items=data.items;csrfToken=data.csrf;loaded=true;}}
  catch(e){error=String(e.message||'Unable to load reviews.');csrfToken='';}
  finally{loading=false;if(view==='reviews')viewPage();}
 }
 render=function(next=view){if(next==='reviews'){viewPage();if(!loaded&&!loading&&!busy)load();return;}previous(next);};
 root.addEventListener('change',e=>{if(view==='reviews'&&e.target.id==='reviewChoice'){selected=e.target.value;viewPage();}});
 root.addEventListener('input',e=>{if(view==='reviews'&&e.target.id==='reviewComment')comment=e.target.value;});
 root.addEventListener('click',async e=>{
  const b=e.target.closest('button');if(!b||view!=='reviews')return;
  if(b.id==='reviewRefresh'){load();return;}if(b.id!=='reviewSend'||busy||!csrfToken)return;
  const work=current();if(!work)return;
  if(!confirm('Send this completed work, source code and notes to a human mentor?'))return;
  busy=true;error='';viewPage();
  try{const res=await fetch('/api/reviews',{method:'POST',headers:{'Content-Type':'application/json','X-CWE-CSRF':csrfToken},body:JSON.stringify({kind:work.kind,workId:work.workId,title:work.title.slice(0,60),snapshot:work.snapshot,comment})});const data=await res.json();if(!res.ok)throw Error(data.error||'Unable to submit work.');comment='';loaded=false;toast('Submitted for human review.');}
  catch(e){error=String(e.message||'Unable to submit work.');}
  finally{busy=false;if(view==='reviews')viewPage();if(!loaded)load();}
 });
 logout.addEventListener('click',async()=>{if(logout.disabled)return;logout.disabled=true;try{const auth=await fetch('/api/reviews',{cache:'no-store'});if(auth.status===403){location.replace('/portal');return;}if(!auth.ok)throw Error('Could not check session.');const data=await auth.json();const response=await fetch('/logout',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf:data.csrf})});if(!response.ok)throw Error('Sign out failed.');location.replace('/portal');}catch(e){toast('Sign out failed. Try again.');logout.disabled=false;}});
})();
