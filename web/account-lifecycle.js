'use strict';
(()=>{
 function keys(uid){if(!/^\d+$/.test(String(uid)))return [];const base='cwe-internship-v2::'+uid,lib='iv-library-v1:'+uid;return Object.keys(localStorage).filter(k=>k===base||k.startsWith(base+'::')||k===lib);}
 const clear=document.getElementById('closureLocal');if(clear){try{for(const k of keys(clear.dataset.user))localStorage.removeItem(k);clear.textContent='This browser’s saved progress and library have been cleared. Close other Intern-V tabs and clear site data on other devices.';}catch{clear.textContent='Local storage could not be cleared. Use your browser’s site-data settings.';}}
 for(const b of document.querySelectorAll('[data-account-export]'))b.addEventListener('click',()=>{try{const data={};for(const k of keys(b.dataset.user))data[k]=localStorage.getItem(k);const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='intern-v-local-export.json';document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch{alert('Could not export browser data. Use the browser’s storage controls.');}});
})();
