'use strict';
const file=document.querySelector('#evidenceFile');
if(file)file.addEventListener('change',async()=>{const f=file.files[0];if(!f)return;if(f.size>2*1024*1024){alert('Choose a JSON export under 2 MB.');return}try{const text=await f.text();JSON.parse(text);document.querySelector('#evidenceText').value=text}catch{alert('Choose a valid JSON evidence export.')}});

// Finish OAuth on the same-origin document so the strict session cookie is available.
if(document.querySelector('#googleContinue'))location.replace('/workplace');
