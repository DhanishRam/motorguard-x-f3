"""Fingerprint the Git index without changing staging or authorizing release."""
from pathlib import Path
import subprocess as sp,sys,hashlib,os
root=Path(__file__).resolve().parents[1]
def git(*args):return sp.check_output(['git',*args],cwd=root)
def materialize():
 manifest='SHA256SUMS.txt'
 if Path(os.fsdecode(git('rev-parse','--show-toplevel').strip())).resolve()!=root:raise ValueError('not repository root')
 if git('diff','--name-only','-z','--', '.',':!'+manifest):raise ValueError('unstaged tracked files')
 staged=git('ls-files','-s','-z').split(b'\0')[:-1]
 entries={}
 for line in staged:
  head,raw=line.split(b'\t',1)
  mode,oid,slot=head.split()
  if slot!=b'0' or mode not in (b'100644',b'100755'):raise ValueError('unsupported or unresolved index entry')
  key=raw.decode('utf8')
  if any(c in key for c in '\n\r\\'):raise ValueError('ambiguous name')
  if key!=manifest:entries[key]=oid
 if not {'verify.py','README.md','BOM.csv','LICENSE'}<=entries.keys():raise ValueError('incomplete index')
 result=bytearray()
 with sp.Popen(['git','cat-file','--batch'],cwd=root,stdin=sp.PIPE,stdout=sp.PIPE) as cat:
  for key in sorted(entries,key=Path):
   cat.stdin.write(entries[key]+b'\n');cat.stdin.flush()
   oid,kind,size=cat.stdout.readline().split();blob=cat.stdout.read(int(size))
   if kind!=b'blob' or oid!=entries[key] or len(blob)!=int(size) or cat.stdout.read(1)!=b'\n':raise ValueError('invalid blob')
   result.extend((hashlib.sha256(blob).hexdigest()+'  '+key+'\n').encode())
  cat.stdin.close()
  if cat.wait():raise ValueError('git cat-file failed')
 return bytes(result)
if __name__=='__main__':
 out=root/'SHA256SUMS.txt'
 if sys.argv[1:]==['--write']:out.write_bytes(materialize())
 elif sys.argv[1:]==['--check']:
  expected=materialize()
  if expected!=out.read_bytes() or git('show',':SHA256SUMS.txt')!=expected:raise ValueError('fingerprints differ')
  print('PASS Git index agrees with all staged fingerprints')
 else:raise SystemExit('Use --check or --write')
