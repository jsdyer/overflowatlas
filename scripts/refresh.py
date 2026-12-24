"""Collect and archive independently reported annual estimates, outlet records and system counts."""
import argparse
import csv
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import re
import ssl
import subprocess
import os
import time
from html import unescape
from urllib.parse import urljoin
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'sources.json').read_text())
DEST=ROOT/'web/overflows.json'
DATE=dt.datetime.now(dt.timezone.utc).date().isoformat()
HEADERS=['Facility Identification','Year','Owner Name','System Name','City','Province (English)',
         'Province (French)','Latitude','Longitude','Number of CSO points that discharged during the year',
         'Total number of CSO points']


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(content):
    return hashlib.sha256(content).hexdigest()


def fetch(url):
    if url.startswith('https://legacy.winnipeg.ca/'):
        data=subprocess.run(['curl','-fsSL','--proto','=https','--retry','2','--max-time','55',
                             '--max-filesize','10000000',url],capture_output=True,check=True).stdout
        require(1000<len(data)<=10_000_000,'Incomplete city page or chart')
        return data
    for attempt in range(3):
        try:
            ctx=ssl.create_default_context(cafile=os.getenv('CODEX_PROXY_CERT'))
            req=Request(url,headers={'User-Agent':'CoolCode.ca annual combined sewer reporting'})
            with urlopen(req,context=ctx,timeout=60) as response:
                data=response.read(10_000_001)
                if len(data)<1000:
                    raise OSError('Incomplete response from '+url)
                require(len(data)<=10_000_000,'Review source size')
                return data
        except OSError:
            if attempt==2:
                raise
            time.sleep(3)


def counts(rows):
    require(list(next(rows))[:11]==HEADERS,'Federal schema changed')
    systems=[]
    for number,row in enumerate(rows,6):
        if not any(row):
            continue
        fid,year,owner,name,place,province,_,lat,lon,n,total=row[:11]
        require(type(year)==int and 2013<=year<=int(DATE[:4]) and name and province,'Invalid system')
        if n=='No Data / Pas de données':
            n=None
        require(type(total)==int and total>=0 and (n is None or type(n)==int and 0<=n<=total),
                f'Invalid number of points at row {number}')
        systems.append([number,fid or None,year,owner,name,place,province,n,total])
    require(len(systems)>=CONFIG['min_federal_rows'],'Truncated federal data')
    return {'rows':systems,'last':max(r[2] for r in systems)}


def federal(blob):
    from openpyxl import load_workbook
    excel=load_workbook(io.BytesIO(blob),read_only=True,data_only=True)
    try:
        sheet=excel['unitaires-combined-points']
        require(sheet.max_row<100000 and sheet.max_column<40,'Review sheet size')
        return counts(sheet.iter_rows(min_row=5,values_only=True))
    finally:
        excel.close()


def outlets(blob):
    source=csv.reader(io.StringIO(blob.decode('utf-8-sig')))
    cols=next(source)
    require(cols[:2]==['date','discharge_type'] and len(cols)==len(set(cols)) and len(cols)>5,'Unexpected outlets')
    rows=[]
    for line in source:
        require(len(line)==len(cols),'Mismatched outlet columns')
        date=dt.date.fromisoformat(line[0][:10]).isoformat()
        require('2013-01-01'<=date<=DATE,'Invalid outlet date')
        values=[]
        for i,field in enumerate(line[2:]):
            if field:
                n=float(field)
                require(0<=n<=1e9,'Invalid outlet volume')
                values.append([i,None if n==1 else n])
        rows.append([date,line[1] or None,values])
    require(CONFIG['min_city_rows']<=len(rows)<50000,'Review city coverage or paging')
    return {'columns':cols[2:],'rows':sorted(rows,key=lambda row:row[0]),'last':max(int(r[0][:4]) for r in rows)}


