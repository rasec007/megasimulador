from decimal import Decimal
from io import BytesIO
from pathlib import Path
from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator
from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from app.calculations import calculate
from app.history import get_history
from app.prices import get_prices

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(docs_url=None, redoc_url=None)
app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')

@app.middleware('http')
async def security(request, call_next):
    response = await call_next(request)
    response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; font-src 'self' data:; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    response.headers['X-Frame-Options']='DENY'
    response.headers['Cache-Control']='no-store'
    return response

class Inputs(BaseModel):
    model_config=ConfigDict(extra='forbid')
    participants: int = Field(gt=0,le=100000,strict=True)
    min_contribution: Decimal = Field(ge=0,le=1000000,max_digits=9,decimal_places=2)
    max_contribution: Decimal = Field(ge=0,le=1000000,max_digits=9,decimal_places=2)
    sizes: list[int] = Field(min_length=1,max_length=4)
    @model_validator(mode='after')
    def validate_range(self):
        if self.max_contribution < self.min_contribution: raise ValueError('O aporte máximo deve ser maior ou igual ao mínimo')
        if len(set(self.sizes)) != len(self.sizes) or any(n not in (6,7,8,9) for n in self.sizes): raise ValueError('Escolha dezenas entre 6 e 9, sem repetição')
        return self

class Report(BaseModel):
    model_config=ConfigDict(extra='forbid')
    summary: list[str] = Field(max_length=40)
    games: list[str] = Field(max_length=5000)
    @model_validator(mode='after')
    def validate_lengths(self):
        if any(len(line)>400 for line in self.summary+self.games): raise ValueError('Linha muito longa')
        return self

@app.get('/')
def index(): return FileResponse(ROOT/'static/index.html')
@app.get('/api/draw-history')
def draw_history(refresh:bool=False): return get_history(force=refresh)
@app.get('/api/prices')
def prices(): return get_prices()
@app.post('/api/simulations/preview')
def preview(data:Inputs):
    pricing=get_prices()
    return {'results':calculate(data.participants,data.min_contribution,data.max_contribution,pricing['prices'],data.sizes), 'pricing':pricing}

@app.post('/api/export/{format}')
def export(format:str, data:Report):
    if format not in ('pdf','xlsx'): raise HTTPException(404,'Formato desconhecido')
    output=BytesIO()
    lines=['Simulador de Apostas da Mega-Sena', *data.summary[:-1], 'Jogos exibidos', *data.games, *(data.summary[-1:] or [])]
    if format=='xlsx':
        book=Workbook(); sheet=book.active; sheet.title='Resumo e jogos'
        sheet.column_dimensions['A'].width=100
        for line in lines:
            cell=sheet.cell(row=sheet.max_row+1 if sheet['A1'].value is not None else 1,column=1)
            cell.value=line; cell.data_type='s'
        book.save(output); mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    else:
        pdf=canvas.Canvas(output,pagesize=A4); width,height=A4; y=height-45
        for line in lines:
            # Quebra de linha para não cortar informações em páginas estreitas.
            chunks=[line[i:i+90] for i in range(0,len(line),90)] or ['']
            for chunk in chunks:
                if y<45: pdf.showPage(); y=height-45
                pdf.setFont('Helvetica',9); pdf.drawString(40,y,chunk); y-=14
        pdf.save(); mime='application/pdf'
    output.seek(0)
    return StreamingResponse(output,media_type=mime,headers={'Content-Disposition':f'attachment; filename="simulacao-mega-sena.{format}"'})
