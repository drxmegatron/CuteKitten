'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const {MotionDirector} = require('./motion_director.cjs');
const {createRenderer,validRequest} = require('./live_rig_worker.cjs');
const {applyExpression} = require('./body_expression.cjs');
const {anchor} = require('./motion_sequence.cjs');

test('play routines preserve contacts, reachable limbs and bounded displacement', () => {
 for (const play of ['investigate','probe','hunt']) {
  for (let seed=0;seed<12;seed++) {
   const limit = play==='hunt'?148:65;
   const director = new MotionDirector(seed,'curious',limit,false,play);
   let previous;
   for (let frame=0;frame<=Math.ceil(director.duration*30);frame++) {
    const t = Math.min(director.duration,frame/30);
    const pose = applyExpression(director.sample(t),seed,'curious',t);
    assert.ok(pose.body.x*.58<=limit);
    for (const [key,chain] of Object.entries(pose.chains)) {
     assert.ok(chain.reachError<1e-6);
     if (previous && previous.feet[key].contact && pose.feet[key].contact) {
      const [x,y] = anchor(previous,key);
      const [a,b] = anchor(pose,key);
      assert.ok(Math.hypot(a-x,b-y)<1e-5);
     }
    }
    previous = pose;
   }
  }
 }
});

test('live play PNGs stay in bounds and return to idle',async () => {
 const render = await createRenderer();
 for (const play of ['investigate','probe','hunt']) {
  const request = {op:'render',play,seed:19,mood:'curious',expressions:true,id:1,t:0};
  assert.equal(validRequest({...request,play:'unknown'}),false);
  const first = render(request);
  for(let t=.2;t<first.duration;t+=.2) render({...request,t});
  assert.equal(render({...request,t:first.duration}).png,first.png);
 }
});
