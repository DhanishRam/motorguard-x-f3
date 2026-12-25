// Local service with operator-managed identities. The lab runner handles fixtures separately.
import {readFileSync,realpathSync} from 'node:fs';
import {resolve,dirname,relative,isAbsolute} from 'node:path';
import {fileURLToPath} from 'node:url';
import {relay} from './relay.mjs';
const root=fileURLToPath(new URL('../../',import.meta.url));
function external(p){
 const file=realpathSync(p),part=relative(realpathSync(root),file);
 if(!isAbsolute(part)&&!/^\.\.(?:[\\/]|$)/.test(part))throw Error('Configuration and credentials must be outside the project tree');
 return file;
}
if(process.argv.length!==3)throw Error('Expected one external configuration path');
const file=external(process.argv[2]),settings=JSON.parse(readFileSync(file,'utf8'));
const read=name=>readFileSync(external(resolve(dirname(file),name)),'utf8');
if(!Number.isInteger(settings.port)||settings.port<1024||settings.port>65535)throw Error('Invalid loopback port');
const devices=Object.fromEntries(Object.entries(settings.devices).map(([id,path])=>[id,read(path)]));
const hub=await relay({port:settings.port,ca:read(settings.ca),devices,receiver:settings.receiver,
 serverIdentity:{cert:read(settings.certificate),key:read(settings.privateKey)},
 audit:entry=>process.stdout.write(JSON.stringify(entry)+'\n')});
console.log(JSON.stringify({listen:hub.server.address(),paired:hub.acl.size}));
process.once('SIGTERM',()=>hub.close());
process.once('SIGINT',()=>hub.close());
