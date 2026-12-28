const test=require('node:test'),assert=require('node:assert/strict');
const {clipPose}=require('./full.js');
const clips=['groom',...['front','three','side'].flatMap(v=>['groom','wash'].map(a=>'seat_'+v+'_'+a))];
for(const name of clips)test(name+' keeps foreleg lengths and support through lift and return',()=>{
 const len=name==='groom'?6:name.endsWith('wash')?4:4.5;
 let previous,raised=0;
 for(let i=0;i<=600;i++){
  const m=clipPose(name,len*i/600,len)[0];
  const [x,y]=m.paws[8];
  if(previous)assert.ok(Math.hypot(x-previous[0],y-previous[1])<5);
  previous=[x,y];
  if(!m.raisePaw)continue;
  raised++;
  const [a,b,c,d]=m.elbows[8];
  assert.ok(Math.abs(Math.hypot(a-55,b-m.sy)-39)<1e-8);
  assert.ok(Math.abs(Math.hypot(a-c,b-d)-44)<1e-8);
  assert.ok(Math.abs(Math.hypot(x-c,y-d)-Math.hypot(5,17))<1e-8);
  assert.ok(Math.abs(m.paws[0][0]-55)<.1 && m.paws[0][1]===-14);
  if(m.raisePaw===1)assert.ok(y < -95);
 }
 assert.ok(raised>300);
});
