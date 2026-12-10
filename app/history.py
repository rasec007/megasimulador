"""Resultados públicos da CAIXA e frequências descritivas de seis meses."""
import calendar
import json
import threading
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

URL = 'https://servicebus2.caixa.gov.br/portaldeloterias/api/megasena'
FIXTURE = Path(__file__).parent / 'fixtures' / 'mega-history.json'
_lock = threading.Lock()
_cache = None
_checked = 0.0

def six_months_before(day):
    month = day.month - 6
    year = day.year
    if month <= 0: month += 12; year -= 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))

def fetch(number=None):
    req = Request(URL + (f'/{number}' if number is not None else ''), headers={'Accept':'application/json', 'User-Agent':'SimuladorMega/1.0'})
    with urlopen(req, timeout=4) as response:
        d = json.load(response)
    numbers = [int(x) for x in d['listaDezenas']]
    if len(numbers) != 6 or len(set(numbers)) != 6 or any(n < 1 or n > 60 for n in numbers): raise ValueError('Resultado inválido')
    return {'number':int(d['numero']), 'date':datetime.strptime(d['dataApuracao'],'%d/%m/%Y').date().isoformat(), 'numbers':numbers}

def get_history(force=False):
    global _cache, _checked
    with _lock:
        today = datetime.now(ZoneInfo('America/Sao_Paulo')).date()
        if _cache is None:
            seed = json.loads(FIXTURE.read_text(encoding='utf-8'))
            _cache = {'draws':seed['draws'], 'checked_at':None, 'error':None, 'collected_at':seed['collected_at']}
        if force or _checked == 0 or time.monotonic() - _checked > 21600:
            _checked = time.monotonic()
            try:
                latest = fetch()
                draws = {d['number']:d for d in _cache['draws']}
                last = max(draws)
                if latest['number'] < last: raise ValueError('Concurso remoto anterior ao histórico')
                if latest['number'] - last > 150: raise ValueError('Histórico precisa de atualização manual')
                for number in range(last + 1, latest['number']): draws[number] = fetch(number)
                draws[latest['number']] = latest
                _cache.update(draws=sorted(draws.values(), key=lambda d:d['number']),checked_at=datetime.now(ZoneInfo('America/Sao_Paulo')).isoformat(),error=None)
            except Exception:
                _cache['error'] = 'Não foi possível verificar novos concursos agora. A análise usa o histórico disponível indicado abaixo, que pode estar desatualizado.'
        cutoff = six_months_before(today)
        draws = [d for d in _cache['draws'] if cutoff.isoformat() <= d['date'] <= today.isoformat()]
        if not draws: return {'available':False,'message':'Histórico indisponível para os últimos seis meses.'}
        contiguous = all(b['number'] == a['number']+1 for a,b in zip(draws,draws[1:]))
        complete = contiguous and date.fromisoformat(draws[0]['date']) <= cutoff + timedelta(days=7)
        counts = Counter(n for d in draws for n in d['numbers'])
        ranking = sorted(({'number':n,'count':counts[n],'frequency_percent':round(100*counts[n]/len(draws),2)} for n in range(1,61)), key=lambda x:(-x['count'],x['number']))
        return {'available':complete, 'fresh':not bool(_cache['error']), 'message':_cache['error'] if complete else 'Histórico incompleto para os últimos seis meses; sugestões indisponíveis.', 'start':cutoff.isoformat(), 'end':today.isoformat(), 'first_draw_date':draws[0]['date'], 'last_draw_date':draws[-1]['date'], 'first_draw':draws[0]['number'], 'last_draw':draws[-1]['number'], 'draw_count':len(draws), 'checked_at':_cache['checked_at'], 'collected_at':_cache['collected_at'], 'source':URL, 'ranking':ranking}
