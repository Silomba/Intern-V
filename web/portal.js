'use strict';
const file=document.querySelector('#evidenceFile');
if(file)file.addEventListener('change',async()=>{const f=file.files[0];if(!f)return;if(f.size>2*1024*1024){alert('Choose a JSON export under 2 MB.');return}try{const text=await f.text();JSON.parse(text);document.querySelector('#evidenceText').value=text}catch{alert('Choose a valid JSON evidence export.')}});

// Finish OAuth on the same-origin document so the strict session cookie is available.
if(document.querySelector('#googleContinue'))location.replace('/workplace');

// Show immediate feedback without replacing the browser's native secure POST.
const recoveryForm=document.querySelector('form[data-email-submit]');
if(recoveryForm){recoveryForm.addEventListener('submit',()=>{const status=document.querySelector('#recovery-send-status');if(status)status.textContent='Sending verification code…';});}
