'use strict';
(()=>{
 const doc=document, key='intern-v-theme';
 let theme='light';try{theme=localStorage.getItem(key)==='dark'?'dark':'light'}catch{}
 const apply=()=>{doc.documentElement.dataset.theme=theme;for(const b of doc.querySelectorAll('[data-iv-theme]')){b.textContent=theme==='dark'?'Light mode':'Dark mode';b.setAttribute('aria-pressed',String(theme==='dark'))}};
 const button=(label,fn)=>{const b=doc.createElement('button');b.type='button';b.className='btn';b.textContent=label;b.addEventListener('click',fn);return b};
 const host=doc.querySelector('.account-popover')||doc.querySelector('.topright');
 if(host){const b=button('',()=>{theme=theme==='dark'?'light':'dark';try{localStorage.setItem(key,theme)}catch{}apply()});b.dataset.ivTheme='1';host.append(b)}apply();
 for(const form of doc.querySelectorAll('form[method="post"]')){
   // Keep account closure on the native form submission path; do not disable its submitter during navigation.
   if(form.hasAttribute('data-account-action'))continue;
   let submitting=false;
   form.addEventListener('submit',e=>{if(submitting){e.preventDefault();return}submitting=true;const b=e.submitter;if(b){setTimeout(()=>{b.disabled=true;b.setAttribute('aria-busy','true');b.textContent='Working…'},0)}});
   window.addEventListener('pageshow',e=>{if(e.persisted){submitting=false;for(const b of form.querySelectorAll('[aria-busy=true]')){b.disabled=false;b.removeAttribute('aria-busy');} }});
 }
 const root=doc.querySelector('#content');
 if(!root)return;
 const enhance=()=>{
  const editor=root.querySelector('#repoCode');
  if(!editor||editor.dataset.ivEnhanced)return;editor.dataset.ivEnhanced='1';
  const bar=doc.createElement('div');bar.className='iv-editor-tools';const status=doc.createElement('span');status.setAttribute('role','status');
  const update=()=>{const before=editor.value.slice(0,editor.selectionStart);const lines=before.split('\n');status.textContent='Ln '+lines.length+', Col '+(lines.at(-1).length+1)+' · '+editor.value.split('\n').length+' lines'};
  const indent=()=>{const a=editor.selectionStart,b=editor.selectionEnd;editor.setRangeText('  ',a,b,'end');editor.dispatchEvent(new Event('input',{bubbles:true}));editor.focus();update()};
  const wrap=button('Toggle wrapping',()=>{editor.wrap=editor.wrap==='off'?'soft':'off';editor.classList.toggle('iv-nowrap',editor.wrap==='off');editor.focus()});
  bar.append(status,button('Insert indent',indent),wrap,button('Run tests',()=>root.querySelector('[data-work="repotest"]')?.click()));editor.before(bar);
  for(const name of ['input','click','keyup','select'])editor.addEventListener(name,update);
  update();
  const terminal=doc.createElement('details');terminal.className='iv-terminal';const summary=doc.createElement('summary');summary.textContent='Practice terminal (simulation)';const output=doc.createElement('pre');output.className='terminal';output.textContent='Type help to list commands.';output.setAttribute('role','status');
  const input=doc.createElement('input');input.type='text';input.className='field';input.placeholder='help';input.setAttribute('aria-label','Practice terminal command');input.maxLength=80;
  const run=()=>{const cmd=input.value.trim().toLowerCase();input.value='';if(cmd==='help')output.textContent='help, ls, git status, npm test, clear';else if(cmd==='ls')output.textContent=[...root.querySelectorAll('.ide-files button')].map(b=>b.textContent).join('\n');else if(cmd==='git status')output.textContent=root.querySelector('.workstrip')?.innerText||'No repository selected';else if(cmd==='npm test'){root.querySelector('[data-work="repotest"]')?.click();}else if(cmd==='clear')output.textContent='';else output.textContent='Unsupported command. No shell or server execution.'};
  input.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();run()}});terminal.append(summary,output,input,button('Run command',run));editor.parentElement.append(terminal);
 };
 new MutationObserver(enhance).observe(root,{childList:true,subtree:true});enhance();
 if(window.CWE_ACCOUNT?.cloud)fetch('/api/announcement',{credentials:'same-origin',cache:'no-store'}).then(r=>r.ok?r.json():null).then(data=>{if(!data?.message)return;const note=doc.createElement('aside');note.className='iv-announcement';note.setAttribute('role','status');note.textContent=data.message;root.before(note)}).catch(()=>{});
})();
