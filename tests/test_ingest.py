from pathlib import Path
from src.ingest import read_members,records
ROOT=Path(__file__).resolve().parents[1]
def test_hd():
    rows=list(read_members(ROOT/'data/example.hd'))
    assert len(rows)==5
    assert rows[0][2]['dob']=='1990-06-15'
    assert rows[-1][2]['country']=='AU'
def test_csv(tmp_path):
    p=tmp_path/'usa.csv'; p.write_text('ID,Name,EnrollmentDate,FlightDate\n2,John,1052022,1152022\n')
    row=list(read_members(p,'USA'))[0][2]
    assert row['enrollment_date']=='2022-01-05'
    assert row['last_flight_date']=='2022-01-15'
    assert list(records(p,'USA','2024-01-01'))==list(records(p,'USA','2024-01-01'))
def test_xlsx(tmp_path):
    from openpyxl import Workbook
    w=Workbook(); w.active.append(['product','location']); s=w.create_sheet('members'); s.append([None,'Unique ID','Member Name','Date of Enrollment']); s.append([None,2,'Jonnathan','2021-13-13']); p=tmp_path/'a.xlsx'; w.save(p)
    rows=list(read_members(p,'AUS')); assert len(rows)==1; assert rows[0][2]['enrollment_date']=='2021-13-13'

