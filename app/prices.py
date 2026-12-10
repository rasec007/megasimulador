"""Consulta os preços publicados pela operadora; mantém apenas cache em memória."""
import re, threading, time
from datetime import datetime
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

SOURCE='https://loterias.caixa.gov.br/Paginas/Mega-Sena.aspx'
FALLBACK={'6':'6.00','7':'42.00','8':'168.00','9':'504.00'}
_lock=threading.Lock()
_cache=None
_checked=0.0
class TableParser(HTMLParser):
    def __init__(self):
        super().__init__();self.table=False;self.capture=False;self.cell=[];self.row=[];self.rows=[];self.caption='';self.incaption=False;self.tables=[]
    def handle_starttag(self,tag,attrs):
        if tag=='table': self.table=True;self.rows=[];self.caption=''
        elif self.table and tag=='caption': self.incaption=True
        elif self.table and tag=='tr': self.row=[]
        elif self.table and tag in ('td','th'): self.capture=True;self.cell=[]
    def handle_data(self,data):
        if self.incaption:self.caption+=data
        if self.capture:self.cell.append(data)
    def handle_endtag(self,tag):
        if tag=='caption':self.incaption=False
        elif tag in ('td','th') and self.capture:self.row.append(' '.join(''.join(self.cell).split()));self.capture=False
        elif tag=='tr' and self.table:self.rows.append(self.row)
        elif tag=='table' and self.table:self.tables.append((self.caption,self.rows));self.table=False

def parse_prices(html):
    parser=TableParser();parser.feed(html)
    for caption,rows in parser.tables:
        if 'Preços e Probabilidades' not in caption:continue
        values={}
        for row in rows:
            if len(row)<2 or row[0] not in ('6','7','8','9'): continue
            match=re.fullmatch(r'R\$\s*([\d.]+,\d{2})',row[1])
            if match:
                try:values[row[0]]=Decimal(match.group(1).replace('.','').replace(',','.'))
                except InvalidOperation:pass
        if len(values)==4 and all(values[str(n)]>0 for n in range(6,10)) and all(values[str(n)]<values[str(n+1)] for n in range(6,9)):
            return {k:str(v) for k,v in values.items()}
    raise ValueError('Tabela oficial não reconhecida')

def get_prices():
    global _cache,_checked
    with _lock:
        if _cache is None:_cache={'prices':FALLBACK.copy(),'checked_at':'2026-12-10','live':False}
        if not _checked or time.monotonic()-_checked>3600:
            _checked=time.monotonic()
            try:
                request=Request(SOURCE,headers={'User-Agent':'Mozilla/5.0 (compatible; MegaSimulador/1.0)','Accept':'text/html'})
                with urlopen(request,timeout=8) as response:html=response.read(2_000_000).decode('utf-8','replace')
                _cache={'prices':parse_prices(html),'checked_at':datetime.now(ZoneInfo('America/Sao_Paulo')).isoformat(),'live':True}
            except Exception:
                _cache={**_cache,'live':False}
        return {**_cache,'source':SOURCE}
