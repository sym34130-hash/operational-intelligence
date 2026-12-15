"""Structure-only gate. No recovery or silent data substitution during normal import."""
from raw_rules import need,txt

def inspect_head(w,sparse):
 head={}
 for rn,d in sparse(w,'Traitement KO'):
  if rn>18:break
  head[rn]=d
 return head

def missing_row4(head):
 g=lambda r,c:head.get(r,{}).get(c)
 return (g(1,17)=='LIV-SITE-2F-RC1' and g(2,17)=='PRET'
         and g(5,1)=='Position' and g(6,1) not in (None,'','Position')
         and g(5,29)=='Position' and g(5,36)=='Position snapshot'
         and [g(r,21) for r in range(2,10)]==['CAT01','CAT02','CAT04','CAT05','CAT06','CAT07','CAT08','CAT09']
         and g(4,19)=='Quai Jour' and g(4,22)=='Sensibilisation')

def check_structure(w,sparse):
 need(w.sheets==['BDDliv','Traitement KO'],'Deux feuilles physiques BDDliv et Traitement KO requises')
 head=inspect_head(w,sparse)
 g=lambda r,c:head.get(r,{}).get(c)
 need(not missing_row4(head),'Structure LIV : ligne 4 absente, registre decale. Restaurer la copie du 15 decembre avec REPARER_LIV_2F.command ; aucun import effectue.')
 need(g(1,17)=='LIV-SITE-2F-RC1' and g(2,17)=='PRET','Classeur non actualise ou publication incomplete : actualiser et enregistrer dans Excel.')
 need(g(6,1)=='Position' and g(6,29)=='Position' and g(6,36)=='Position snapshot','En-tetes techniques LIV hors ligne 6. Aucun import effectue.')
 cats=[(txt(g(r,21)),txt(g(r,22))) for r in range(2,11)]
 need(all(a and b for a,b in cats) and len({a for a,b in cats})==9 and len({b for a,b in cats})==9,'Catalogue LIV incomplet ou duplique. Aucun import effectue.')
 return head
