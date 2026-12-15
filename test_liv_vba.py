"""Synthetic extraction tests: no real workbook and no real grouping table."""
import sys, tempfile, zipfile
from pathlib import Path
from synthetic_liv_vba import attach, project, REFERENCE, ROWS
sys.path.insert(0,str(Path(__file__).parent/'site/liv'))
from group_reference import extract_reference
from site2f import configure_groups
def reject(fn):
 try:fn()
 except ValueError:return
 raise AssertionError('Invalid reference accepted')
with tempfile.TemporaryDirectory() as td:
 p=Path(td)/'synthetic.xlsb';attach(p);assert extract_reference(p)==REFERENCE
 reject(lambda:configure_groups(REFERENCE))
 bad=Path(td)/'missing.xlsb'
 with zipfile.ZipFile(bad,'w'):pass
 reject(lambda:extract_reference(bad))
 malformed=Path(td)/'malformed.xlsb'
 with zipfile.ZipFile(malformed,'w') as z:z.writestr('xl/vbaProject.bin',project()[:100])
 reject(lambda:extract_reference(malformed))
 dup=Path(td)/'duplicate.xlsb';attach(dup,ROWS+ROWS)
 reject(lambda:extract_reference(dup))
 print('PASS: exact synthetic extraction, production digest rejection, missing/corrupt VBA, duplicate key')