def annual(page,charts):
    years=[]
    with (ROOT/'city-chart.csv').open() as stream:
        for row in csv.DictReader(stream):
            r={k:int(v) for k,v in row.items()}
            require(min(r.values())>=0 and r['total']==r['runoff']+r['wastewater'],'Invalid annual chart')
            require(not years or r['year']>years[-1]['year'],'Invalid year sequence')
            years.append(r)
    text=' '.join(unescape(re.sub(r'<[^>]+>',' ',page)).split())
    match=re.search(r'In (20\d\d), there were ([\d,]+) combined sewer overflow \(CSO\) events with an estimated discharge of ([\d,]+) ML',text,re.I)
    require(match,'Review city annual page')
    year,events,total=[int(n.replace(',','')) for n in match.groups()]
    require(year>=years[-1]['year'],'City year regressed')
    if year==years[-1]['year']:
        require((events,total)==(years[-1]['events'],years[-1]['total']),'Reconcile new top-line figures')
    else:
        years.append({'year':year,'events':events,'total':total})
    return {'last':year,'rows':years,'charts':charts,'transcription':CONFIG['charts'],
            'pending':charts!=CONFIG['charts'] or 'runoff' not in years[-1]}


def merge(name,raw,source,record,prev):
    content=(json.dumps(record,separators=(',',':'),ensure_ascii=False)+'\n').encode()
    path='history/'+name+'-'+digest(content)[:20]+'.json'
    if prev:
        require(record['last']>=prev['last'] and len(record['rows'])>=.9*prev['count'],'Unexpected coverage loss')
        if path==prev['file'] and source==prev['url']:
            return prev,content
    return {'file':path,'url':source,'last':record['last'],'count':len(record['rows']),
            'captured':DATE,'sha256':digest(raw)},content


def collect(old,folder=None):
    def read(url,local):
        return (folder/local).read_bytes() if folder else fetch(url)
    city=read(CONFIG['city'],'city.csv')
    fed=read(CONFIG['workbook'],'federal.xlsx')
    annual_html=read(CONFIG['annual'],'annual.html')
    page=annual_html.decode('utf-8-sig')
    links=re.findall(r'<img [^>]*?src="([^"]+\.png)"',page,re.I)
    charts={urljoin(CONFIG['annual'],l):digest(read(urljoin(CONFIG['annual'],l),l.split('/')[-1]))
            for l in links if l.startswith('/waterandwaste/images/sewage/')}
    require(charts,'Missing city charts')
    yearly=annual(page,charts)
    history=list(old.get('editions',[]))
    prior=history[-1] if history else {}
    versions={}
    files={}
    for key,source,blob,record in [('annual','annual',annual_html,yearly),
                                   ('city','city',city,outlets(city)),('federal','workbook',fed,federal(fed))]:
        info,content=merge(key,blob,CONFIG[source],record,prior.get(key))
        versions[key]=info
        files[info['file']]=content
    if any(prior.get(k)!=v for k,v in versions.items()):
        history.append({'observed':DATE,**versions})
    if yearly['pending']:
        print('::warning::New annual charts need review. Update city-chart.csv and sources.json')
    return {'checked':DATE,'editions':history,'review_needed':yearly['pending'],
            'examples':CONFIG['search_examples'],'portal':CONFIG['federal']},files


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--offline',type=Path,help='Local folder containing complete source snapshots')
    opts=cli.parse_args()
    manifest,files=collect(json.loads(DEST.read_text()) if DEST.exists() else {},opts.offline)
    for key,payload in files.items():
        path=DEST.parent/key
        path.parent.mkdir(exist_ok=True)
        if path.exists():
            require(path.read_bytes()==payload,'Saved revision mismatch')
        else:
            tmp=path.with_suffix('.tmp')
            tmp.write_bytes(payload)
            tmp.replace(path)
    tmp=DEST.with_suffix('.tmp')
    tmp.write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    tmp.replace(DEST)
    print('Checked',DATE,'|',len(manifest['editions']),'versions')
