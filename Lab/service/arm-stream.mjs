// A separate read-only fixture. Its output cannot reach Lab.command().
import {spawn} from 'node:child_process';
import {createInterface} from 'node:readline';
import {fileURLToPath} from 'node:url';

export function armStream(enabled,peers) {
  if (!enabled) return {read:()=>null,close(){}};
  let status='Building temporary images', latest, last=0;
  const script=fileURLToPath(new URL('../firmware/virtual_uart.py',import.meta.url));
  const proc=spawn(process.env.MGX_PY||'python',['-B',script,'--stream'],
    {stdio:['pipe','pipe','inherit'],windowsHide:true});
  // Only the simulated GPIO supply levels cross into the ARM fixture.
  let pending=false;
  const timer=setInterval(()=>{
    if(!pending&&proc.stdin.writable){
      pending=true;
      proc.stdin.write(JSON.stringify({S1:peers.S1.power,T3:peers.T3.power})+'\n');
    }
  },250);
  function lost(){clearInterval(timer);latest=null;status='ARM emulator unavailable'}
  proc.stdin.on('error',lost);
  proc.on('error',lost);
  proc.on('close',lost);
  const lines=createInterface({input:proc.stdout});
  lines.on('line',line=>{
    try{
      const row=JSON.parse(line);
      for (const k of ['S1','T3']) {
        const t=row[k];
        if(!Number.isInteger(t.seq)||t.seq!==t.receipt||t.seq<1||
           t.seq<=(latest?.[k].seq??0)||!t.display.startsWith(k+' HOLD '))throw Error();
      }
      pending=false; latest=row; last=performance.now();
    }catch{lost();proc.kill()}
  });
  function close(){clearInterval(timer);lines.close();proc.kill()}
  process.once('exit',close);
  return {
    read(){return !latest?{status}:performance.now()-last>=1450?
      {status:'ARM data expired'}:{status:'Emulated',boards:latest}},
    close
  };
}
