'use strict';
// Explicit, account-linked snapshot transfers: never overwrite drafts silently.
(()=>{
 if(!window.CWE_ACCOUNT?.cloud)return;
 const previous=render;let busy=false;
 render=function(next=view){previous(next);if(view==='settings')root.insertAdjacentHTML('afterbegin',`<article class="card" style="margin-bottom:16px"><h2>Cloud progress backup</h2><p>Save your current workspace to your account or restore the latest backup on another device. This is manual, not automatic sync. Backups contain your source code, notes and practice history. Do not include secrets or personal records.</p><div class="actions"><button class="btn primary" data-cloud="save">Back up current progress</button><button class="btn" data-cloud="restore">Restore cloud backup</button></div><p id="cloudStatus" role="status"></p></article>`);};
 root.addEventListener('click',async e=>{
  const cmd=e.target.closest('[data-cloud]')?.dataset.cloud;if(!cmd||busy)return;
  if(!confirm(cmd==='save'?'Replace your previous cloud backup with this browser’s current progress?':'Restore your cloud backup? This will replace the current browser’s internship progress. Export your portfolio first if needed.'))return;
  busy=true;let status=$('#cloudStatus');if(status)status.textContent='Working…';
  try{
   const auth=await fetch('/api/ai/status',{cache:'no-store'});if(!auth.ok)throw Error('Sign in again.');const {csrf}=await auth.json();
   if(cmd==='save'){
    const res=await fetch('/api/backup',{method:'POST',headers:{'Content-Type':'application/json','X-CWE-CSRF':csrf},body:JSON.stringify(state)});const result=await res.json();if(!res.ok)throw Error(result.error||'Backup failed.');toast('Cloud backup saved.');if(status)status.textContent='Saved '+new Date(result.updated*1000).toLocaleString();
   }else{
    const res=await fetch('/api/backup',{cache:'no-store'});const result=await res.json();if(!res.ok)throw Error(result.error||'Restore failed.');if(!result.snapshot)throw Error('No backup exists yet.');
    const raw=JSON.stringify(result.snapshot);localStorage.setItem(KEY,raw);location.reload();
   }
  }catch(ex){if(status)status.textContent=String(ex.message||'Backup unavailable.');toast('Cloud backup operation could not complete.');}finally{busy=false;}
 });
})();
