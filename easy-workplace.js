'use strict';
// A simpler entry point; all original engineering tools remain available.
(()=>{
 const original=render;
 const names={home:'Home',roadmap:'Learn',workspace:'My assignment',projects:'Projects',repo:'Project workspace','ai-tools':'AI Tools',ai:'AI Mentor',reviews:'AI Code Review',skills:'My progress',backlog:'All assignments',inbox:'Messages',sprint:'Sprint planning',incident:'Incident lab',team:'Team & standups',library:'Handbook',portfolio:'Portfolio',settings:'Settings',interview:'Technical interview'};
 const more=new Set(['backlog','inbox','sprint','incident','team','library','portfolio']);
 const nav=(label,target,extra='')=>'<button class="btn '+extra+'" data-go="'+target+'">'+label+'</button>';
 function homeScreen(){
  const done=completed().length, rec=recommend(), total=MISSIONS.length, projects=PROJECTS.filter(p=>repoDone(p)).length, allDone=done===total;
  const first=(String(state.name||'Student').trim().split(/\s+/)[0]||'Student');
  return '<section class="welcome-simple"><div><div class="eyebrow">YOUR VIRTUAL INTERNSHIP</div><h1>Welcome, '+esc(first)+'</h1><p>Learn by completing practical engineering work, one assignment at a time.</p></div><span class="simple-pill">Self-paced training</span></section>'+
   '<section class="next-step card"><div><span class="eyebrow">'+(allDone?'KEEP PRACTISING':'YOUR NEXT STEP')+'</span><h2>'+esc(rec.title)+'</h2><p>'+esc(rec.id)+' · '+esc(rec.level)+' · '+esc(TRACKS[rec.track])+'</p><p>Read the task, make your changes, run checks and submit your evidence.</p><div class="actions">'+openBtn(rec,allDone?'Review assignment':'Continue learning')+nav('See learning path','roadmap')+'</div></div><div class="step-progress"><strong>'+done+' / '+total+'</strong><p>Assignments completed</p>'+progress(percent(done,total))+'<p>'+projects+' / '+PROJECTS.length+' project reviews passed</p></div></section>'+
   '<section class="simple-section"><h2>What would you like to do?</h2><div class="simple-grid">'+[
    ['Learn','Follow the 12-week roadmap at your own pace.','roadmap','Open learning path'],
    ['Practice coding','Repair existing projects and run regression tests.','projects','Browse projects'],
    ['AI Tools','Access ELI mentoring, technical interviews and code reviews.','ai-tools','Explore AI tools'],
    ['View progress','See skills, practice scores and completed work.','skills','View progress']
   ].map(([title,desc,target,label])=>'<article class="card simple-choice"><h3>'+title+'</h3><p>'+desc+'</p>'+nav(label,target)+'</article>').join('')+'</div></section>'+
   '<details class="card simple-details"><summary>Explore the full workplace</summary><p>Use these optional tools when you are ready for more realistic workplace practice.</p><div class="actions">'+[['All assignments','backlog'],['Team messages','inbox'],['Sprint planning','sprint'],['Team & standups','team'],['Incident lab','incident'],['Handbook','library'],['Portfolio','portfolio']].map(([label,target])=>nav(label,target)).join('')+'</div></details>'+
   '<section class="card simple-help"><h2>Save and share your work</h2><p>Practice progress is stored in this browser. Export your portfolio or back up your workspace to your account before changing devices.</p><div class="actions">'+nav('Portfolio','portfolio')+nav('Settings & backups','settings')+'</div></section>';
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
   ['AI Mentor','Choose an assignment, project or incident and get progressive hints from ELI without receiving a complete solution.','ai','Open mentor'],
   ['Technical Interview','Practise computer science and software engineering interviews. Live ELI generates questions and follow-ups; a question bank is available offline.','interview','Start interview'],
   ['AI Code Review','Request feedback on a submitted revision, investigate evidence-linked findings and improve your implementation.','reviews','Open code review']
  ];
  return page('AI Tools','Your engineering AI features in one place. Choose the tool that matches your current task.','ELI / ENGINEERING ASSISTANCE')+
   '<div class="ai-hub-grid">'+tools.map(([title,desc,target,label])=>'<article class="card ai-hub-card"><h2>'+title+'</h2><p>'+desc+'</p>'+
    (target==='reviews'&&!window.CWE_ACCOUNT?'<p class="muted">Sign in to your Intern-V account to save and request reviews.</p>':nav(label,target,'primary'))+'</article>').join('')+'</div>'+
   '<div class="note ai-hub-note"><p id="aiProviderStatus">'+(aiTestStatus?.enabled?esc((aiTestStatus.providerName||'OpenAI')+' · '+(aiTestStatus.model||'Configured model')):'Checking live provider…')+'</p><strong id="aiDeveloperStatus">'+(aiTestStatus?.developerMode?'Developer Mode active for your account · App AI request quotas bypassed. Provider limits still apply.':'Standard AI request limits apply.')+'</strong><p>Live AI requires a configured provider and available quota. Offline guidance and question banks are labelled separately. AI assistance is restricted in independent assessment mode.</p></div>';
 }
 render=function(next=view){
  if(next==='ai-tools'){view=next;updateChrome();root.innerHTML=aiTools();readAIStatus();}
  else if(next==='reviews'&&!window.CWE_ACCOUNT){view='ai-tools';updateChrome();root.innerHTML=aiTools();toast('Sign in to access AI Code Review.');}
  else original(next);
  if(view==='settings'&&window.CWE_ACCOUNT?.cloud)root.insertAdjacentHTML('afterbegin','<article class="card" style="margin-bottom:16px"><h2>Account security</h2><p>Manage your verified recovery email and password recovery options.</p><a class="btn" href="/account-security">Account security</a></article>');
  if(view==='home'){root.innerHTML=homeScreen();if(!storageOK)root.insertAdjacentHTML('afterbegin','<div class="callout">Browser storage is unavailable. Export your work before leaving.</div>');}
  const crumb=$('#crumb');if(crumb&&names[view])crumb.textContent=names[view];
  if(more.has(view))document.getElementById('moreNav').open=true;
  if(view==='workspace'||view==='repo')root.insertAdjacentHTML('afterbegin','<div class="simple-workflow" aria-label="Suggested workflow"><strong>How to complete this task</strong><span>1. Read the brief</span><span>2. Edit or answer</span><span>3. Run checks</span><span>4. Submit or review</span></div>');
  const active=aiViews.has(view)?'ai-tools':view==='repo'?'projects':view==='workspace'?'roadmap':view;document.querySelectorAll('.mobile-tabs [data-go]').forEach(b=>{b.classList.toggle('active',b.dataset.go===active);if(b.dataset.go===active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});
 };
 // Keep the compact header and mobile navigation in sync with the existing app.
 const sidebar=$('#sidebar'), menu=$('#menu'), scrim=$('#navScrim'), account=$('#headerAccount');
 function syncMenu(){const open=sidebar.classList.contains('open')&&window.matchMedia('(max-width:760px)').matches;menu.setAttribute('aria-expanded',String(open));scrim.hidden=!open;}
 const closeMenu=()=>{sidebar.classList.remove('open');syncMenu();};
 new MutationObserver(syncMenu).observe(sidebar,{attributes:true,attributeFilter:['class']});
 scrim.addEventListener('click',()=>{closeMenu();menu.focus();});
 menu.addEventListener('click',()=>{account.open=false;});
 window.addEventListener('resize',()=>{if(!window.matchMedia('(max-width:760px)').matches)closeMenu();});
 document.addEventListener('click',e=>{if(account.open&&!account.contains(e.target))account.open=false;if(account.contains(e.target)&&e.target.closest('button'))account.open=false;});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){if(account.open){account.open=false;account.querySelector('summary').focus();}else if(sidebar.classList.contains('open')){closeMenu();menu.focus();}}});
 if(window.CWE_ACCOUNT){$('#headerSignOut').hidden=false;$('#headerSignOut').addEventListener('click',()=>$('#workplaceLogout').click());}
 render(view);syncMenu();
})();
