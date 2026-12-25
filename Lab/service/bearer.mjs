// Host adapter. The modem and PDP observations must come from a trusted local source.
// Dial returns a paired TLS socket after the relay hello. Never buffer commands.
export class Bearer {
 constructor(dial){this.dial=dial;this.generation=0;this.last=-1}
 close(){this.generation++;this.socket?.destroy();this.socket=null;this.until=0}
 async update(s,now){
  if(!Number.isSafeInteger(now)||now<this.last||!Number.isSafeInteger(s?.stamp)||
    s.stamp<0||s.stamp>now||now-s.stamp>=5000||
    ![s.sim,s.registered,s.attached,s.context].every(v=>v===true)){
   this.close();return false
  }
  this.last=now;
  if(this.socket&&!this.socket.destroyed&&now<this.until){this.until=s.stamp+5000;return true}
  this.close();
  const id=this.generation;
  let socket;
  try{
   socket=await this.dial();
   if(id!==this.generation||!socket.authorized||socket.destroyed||!socket.token||socket.getProtocol()!=='TLSv1.3'){
    socket.destroy();return false
   }
   this.socket=socket;this.until=s.stamp+5000;return true
  }catch{socket?.destroy();return false}
 }
 send(frame,now){
  if(!Number.isSafeInteger(now)||now<this.last||now>=this.until){this.close();return false}
  this.last=now;
  if(!this.socket||frame.panel!==this.socket.token)return false;
  return line(this.socket,frame)
 }
}
import {line} from './relay.mjs';
