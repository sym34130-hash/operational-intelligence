"""Synthetic native verification. The production digest is never weakened in deployed code."""
import hashlib,sys,tempfile
from pathlib import Path
from synthetic_liv import build
sys.path.insert(0,str(Path(__file__).parent/'site/liv'))
import site2f
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'synthetic.xlsb'; expected=build(p)
 try:site2f.calculate_candidate(p,b'[]')
 except ValueError:pass
 else:raise AssertionError('Production accepts unauthorized config')
 site2f.EXPECTED_GROUP_HASH=hashlib.sha256(b'[]').hexdigest()
 x=site2f.calculate_candidate(p,b'[]')
 assert x['checks']==5 and len(x['rows'])==expected['eligible'] and len(x['qual'])==expected['ko']
 assert sum(v[0]=='Client' and v[2]=='Oui' for v in x['applied'].values())==expected['neutralized']
 assert x['sourceRows']==expected['source'] and x['hash']==hashlib.sha256(p.read_bytes()).hexdigest()
 build(p,invalid=True)
 try:site2f.calculate_candidate(p,b'[]')
 except ValueError:pass
 else:raise AssertionError('Invalid snapshot accepted')
 print('PASS: production digest rejection, synthetic eligibility, KO, neutralizations, source count, hash, invalid snapshot')
