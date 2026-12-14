import os,pytest
from pathlib import Path
from src.pipeline import connect,run
ROOT=Path(__file__).resolve().parents[1]
@pytest.mark.skipif(os.getenv('RUN_SNOWFLAKE_TESTS')!='1',reason='Requires dedicated Snowflake test schema')
def test_pipeline(tmp_path):
    with connect() as conn:
        cur=conn.cursor(); cur.execute('CREATE SCHEMA IF NOT EXISTS SKYPOINTS_TEST'); cur.execute('USE SCHEMA SKYPOINTS_TEST')
        run(conn,[(ROOT/'data/example.hd',None)],[ROOT/'data/example.json'],'2024-01-15')
        p=tmp_path/'move.csv'; p.write_text('ID,Name,EnrollmentDate,FlightDate\n800001,DemoMemberA,1/12/2015,1/1/2024\n99999,Bad,invalid,\n')
        run(conn,[(p,'IND')],[],'2024-01-16'); run(conn,[(p,'IND')],[],'2024-01-16')
        cur.execute("SELECT country FROM MEMBER_CURRENT WHERE member_id='800001'"); assert cur.fetchall()==[('IND',)]
        cur.execute("SELECT COUNT(*) FROM TABLE_USA WHERE member_id='800001'"); assert cur.fetchone()[0]==0
        cur.execute("SELECT COUNT(*) FROM REDEMPTIONS WHERE member_id='800001'"); assert cur.fetchone()[0]==2
        cur.execute("SELECT COUNT(*) FROM QUARANTINE WHERE payload:member_id::VARCHAR='99999'"); assert cur.fetchone()[0]==1

