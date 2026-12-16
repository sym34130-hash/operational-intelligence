"""Synthetic-only technical counter rejection; no private data or production digest override."""
import copy, hashlib, sys, tempfile
from pathlib import Path
import synthetic_liv as syn

FIELDS=(4,5,6,7,8,9,10,11,12,13,15)

def fractional_fixture(path,field=4):
    assert field in FIELDS
    original=syn.sheet
    def sheet(rows):
        rows=copy.deepcopy(rows)
        if rows.get(1,{}).get(17)=='LIV-SITE-2F-RC1':
            rows[field][17]+=.5
        return original(rows)
    syn.sheet=sheet
    try:
        return syn.build(path)
    finally:
        syn.sheet=original

def verify():
    sys.path.insert(0,str(Path(__file__).parent/'site/liv'))
    import site2f
    original=site2f.EXPECTED_GROUP_HASH
    try:
        site2f.EXPECTED_GROUP_HASH=hashlib.sha256(b'[]').hexdigest()
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'valid.xlsb'
            expected=syn.build(p)
            result=site2f.calculate_candidate(p,b'[]')
            assert len(result['rows'])==expected['eligible'] and len(result['qual'])==expected['ko']
            for field in FIELDS:
                p=Path(td)/f'Q{field}.xlsb'
                fractional_fixture(p,field)
                try:
                    site2f.calculate_candidate(p,b'[]')
                except ValueError as e:
                    assert 'Compteur technique non entier' in str(e), str(e)
                else:
                    raise AssertionError(f'Q{field} fraction accepted')
                print(f'PASS technical counter Q{field}',flush=True)
    finally:
        site2f.EXPECTED_GROUP_HASH=original

if __name__=='__main__':
    verify()
