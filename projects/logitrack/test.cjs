const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict');
const files=JSON.parse(fs.readFileSync(path.join(__dirname,'manifest.json'),'utf8')); const tests=JSON.parse(fs.readFileSync(path.join(__dirname,'cases.json'),'utf8'));
const run=new Function(files.map(f=>fs.readFileSync(path.join(__dirname,f),'utf8')).join('\n')+'\nreturn handleRequest;')();
if(process.argv[2]==='preview'){console.log(JSON.stringify(run(tests[0].args[0]),null,2));process.exit(0)}
let passed=0;for(const t of tests){try{assert.deepStrictEqual(run(...JSON.parse(JSON.stringify(t.args))),t.expected);console.log('PASS '+t.label);passed++}catch(e){console.log('FAIL '+t.label+'\n'+e.message)}}console.log(`${passed}/${tests.length} passed`);process.exitCode=passed===tests.length?0:1;
