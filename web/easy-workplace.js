'use strict';
// A simpler entry point; all original engineering tools remain available.
(()=>{
 const original=render;
 const names={home:'Home',roadmap:'Learn',workspace:'My assignment',projects:'Projects',repo:'Project workspace','ai-tools':'AI Tools',ai:'AI Mentor',reviews:'AI Code Review',skills:'My progress',backlog:'Assignments',inbox:'Messages',sprint:'Sprint planning',incident:'Incident lab',team:'Team & standups',library:'Handbook',portfolio:'Portfolio',settings:'Settings',interview:'Technical interview'};
 const more=new Set(['inbox','sprint','incident','team','library','portfolio']);
 const nav=(label,target,extra='')=>'<button class="btn '+extra+'" data-go="'+target+'">'+label+'</button>';
 const studyLinks=[
  ['Learning path','roadmap'],['Study library','/my-library'],['AI tools','ai-tools'],['Interview practice','interview']
 ];
 const teamLinks=[
  ['Team messages','inbox'],['Sprint planning','sprint'],['Team & standups','team'],['Incident lab','incident'],['Handbook','library'],['Portfolio','portfolio']
 ];
 function homeTools(title,id,links,extra=''){
  return `<details class="card home-extra" id="${id}"><summary>${title}</summary><div class="home-links">${links.map(([label,target])=>
    target.startsWith('/')?`<a class="btn" href="${target}">${label}</a>`:nav(label,target)).join('')}${extra}</div></details>`;
 }
 function homeScreen(){
  const done=completed().length, total=MISSIONS.length, rec=recommend(), nextStatus=status(rec);
  const allDone=done===total, revising=nextStatus==='Needs revision', active=nextStatus==='In progress';
  const label=allDone?'Review assignment':revising?'Revise assignment':active?'Continue assignment':'Start new assignment';
  const heading=allDone?'Internship complete':revising?'Needs revision':active?'Assignment in progress':done?'Next assignment':'First assignment';
  const hint=allDone?'Revisit your final assignment or browse the full list.':
   revising?'Read your feedback, update your work, and submit it again.':
   active?'Pick up where you left off and submit your work for feedback.':
   rec.starter?'Read the brief, write and test your code, then submit your work.':'Read the brief, work through the task, then submit your answer for feedback.';
  const first=String(state.name||'Student').trim().split(/\s+/)[0]||'Student';
  return `<div class="internship-home">
   <div class="home-heading"><h1>Welcome, ${esc(first)}</h1><p class="muted">Your virtual software engineering internship</p></div>
   <section class="card home-next" aria-labelledby="homeAssignmentTitle">
    <div class="eyebrow">${heading}</div><h2 id="homeAssignmentTitle">${esc(rec.title)}</h2>
    <p class="home-assignment-meta muted">${esc(rec.level)} · About ${esc(rec.minutes)} min</p>
    <p class="home-assignment-hint">${hint}</p>
    <div class="actions home-next-actions">${openBtn(rec,label)}${nav('All assignments','backlog')}</div>
   </section>
   <section class="card home-progress" aria-label="Internship progress">
    <div><p><strong>${done} of ${total}</strong> assignments complete</p>
    <div class="assignment-progress-track" role="progressbar" aria-label="Assignments completed" aria-valuemin="0" aria-valuenow="${done}" aria-valuemax="${total}" aria-valuetext="${done} of ${total} assignments complete">
     ${done>0?`<span class="assignment-progress-fill" style="width:${100*done/total}%"></span>`:''}
    </div></div>
    ${nav('View progress','skills')}
   </section>
   <section class="home-tools" aria-labelledby="homeToolsTitle"><h2 id="homeToolsTitle">More to explore</h2>
    ${homeTools('Study & practice','homeStudy',studyLinks,'<button class="btn" type="button" data-home-guide>Quick start guide</button>')}
    ${homeTools('Team tools','homeTeam',teamLinks)}
   </section>
  </div>`;
 }
 const aiViews=new Set(['ai','reviews','interview']);let aiTestStatus=null,aiStatusPending=false;
 async function readAIStatus(){
  if(!window.CWE_ACCOUNT||aiStatusPending)return;
  aiStatusPending=true;
  try{const res=await fetch('/api/ai/status',{cache:'no-store',credentials:'same-origin'});aiTestStatus=res.ok?await res.json():null;}catch{aiTestStatus=null;}
  finally{aiStatusPending=false;const el=$('#aiDeveloperStatus');if(view==='ai-tools'&&el){el.textContent=aiTestStatus?.developerMode?'Developer Mode active for your account · App AI request quotas bypassed. Provider limits still apply.':'Standard AI request limits apply.';const providerEl=$('#aiProviderStatus');if(providerEl)providerEl.textContent=aiTestStatus?.enabled?(aiTestStatus.providerName||'OpenAI')+' · '+(aiTestStatus.model||'Configured model')+' · Configured, not yet tested':(aiTestStatus?.configurationError||'Live provider unavailable');}}
 }
 function aiTools(){
  const tools=[
   ['AI Mentor','Choose an assignment, project or incident and get progressive hints from AI without receiving a complete solution.','ai','Open mentor'],
   ['Technical Interview','Practise computer science and software engineering interviews. Live AI generates questions and follow-ups; a question bank is available offline.','interview','Start interview'],
   ['AI Code Review','Request feedback on a submitted revision, investigate evidence-linked findings and improve your implementation.','reviews','Open code review']
  ];
  return page('AI Tools','Your engineering AI features in one place. Choose the tool that matches your current task.','AI / ENGINEERING ASSISTANCE')+
   '<div class="ai-hub-grid">'+tools.map(([title,desc,target,label])=>'<article class="card ai-hub-card"><h2>'+title+'</h2><details class="ux-detail"><summary>About this tool</summary><p>'+desc+'</p></details>'+
    (target==='reviews'&&!window.CWE_ACCOUNT?'<p class="muted">Sign in to your Intern-V account to save and request reviews.</p>':nav(label,target,'primary'))+'</article>').join('')+'</div>'+
   '<div class="note ai-hub-note"><p id="aiProviderStatus">'+(aiTestStatus?.enabled?esc((aiTestStatus.providerName||'OpenAI')+' · '+(aiTestStatus.model||'Configured model')):'Checking live provider…')+'</p><strong id="aiDeveloperStatus">'+(aiTestStatus?.developerMode?'Developer Mode active for your account · App AI request quotas bypassed. Provider limits still apply.':'Standard AI request limits apply.')+'</strong><details class="ux-detail"><summary>Availability & limitations</summary><p>Live AI requires a configured provider and available quota. Offline guidance and question banks are labelled separately. AI assistance is restricted in independent assessment mode.</p></details></div>';
 }
 render=function(next=view){
  if(next==='ai-tools'){view=next;updateChrome();root.innerHTML=aiTools();readAIStatus();}
  else if(next==='reviews'&&!window.CWE_ACCOUNT){view='ai-tools';updateChrome();root.innerHTML=aiTools();toast('Sign in to access AI Code Review.');}
  else original(next);
  if(view==='home'){root.innerHTML=homeScreen();if(!storageOK)root.insertAdjacentHTML('afterbegin','<div class="callout">Browser storage is unavailable. Export your work before leaving.</div>');}
  const crumb=$('#crumb');if(crumb&&names[view])crumb.textContent=names[view];
  if(more.has(view))document.getElementById('moreNav').open=true;
  if(view==='workspace'||view==='repo')root.insertAdjacentHTML('afterbegin','<details class="ux-detail workflow-guide"><summary>How to complete this task</summary><ol><li>Read the brief</li><li>Edit or answer</li><li>Run checks</li><li>Submit or review</li></ol></details>');
  const active=aiViews.has(view)?'ai-tools':view==='repo'?'projects':view==='workspace'?'backlog':view;
  document.querySelectorAll('.sidebar [data-view],.mobile-tabs [data-go]').forEach(b=>{
   const current=(b.dataset.go||b.dataset.view)===active;
   b.classList.toggle('active',current);if(current)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');
  });
 };
 // Keep the compact header and mobile navigation in sync with the existing app.
 const sidebar=$('#sidebar'), menu=$('#menu'), scrim=$('#navScrim'), account=$('#headerAccount');
 function syncMenu(){const open=sidebar.classList.contains('open')&&window.matchMedia('(max-width:760px)').matches;menu.setAttribute('aria-expanded',String(open));scrim.hidden=!open;}
 const closeMenu=()=>{sidebar.classList.remove('open');syncMenu();};
 new MutationObserver(syncMenu).observe(sidebar,{attributes:true,attributeFilter:['class']});
 scrim.addEventListener('click',()=>{closeMenu();menu.focus();});
 menu.addEventListener('click',()=>{account.open=false;});
 window.addEventListener('resize',()=>{if(!window.matchMedia('(max-width:760px)').matches)closeMenu();});
 document.addEventListener('click',e=>{if(e.target.closest('[data-home-guide]'))$('#replayTour').click();});
 document.addEventListener('click',e=>{if(account.open&&!account.contains(e.target))account.open=false;if(account.contains(e.target)&&e.target.closest('button'))account.open=false;});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(account.open){account.open=false;account.querySelector('summary').focus();}else if(sidebar.classList.contains('open')){closeMenu();menu.focus();}}});
 if(window.CWE_ACCOUNT?.cloud)$('#headerProfile').hidden=false;
 if(window.CWE_ACCOUNT){$('#headerSignOut').hidden=false;$('#headerSignOut').addEventListener('click',()=>$('#workplaceLogout').click());}
 render(view);syncMenu();
})();
