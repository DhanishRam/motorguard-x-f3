"""Ephemeral lab credentials. Output goes directly to the parent process pipe."""
import datetime as dt, json, sys
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as s
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID as Usage
if sys.stdout.isatty() or sys.argv[1:] not in (['--pipe'],['--pipe','--fleet']): raise SystemExit('Only use through lab.mjs')
now=dt.datetime.now(dt.timezone.utc)
def name(cn):return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,cn)])
ca=ec.generate_private_key(ec.SECP256R1())
def issue(cn,key,role=None):
 b=(x509.CertificateBuilder().subject_name(name(cn)).issuer_name(name('MGX ephemeral lab')).public_key(key.public_key())
   .serial_number(x509.random_serial_number()).not_valid_before(now-dt.timedelta(minutes=1))
   .not_valid_after(now+dt.timedelta(hours=12)).add_extension(x509.BasicConstraints(ca=role is None,path_length=0 if role is None else None),True))
 if role:b=b.add_extension(x509.ExtendedKeyUsage([role]),False)
 if role==Usage.SERVER_AUTH:b=b.add_extension(x509.SubjectAlternativeName([x509.DNSName('localhost')]),False)
 return b.sign(ca,hashes.SHA256()).public_bytes(s.Encoding.PEM).decode()
out={'ca':issue('MGX ephemeral lab',ca)}
for cn in ['localhost','RX01','S1','T3','unpaired']+(['P%02d'%i for i in range(64)] if '--fleet' in sys.argv else []):
 k=ec.generate_private_key(ec.SECP256R1())
 out[cn]={'cert':issue(cn,k,Usage.SERVER_AUTH if cn=='localhost' else Usage.CLIENT_AUTH),
          'key':k.private_bytes(s.Encoding.PEM,s.PrivateFormat.PKCS8,s.NoEncryption()).decode()}
print(json.dumps(out))
