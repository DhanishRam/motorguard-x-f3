"""Check local review links, portable filenames, and selected accidental disclosures."""
from pathlib import Path
import re,sys,xml.etree.ElementTree as ET
from urllib.parse import unquote
root=Path(__file__).resolve().parents[1]
names=set();links=0
rules=[rb'(?i)(?:[a-z]:[\\/](?:users|mac|documents)[\\/]|/(?:users|home)/[a-z0-9_.-]+/)',rb'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----',rb'gh[pousr]_[a-zA-Z0-9]{36}|github_pat_[a-zA-Z0-9_]{65}|AKIA[A-Z0-9]{16}']
for f in root.rglob('*'):
 rel=f.relative_to(root)
 if '.git' in rel.parts:continue
 if f.is_symlink():raise ValueError('unexpected link '+str(rel))
 if not f.is_file():continue
 key=rel.as_posix().casefold()
 if key in names or any(ch in key for ch in '<>:"|?*\\\n\r') or any(k.endswith((' ','.')) for k in rel.parts):raise ValueError('nonportable path '+key)
 names.add(key)
 if f.suffix.lower() in {'.key','.pem','.pfx','.p12','.kdbx'} or f.name.startswith('.env'):raise ValueError('private file '+key)
 data=f.read_bytes()
 for rule in rules:
  if re.search(rule,data) or (b'\0' in data and re.search(rule,data.replace(b'\0',b''))):raise ValueError('review sensitive pattern in '+key)
 if f.suffix=='.md' and 'vendor' not in rel.parts:
  for href in re.findall(r'\]\(([^)]+)\)',data.decode('utf-8')):
   url=unquote(href.strip('<>').split('#')[0])
   if not url or url.startswith(('http://','https://')):continue
   p=(f.parent/url).resolve()
   if not p.is_relative_to(root) or not p.exists():raise ValueError((rel,url))
   links+=1
 if f.suffix=='.svg':
  for item in ET.fromstring(data).iter():
   if item.tag.rsplit('}',1)[-1] in ['script','foreignObject','image','use'] or any(k.startswith('on') for k in item.attrib):raise ValueError('active SVG')
print('PASS',len(names),'portable files,',links,'local Markdown targets, static SVG and selected path/key patterns')
