const fs=require('fs'), vm=require('vm'), assert=require('assert');
const path=require('path').join(__dirname,'..','web')+require('path').sep;
const elements=new Map();function get(s){if(!elements.has(s))elements.set(s,{innerHTML:'',textContent:'',value:'',classList:{toggle(){},add(){},remove(){}},addEventListener(){},insertAdjacentHTML(){},focus(){}});return elements.get(s)}
let stored={}; const context=vm.createContext({console,document:{querySelector:get,querySelectorAll:()=>[],addEventListener(){},createElement(){return {click(){}}}},localStorage:{getItem:k=>stored[k],setItem:(k,v)=>stored[k]=v},window:{scrollTo(){}},setTimeout:()=>1,clearTimeout(){},Date,Blob,URL,confirm:()=>true});
vm.runInContext(fs.readFileSync(path+'missions.js','utf8'),context);vm.runInContext(fs.readFileSync(path+'app.js','utf8'),context);
function evaluate(code){return vm.runInContext(code,context)}
assert.equal(evaluate('MISSIONS.length'),24);assert.equal(evaluate('new Set(MISSIONS.map(m=>m.id)).size'),24);
assert(evaluate('MISSIONS.every(m=>m.options.length===3&&m.correct>=0&&m.correct<3&&m.criteria.every(c=>{new RegExp(c);return true}))'));
const testReport=evaluate(`MISSIONS.filter(m=>m.tests).map(m=>{const solve=new Function(m.solution+'\\n;return '+m.fn)();return {id:m.id,passed:m.tests.filter(t=>{const args=JSON.parse(JSON.stringify(t.args));const before=JSON.stringify(args);return JSON.stringify(solve(...args))===JSON.stringify(t.expected)&&before===JSON.stringify(args)}).length,total:m.tests.length}})`);
assert(testReport.every(r=>r.passed===r.total));console.log('Reference implementations:',JSON.stringify(testReport));
for(const v of ['home','backlog','workspace','team','skills','library','portfolio','settings']){evaluate(`render('${v}')`);assert(get('#content').innerHTML.length>100)}
evaluate(`openMission('ENG-103'); {const m=mission('ENG-103'),r=record(m);r.code=m.solution;r.testsCode=r.code;r.tests=m.tests.map(t=>({label:t.label,pass:true}));r.choice=m.correct;r.notes='The seat capacity must be a positive integer; prerequisite is required, duplicate enrollment is rejected. Zero is a boundary case.';}`);evaluate('submit()');assert.equal(evaluate("record(mission('ENG-103')).status"),'Complete');assert.equal(evaluate("reviewOf(mission('ENG-103')).score"),100);assert.equal(evaluate('completed().length'),1);assert(stored['cwe-internship-v2']);
evaluate(`{const m=mission('ENG-103'),r=record(m);r.choice=0;r.solutionSeen=true;}submit()`);assert.equal(evaluate("record(mission('ENG-103')).status"),'Needs revision');assert(evaluate("reviewOf(mission('ENG-103')).assisted"));
console.log('PASS: mission integrity, model code tests, 8 views, submission scoring, revision, local persistence (mocked browser APIs).');
