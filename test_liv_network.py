"""Synthetic independent QS réseau checks, exercised inside the real HTTPS browser recipe."""
from collections import defaultdict
from playwright.sync_api import expect

def verify_network(page, global_stats, trips, ck):
    # Independent expected counts, following the explicit synthetic fixture specification.
    data=[]
    for i in range(1,trips+1):
        agency='0058' if i%5==0 else 'AGENCE-A' if i%2 else 'AGENCE-B'
        for j in (1,2,3):
            origin='FR33' if j==1 else ('FR33' if i%2 else 'FR44') if j==2 else (None if i%3==0 else 'BE90' if i%3==1 else 'FR44')
            data.append((agency,origin,int(j>1),int(j==3 and i%3==0)))
    net=[r for r in data if r[0]!='0058'];local=[r for r in data if r[0]=='0058']
    count=lambda rows:sum(r[2] for r in rows)
    n=lambda v:str(v)
    state=lambda:page.evaluate('() => window.__livTest')
    page.locator('[data-page=net]').click()
    ck('QS agency and KO summaries',page.locator('.net-kpis .number').all_text_contents()[:2]==[n(len({r[0] for r in net if r[2]})),n(count(net))])
    ck('QS local and network exhaustive',count(net)+count(local)==global_stats['ko'] and len(net)+len(local)==global_stats['n'])
    ck('QS 96 geographical paths, no invented agencies',page.locator('.net-map-dep').count()==96 and page.locator('.net-map-caption').inner_text().endswith('pas adresses des agences.'))
    ck('QS tables collapsed',not page.locator('#netFullTable').evaluate('(e)=>e.open') and not page.locator('#netDetails').evaluate('(e)=>e.open'))
    for key,origin in [('@other','BE90'),('@missing',None)]:
        rows=[r for r in net if r[1]==origin]
        e=page.locator(f'[data-net-dept="{key}"]')
        ck('QS unmapped bucket '+key,n(count(rows))+' KO' in e.inner_text() and n(len(rows))+' positions' in e.inner_text())
    page.locator('[data-net-dept="FR33"]').press('Enter')
    sub=[r for r in net if r[1]=='FR33']
    ck('QS geographic selection matches source',n(count(sub))+' KO initiaux' in page.locator('.net-map-selection').inner_text() and n(len(sub))+' positions' in page.locator('.net-map-selection').inner_text())
    ck('QS geography does not affect global scope',state()['stats']==global_stats and not any(state()['filter'].values()))
    for order in ['ko','rate','n']:
        page.locator('#netRankSort').select_option(order)
        codes=page.locator('.net-rank-item').evaluate_all('(xs)=>xs.map(x=>x.dataset.netAgency)')
        vals=[]
        for code in codes:
            r=[x for x in sub if x[0]==code];vals.append(count(r) if order=='ko' else count(r)/len(r) if order=='rate' else len(r))
        ck('QS rank '+order,vals==sorted(vals,reverse=True))
    page.locator('#netMapReset').click()
    ck('QS map reset',page.locator('.net-map-selection').inner_text().startswith('Sélectionnez'))
    agency=page.locator('.net-rank-item').first.get_attribute('data-net-agency')
    page.locator('.net-rank-item').first.click();rows=[r for r in net if r[0]==agency]
    ck('QS exact agency focus',state()['focusAgency']==agency and page.locator('.net-focus-metrics b').all_text_contents()[:2]==[n(len(rows)),n(count(rows))])
    for axis in ['motifs','senders','recipients','trips']:
        page.locator(f'[data-net-axis={axis}]').click()
        ck('QS single active analysis '+axis,page.locator('[data-net-axis][aria-pressed=true]').get_attribute('data-net-axis')==axis and page.locator('.net-focus-chart').count()==(2 if axis=='motifs' else 1))
        page.locator('#netDetails > summary').click()
        ck('QS preserved table '+axis,page.locator('#netDetails table').first.is_visible())
        if axis=='recipients':ck('QS recipient search and pagination preserved',page.locator('#recipientQuery').is_visible() and page.locator('#recipientNext').is_visible())
        page.locator('#netDetails > summary').click()
    page.locator('#netFocusKO').click()
    ck('QS direct agency KO drilldown',state()['page']=='diag' and state()['localGroup']['key']==agency and page.locator('#register .register-meta strong').inner_text()==n(count(rows))+' positions')
    page.locator('#journeyBack').click()
    ck('QS return to focus and tab',state()['page']=='net' and state()['focusAgency']==agency and page.locator('[data-net-axis=trips]').get_attribute('aria-pressed')=='true')
    page.locator('#netOpenAll').click()
    ck('QS complete agency table retained',page.locator('#agencyRanking').is_visible() and page.locator('#agencyRanking tbody tr').count()==len({r[0] for r in data}))
    page.locator('#netFullTable > summary').click()
    page.locator('.net-local').click()
    ck('QS Agen separate scope',state()['focusAgency']=='0058' and page.locator('.net-focus-metrics b').all_text_contents()[:2]==[n(len(local)),n(count(local))])
    if not page.locator('#filters').is_visible():page.locator('#jumpFilters').click()
    expect(page.locator('#f_agency')).to_be_visible();page.locator('#f_agency').select_option('0058')
    ck('QS zero network safe',page.locator('.net-kpis .number').all_text_contents()[:2]==['0','0'] and page.locator('.net-rank-item').count()==0)
    page.locator('#reset').click()
    ck('QS global reset reconciles',state()['stats']==global_stats and page.locator('.net-kpis .number').all_text_contents()[:2]==[n(len({r[0] for r in net if r[2]})),n(count(net))])
    if page.locator('#filters').is_visible():page.locator('#jumpFilters').click()
    for width in [1440,1280,768,390,320]:
        page.set_viewport_size({'width':width,'height':1000})
        ck('QS responsive '+str(width),page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
    page.set_viewport_size({'width':1440,'height':1000})
    page.locator('[data-page=home]').click()
