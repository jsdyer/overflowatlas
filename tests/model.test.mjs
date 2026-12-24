import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {outletTotals,find,csv,measure} from '../web/model.mjs';
const load=p=>JSON.parse(readFileSync(new URL('../web/'+p,import.meta.url)));
const first=load('overflows.json').editions[0];
test('volume components reconcile with chart, treated volume stays separate',()=>{
  for(const r of load(first.annual.file).rows)assert.equal(measure(r,'volume'),r.runoff+r.wastewater);
});
test('outlet dates deduplicate and missing volumes are excluded',()=>{
  const rows=[['2025-06-07','Pumped',[[121,800]]],['2025-06-07','Gravity',[[121,null]]],['2024-03-04',null,[]]];
  assert.deepEqual(outletTotals({rows},121),[{year:'2025',days:1,unknown:1,m3:800},{year:'2024',days:null,unknown:null,m3:null}]);
});
test('unknown and zero are distinct, arbitrary cities and accents work',()=>{
  const rows=load(first.federal.file).rows;
  assert.equal(find(rows,'Abercorn','Quebec','2019')[0][7],null);
  assert.equal(find(rows,'Abercorn','Quebec','2020')[0][7],0);
  assert.equal(find(rows,'montréal','','2024').length,find(rows,'montreal','','2024').length);
  assert.ok(find(rows,'Regina','Saskatchewan','2025').length);
  assert.equal(csv([['=A1',null,0]]),`"'=A1","","0"`);
});
