import argparse, os, json, hashlib
from pathlib import Path
from datetime import date
from src.ingest import records
ROOT=Path(__file__).resolve().parents[1]
def statements(name):
    return [s.strip() for s in (ROOT/'sql'/name).read_text().split(';') if s.strip()]
def run(conn, members, redemptions, feed_date):
    cur=conn.cursor()
    try:
        for s in statements('01_schema.sql'): cur.execute(s)
        for path,country in members:
            for row in records(path,country,feed_date):
                cur.execute('INSERT INTO RAW_MEMBERS SELECT %s,TO_DATE(%s),%s,%s,PARSE_JSON(%s),PARSE_JSON(%s) WHERE NOT EXISTS (SELECT 1 FROM RAW_MEMBERS WHERE record_id=%s)',(*row,row[0]))
        for path in redemptions:
            obj=json.loads(Path(path).read_text()); docs=obj if isinstance(obj,list) else [obj]
            for doc in docs:
                payload=json.dumps(doc,sort_keys=True); rid=hashlib.sha256(payload.encode()).hexdigest()
                cur.execute('INSERT INTO RAW_REDEMPTIONS SELECT %s,PARSE_JSON(%s) WHERE NOT EXISTS (SELECT 1 FROM RAW_REDEMPTIONS WHERE record_id=%s)',(rid,payload,rid))
        # Materialize temporary tables before transaction: Snowflake DDL auto-commits.
        m=statements('02_members.sql'); r=statements('03_redemptions.sql')
        cur.execute(m[0]); cur.execute(r[0]); cur.execute('BEGIN')
        try:
            for s in m[1:]+r[1:]: cur.execute(s)
            cur.execute('SELECT COUNT(*)-COUNT(DISTINCT member_id) FROM MEMBER_CURRENT')
            if cur.fetchone()[0]: raise ValueError('Duplicate current members')
            cur.execute('SELECT (SELECT COUNT(*) FROM MEMBER_CURRENT)-('+ '+'.join(f'(SELECT COUNT(*) FROM TABLE_{c})' for c in ('INDIA','USA','AUSTRALIA','CANADA','PHILIPPINES'))+')')
            if cur.fetchone()[0]: raise ValueError('Country reconciliation failed')
            cur.execute('COMMIT')
        except Exception:
            cur.execute('ROLLBACK'); raise
    finally: cur.close()
def connect():
    import snowflake.connector

    return snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        authenticator=os.environ["SNOWFLAKE_AUTHENTICATOR"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_FILE"],
        warehouse=os.environ["SNOWFLAKE_WAREHOUSE"],
        database=os.environ["SNOWFLAKE_DATABASE"],
        schema=os.environ["SNOWFLAKE_SCHEMA"],
        role="SYSADMIN"
    )
def main():
    p=argparse.ArgumentParser(); p.add_argument('--member',action='append',default=[],help='COUNTRY=path (use HD for embedded country)'); p.add_argument('--redemption',action='append',default=[]); p.add_argument('--feed-date',required=True,type=date.fromisoformat); a=p.parse_args()
    members=[(path,None if c=='HD' else c) for c,path in (v.split('=',1) for v in a.member)]
    with connect() as conn: run(conn,members,a.redemption,a.feed_date.isoformat())
if __name__=='__main__': main()
