'use strict';
(function(global){
 const clamp=(n,a,b)=>Math.max(a,Math.min(b,n));
 const start=(doc,minutes,now)=>({doc,goal:minutes*60000,started:now,last:now,focused:0,away:0,paused:0,phase:'focus',interruptions:[],interruptionCount:0,awayStart:null,pauseStart:null,ended:null});
 function record(s,now){s.interruptionCount=(s.interruptionCount??s.interruptions.length)+1;s.interruptions.push({start:s.awayStart,end:now});if(s.interruptions.length>200)s.interruptions.shift();}
 function tick(s,now,visible){
  if(!s||s.ended!==null)return s;
  now=Math.max(s.last,now);const delta=now-s.last;
  if(s.phase==='focus'){
   // Gaps after browser suspension are conservatively unobserved, not focused.
   if(delta>10000){s.phase='away';s.awayStart=s.last;}
   else{s.focused=clamp(s.focused+delta,0,s.goal);}
  }
  if(s.phase==='away'&&visible){s.away+=Math.max(0,now-s.awayStart);record(s,now);s.awayStart=null;s.phase='focus';}
  if(s.phase==='focus'&&!visible){s.phase='away';s.awayStart=now;}
  s.last=now;
  if(s.focused>=s.goal)finish(s,now);
  return s;
 }
 function pause(s,now){if(!s||s.ended!==null)return;tick(s,now,true);if(s.ended!==null)return;if(s.phase==='focus'){s.phase='paused';s.pauseStart=now;}else if(s.phase==='paused'){s.paused+=Math.max(0,now-s.pauseStart);s.pauseStart=null;s.phase='focus';}s.last=now;}
 function finish(s,now){if(!s||s.ended!==null)return;if(s.phase==='away'){s.away+=Math.max(0,now-s.awayStart);record(s,now);s.awayStart=null;}if(s.phase==='paused'){s.paused+=Math.max(0,now-s.pauseStart);s.pauseStart=null;}s.ended=now;s.phase='done';s.last=now;}
 const metrics=(s,now)=>({focused:s?.focused||0,away:s?(s.away+(s.phase==='away'?Math.max(0,now-s.awayStart):0)):0,count:s?(s.interruptionCount??s.interruptions.length)+(s.phase==='away'?1:0):0,remaining:s?Math.max(0,s.goal-s.focused):0});
 const api={start,tick,pause,finish,metrics};if(typeof module!=='undefined'&&module.exports)module.exports=api;else global.StudyClock=api;
})(typeof window!=='undefined'?window:globalThis);
