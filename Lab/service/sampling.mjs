// Synthetic synchronised 50 Hz, 12-bit samples for the portable conversion kernel.
// Each simulated current sensor has an invented 10 A primary scale.
export function acquire(fw, nominal, volts, amps, reverse=false){
 const samples=new Uint16Array(fw.memory.buffer,fw.frame_address(),6*64);
 const full=[nominal,10],gain=[(6/11)*4095/3.3,0.1665*4095/3.3];
 let bad=false;
 const read=(arr,t)=>arr.map((v,k)=>{
   const offset=64*(k+t*3);
   for(let j=0;j<64;j++){
     const a=2*Math.PI*((j+0.25)/64+(reverse?1:-1)*k/3)-t*0.2;
     const code=Math.round(2048+Math.SQRT2*gain[t]*v/full[t]*Math.sin(a));
     samples[offset+j]=Math.max(0,Math.min(4095,code));
   }
   const r=fw.frame_rms_q8(k+t*3);
   if(r<0){bad=true;return null}
   return Math.round((r/256)*full[t]/gain[t]*(t?10:1))/(t?10:1);
 });
 const vs=read(volts,0),is=read(amps,1);
 return {vs,is,bad,order:vs.length===3?fw.phase_order():null};
}
