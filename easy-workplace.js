'use strict';
// A simpler entry point; all original engineering tools remain available.
(()=>{
 const original=render;
 const names={home:'Home',roadmap:'Learn',workspace:'My assignment',projects:'Projects',repo:'Project workspace',ai:'Help',skills:'My progress',backlog:'All assignments',inbox:'Messages',sprint:'Sprint planning',incident:'Incident lab',team:'Team & standups',library:'Handbook',portfolio:'Portfolio',settings:'Settings',interview:'Interview practice'};
 const more=new Set(['backlog','inbox','sprint','incident','team','library','portfolio','interview']);
 const nav=(label,target,extra='')=>'<button class="btn '+extra+'" data-go="'+target+'">'+label+'</button>';
 function homeScreen(){
  const done=completed().length, rec=recommend(), total=MISSIONS.length, projects=PROJECTS.filter(p=>repoDone(p)).length, allDone=done===total;
  const first=(String(state.name||'Student').trim().split(/\s+/)[0]||'Student');
  return '<section class="welcome-simple"><div><div class="eyebrow">YOUR VIRTUAL INTERNSHIP</div><h1>Welcome, '+esc(first)+'</h1><p>Learn by completing practical engineering work, one assignment at a time.</p></div><span class="simple-pill">Self-paced training</span></section>'+
   '<section class="next-step card"><div><span class="eyebrow">'+(allDone?'KEEP PRACTISING':'YOUR NEXT STEP')+'</span><h2>'+esc(rec.title)+'</h2><p>'+esc(rec.id)+' · '+esc(rec.level)+' · '+esc(TRACKS[rec.track])+'</p><p>Read the task, make your changes, run checks and submit your evidence.</p><div class="actions">'+openBtn(rec,allDone?'Review assignment':'Continue learning')+nav('See learning path','roadmap')+'</div></div><div class="step-progress"><strong>'+done+' / '+total+'</strong><p>Assignments completed</p>'+progress(percent(done,total))+'<p>'+projects+' / '+PROJECTS.length+' project reviews passed</p></div></section>'+
   '<section class="simple-section"><h2>What would you like to do?</h2><div class="simple-grid">'+[
    ['Learn','Follow the 12-week roadmap at your own pace.','roadmap','Open learning path'],
    ['Practice coding','Repair existing projects and run regression tests.','projects','Browse projects'],
    ['Get help','Ask the engineering coach or use free local guidance.','ai','Get help'],
    ['View progress','See skills, practice scores and completed work.','skills','View progress']
   ].map(([title,desc,target,label])=>'<article class="card simple-choice"><h3>'+title+'</h3><p>'+desc+'</p>'+nav(label,target)+'</article>').join('')+'</div></section>'+
   '<details class="card simple-details"><summary>Explore the full workplace</summary><p>Use these optional tools when you are ready for more realistic workplace practice.</p><div class="actions">'+[['All assignments','backlog'],['Messages & mentor','inbox'],['Sprint planning','sprint'],['Team & standups','team'],['Incident lab','incident'],['Interview practice','interview'],['Handbook','library'],['Portfolio','portfolio']].map(([label,target])=>nav(label,target)).join('')+'</div></details>'+
   '<section class="card simple-help"><h2>Save and share your work</h2><p>Practice progress is stored in this browser. Export your portfolio or back up your workspace to your account before changing devices.</p><div class="actions">'+nav('Portfolio','portfolio')+nav('Settings & backups','settings')+(window.CWE_ACCOUNT?'<a class="btn" href="/portal">Account & human reviews</a>':'')+'</div></section>';
 }
 render=function(next=view){original(next);if(view==='home'){root.innerHTML=homeScreen();if(!storageOK)root.insertAdjacentHTML('afterbegin','<div class="callout">Browser storage is unavailable. Export your work before leaving.</div>');}
  const crumb=$('#crumb');if(crumb&&names[view])crumb.textContent=names[view];
  if(more.has(view))document.getElementById('moreNav').open=true;
  if(view==='workspace'||view==='repo')root.insertAdjacentHTML('afterbegin','<div class="simple-workflow" aria-label="Suggested workflow"><strong>How to complete this task</strong><span>1. Read the brief</span><span>2. Edit or answer</span><span>3. Run checks</span><span>4. Submit or review</span></div>');
  const active=view==='repo'?'projects':view==='workspace'?'roadmap':view;document.querySelectorAll('.mobile-tabs [data-view]').forEach(b=>{b.classList.toggle('active',b.dataset.view===active);if(b.dataset.view===active)b.setAttribute('aria-current','page');else b.removeAttribute('aria-current');});
 };
 render(view);
})();
