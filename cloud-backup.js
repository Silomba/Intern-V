'use strict';
// Opt-in, conflict-safe backups. Never overwrite a newer device snapshot automatically.
(()=>{
 if(!window.CWE_ACCOUNT?.cloud)return;
 const previous=render, pref=KEY+'::cloud-auto-v1';
 let busy=false, auto=false, version=null, lastRaw='', message='';
 try{auto=localStorage.getItem(pref)==='on'}catch{}
 function show(msg){message=msg;const el=$('#cloudStatus');if(el)el.textContent=msg}
 function setAuto(on){auto=on;try{localStorage.setItem(pref,on?'on':'off')}catch{}const el=$('#autoCloud');if(el)el.checked=on}
 async function auth(){const res=await fetch('/api/ai/status',{cache:'no-store'});if(!res.ok)throw Error('Sign in again.');return (await res.json()).csrf}
 async function get(){const res=await fetch('/api/backup',{cache:'no-store'});const data=await res.json();if(!res.ok)throw Error(data.error||'Backup unavailable.');return data}
 async function put(raw,conditional){const headers={'Content-Type':'application/json','X-CWE-CSRF':await auth()};if(conditional)headers['X-CWE-Backup-Version']=version===null?'none':String(version);const res=await fetch('/api/backup',{method:'POST',headers,body:raw});const result=await res.json();if(!res.ok){const e=Error(result.error||'Backup failed.');e.conflict=res.status===409;throw e}version=result.updated;lastRaw=raw;show('Saved '+new Date(version*1000).toLocaleString());}
 async function initialize(){if(busy||!auto)return;busy=true;try{const remote=await get();const raw=JSON.stringify(state);if(remote.snapshot&&JSON.stringify(remote.snapshot)!==raw){setAuto(false);show('Cloud progress differs from this device. Restore it or save a manual backup before enabling automatic backup.');return}version=remote.updated??null;lastRaw=remote.snapshot?raw:'';show('Automatic backup is on. Changes are checked once a minute.')}catch(e){setAuto(false);show(String(e.message))}finally{busy=false}}
 async function tick(){if(!auto||busy)return;const raw=JSON.stringify(state);if(raw===lastRaw)return;busy=true;try{await put(raw,true)}catch(e){if(e.conflict)setAuto(false);show(String(e.message))}finally{busy=false}}
 render=function(next=view){previous(next);if(view==='settings')root.insertAdjacentHTML('afterbegin', '<article class="card" style="margin-bottom:16px"><h2>Save your progress</h2><p>Keep a private account backup of your code, notes and practice history. Automatic backup is optional and will stop if another device has saved newer work. Never include passwords or personal records.</p><label class="option"><input id="autoCloud" type="checkbox" '+(auto?'checked':'')+'> Automatically back up changes</label><div class="actions"><button class="btn primary" data-cloud="save">Back up now</button><button class="btn" data-cloud="restore">Restore cloud backup</button></div><p id="cloudStatus" role="status">'+esc(message)+'</p></article>');};
 root.addEventListener('change',async e=>{if(e.target.id!=='autoCloud')return;if(!e.target.checked){setAuto(false);show('Automatic backup is off.');return}if(!confirm('Enable automatic cloud backup of your practice code, notes and progress?')){setAuto(false);return}setAuto(true);await initialize()});
 root.addEventListener('click',async e=>{const cmd=e.target.closest('[data-cloud]')?.dataset.cloud;if(!cmd||busy)return;
  if(!confirm(cmd==='save'?'Replace your cloud backup with this device’s current progress?':'Restore your cloud backup? This replaces current browser progress. Export first if needed.'))return;
  busy=true;show('Working…');try{if(cmd==='save'){await put(JSON.stringify(state),false);toast('Cloud backup saved.')}else{const result=await get();if(!result.snapshot)throw Error('No cloud backup exists yet.');localStorage.setItem(KEY,JSON.stringify(result.snapshot));location.reload()}}catch(e){show(String(e.message));toast('Cloud backup could not complete.')}finally{busy=false}});
 if(auto)initialize();setInterval(tick,60000);
})();
