import csv, json, hashlib
from pathlib import Path
from datetime import datetime, date

ALIASES = {'id':'member_id','uniqueid':'member_id','memberid':'member_id','name':'member_name','membername':'member_name','dob':'dob','dateofbirth':'dob','tiercode':'tier_code','tiertype':'tier_code','enrollmentdate':'enrollment_date','dateofenrollment':'enrollment_date','flightdate':'last_flight_date','lastflightdate':'last_flight_date','dateofflight':'last_flight_date','agentname':'agent_name','state':'state','country':'country','postcode':'post_code','isactive':'is_active','individualorcorporate':'member_type'}
def key(s): return ''.join(c for c in str(s).lower() if c.isalnum())
def clean(v):
    if isinstance(v,(date,datetime)): return v.strftime('%Y-%m-%d')
    return None if v is None or str(v).strip().upper() in ('','NULL') else str(v).strip()
def normalize(row,country,hd=False):
    out={ALIASES[key(k)]:clean(v) for k,v in row.items() if key(k) in ALIASES}
    out['country']=out.get('country') or country
    for k in ('dob','enrollment_date','last_flight_date'):
        v=out.get(k)
        if not v: continue
        formats=['%Y-%m-%d','%m/%d/%Y']
        if v.isdigit():
            if hd: formats += ['%d%m%Y'] if k=='dob' else ['%Y%m%d']
            else:
                v=v.zfill(8); formats += ['%m%d%Y']
        for fmt in formats:
            try: out[k]=datetime.strptime(v,fmt).date().isoformat(); break
            except ValueError: pass
    return {k:v for k,v in out.items() if v is not None}

def read_members(path,country=None):
    path=Path(path)
    if path.suffix.lower()=='.xlsx':
        from openpyxl import load_workbook
        wb=load_workbook(path,read_only=True,data_only=True)
        try:
            for sheet in wb:
                header=None
                for n,row in enumerate(sheet.values,1):
                    if header is None:
                        keys={ALIASES.get(key(v)) for v in row}
                        if {'member_id','member_name'} <= keys: header=row
                        continue
                    if any(v is not None for v in row): yield sheet.title,n,normalize(dict(zip(header,row)),country),list(row)
        finally: wb.close()
    else:
        with path.open(encoding='utf-8-sig',newline='') as f:
            first=f.readline(); f.seek(0)
            if first.lstrip().startswith('|H|'):
                header=None
                for n,line in enumerate(f,1):
                    cells=line.rstrip('\r\n').split('|')[1:]
                    if cells[0]=='H': header=cells[1:]; continue
                    if cells[0]!='D' or header is None or len(cells)-1!=len(header):
                        yield '',n,{'parse_error':'invalid H/D record'},line; continue
                    yield '',n,normalize(dict(zip(header,cells[1:])),country,True),line
            else:
                for n,row in enumerate(csv.DictReader(f),2): yield '',n,normalize(row,country),row

def records(path,country,feed_date):
    path=Path(path); digest=hashlib.sha256(path.read_bytes()).hexdigest()
    for sheet,n,payload,original in read_members(path,country):
        rid=hashlib.sha256(f'{digest}:{country}:{feed_date}:{sheet}:{n}'.encode()).hexdigest()
        yield rid,feed_date,path.name,n,json.dumps(payload),json.dumps(original,default=str)
