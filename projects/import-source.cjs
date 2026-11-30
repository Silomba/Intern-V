// Apply a browser JSON export to the corresponding bundled training repo.
const fs=require('node:fs'),path=require('node:path');
if(!process.argv[2]){console.error('Usage: node projects/import-source.cjs path/to/export.json');process.exit(1)}
const data=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
if(!['campusflow','tradeflow','medicore','fincore','logitrack'].includes(data.project))throw Error('Unknown project');
const dir=path.join(__dirname,data.project),files=JSON.parse(fs.readFileSync(path.join(dir,'manifest.json'),'utf8'));
if(!data.files||Object.keys(data.files).length!==files.length||files.some(f=>typeof data.files[f]!=='string'||data.files[f].length>100000))throw Error('Invalid source export');
for(const f of files)fs.writeFileSync(path.join(dir,f),data.files[f]+'\n');console.log('Updated '+dir+'. Review the changes before running any code.');
