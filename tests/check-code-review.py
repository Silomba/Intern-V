"""Offline report contract tests; no DB or network."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend import eli_mentor
data={'kind':'assignment','title':'Synthetic','snapshot':{'complete':False,'code':'function f(){\n  return true;\n}','notes':'A short note','tests':[{'label':'Boundary','pass':False,'error':'Expected false'}]}}
report={'summary':'Boundary failure','verdict':'changes_requested','findings':[{'category':'correctness','severity':'major','title':'Unconditional result','file':'assignment.js','line':2,'evidence':'return true;','recommendation':'Investigate the boundary condition.'}],'next_step':'Run the boundary test.'}
assert eli_mentor.unpack(eli_mentor.pack(report,data))==report
for patch in ({'file':'invented.js'},{'line':99},{'evidence':'not in code'}):
    invalid={**report,'findings':[{**report['findings'][0],**patch}]}
    try:eli_mentor.pack(invalid,data);raise AssertionError('Invalid citation accepted')
    except ValueError:pass
local=eli_mentor.unpack(eli_mentor.local_report(data))
assert local['verdict']=='changes_requested' and local['findings'][0]['category']=='testing'
assert 'not a live AI review' in local['summary']
print('PASS: structured review, validated evidence locations, offline findings')
