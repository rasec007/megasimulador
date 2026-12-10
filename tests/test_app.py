from decimal import Decimal
from io import BytesIO
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from app.main import app
from app.calculations import calculate

client=TestClient(app)
def data(): return dict(participants=40,min_contribution='35.00',max_contribution='45.00',simple_price='6.00')
def test_calculations():
    result=calculate(40,Decimal(35),Decimal(45),Decimal(6))
    mixed=[x for x in result if x['strategy']=='mista']
    assert [(x['bets_6'],x['bets_7'],x['bets_8'],x['combinations'],x['denominator']) for x in mixed]==[(2,1,8,233,214866),(7,1,9,266,188210),(6,2,10,300,166880)]
    assert not calculate(1,Decimal(0),Decimal(0),Decimal(6))[3]['available']

def test_preview_and_no_accounts():
    assert client.post('/api/simulations/preview',json=data()).status_code==200
    assert client.post('/api/simulations/preview',json=data()|{'participants':0}).status_code==422
    assert client.post('/api/auth/login',json={}).status_code==404
    assert client.get('/api/simulations').status_code==404

def test_export_files():
    report={'summary':['Participantes: 40','Nenhuma aposta garante prêmio.'],'games':['1. 6 dezenas: 01 02 03 04 05 06']}
    pdf=client.post('/api/export/pdf',json=report)
    assert pdf.status_code==200 and pdf.content.startswith(b'%PDF')
    excel=client.post('/api/export/xlsx',json=report)
    assert excel.status_code==200 and excel.content.startswith(b'PK')
    sheet=load_workbook(BytesIO(excel.content)).active
    assert any(row[0]=='Participantes: 40' for row in sheet.values)
    assert any(row[0].startswith('1. 6 dezenas') for row in sheet.values if row[0])
    assert client.post('/api/export/xlsx',json={'summary':['=1+1'],'games':[]}).status_code==200
    safe=load_workbook(BytesIO(client.post('/api/export/xlsx',json={'summary':['=1+1'],'games':[]}).content)).active['A2']
    assert safe.data_type=='s'

def test_history_statistics(monkeypatch):
    from datetime import date, datetime
    import json
    import app.history as history
    assert history.six_months_before(date(2026,8,31))==date(2026,2,28)
    seed=json.loads(history.FIXTURE.read_text())
    class FixedDateTime(datetime):
        @classmethod
        def now(cls,tz=None): return cls(2026,12,10,tzinfo=tz)
    monkeypatch.setattr(history,'datetime',FixedDateTime)
    monkeypatch.setattr(history,'fetch',lambda number=None:seed['draws'][-1])
    history._cache=None;history._checked=0
    result=history.get_history(force=True)
    assert result['available'] and result['draw_count']==80
    assert sum(entry['count'] for entry in result['ranking'])==480
    def unavailable(number=None): raise OSError('indisponível')
    monkeypatch.setattr(history,'fetch',unavailable)
    assert not history.get_history(force=True)['available']
