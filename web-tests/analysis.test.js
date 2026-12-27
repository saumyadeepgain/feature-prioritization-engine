const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const S = require('../web/analysis');
const csv = fs.readFileSync(__dirname+'/../web/funnel.csv','utf8');
const header = csv.split('\n')[0]+'\n';

test('sample matches the source funnel and the downloadable CSV',()=>{
  assert.equal(csv.trim(),S.sample);
  const n=S.sum(S.read(csv));
  assert.deepEqual(n,[15000,9303,4793,2375]);
  assert.equal(Math.round(S.opportunity(n,1,3)),138);
  assert.equal(S.rate(0,0),null);
});
test('BigQuery style aggregate with header, case and whitespace',()=>{
  assert.deepEqual(S.read('\uFEFF'+header.toUpperCase()+'"Other", 12, 4, 1, 0\r\n')[0],{name:'Other',n:[12,4,1,0]});
});
test('reject invalid rows and non-aggregated data',()=>{
  for(const row of ['','x,1,2,0,0','x,-1,0,0,0','x,1,,0,0','x,0,0,0,0','x,1,0,0,0\nX,2,1,1,1','=SUM,1,0,0,0','<b>,2,2,0,0','x,1,1,1,1,1','x,9999999999999,0,0,0'])
    assert.throws(()=>S.read(header+row));
  assert.throws(()=>S.read('email,user_id\nuser,123'));
});
test('scenario caps and zero handling',()=>{
  assert.equal(S.opportunity([100,95,95,95],0,10),5);
  assert.equal(S.opportunity([100,0,0,0],1,3),null);
  assert.equal(S.opportunity([100,30,10,0],2,3),null);
});
test('sizing is per group and rejects impossible targets',()=>{
  assert.equal(S.perArm(.5,3),4356);
  assert.equal(S.perArm(.98,3),null);
  assert.equal(S.perArm(0,3),null);
});
test('two proportion test reproduces the Python example',()=>{
  const r=S.compare(44899,8454,45290,8211);
  assert.ok(Math.abs(r.p-.006837)<.00001);
  assert.ok(Math.abs(r.allocation-.19293)<.0001);
  assert.ok(r.lo<-.012 && r.hi<0);
  assert.ok(S.compare(100,40,100,40).p>.99999);
  assert.throws(()=>S.compare(10,11,50,10));
  assert.throws(()=>S.compare(10,2,10,4));
});
test('optimizer can pass over the highest RICE feature',()=>{
  const a={r:24000,i:2,c:1,e:3},b={i:1.5,c:.8,e:1.5},c={...b};
  assert.equal(S.score(a),16000);
  assert.deepEqual(S.plan([a,b,c],3),{list:[b,c],value:24,used:3});
  assert.equal(S.plan([a],2.5).value,0);
});
