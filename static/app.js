'use strict';

const $=s=>document.querySelector(s), form=$('#sim-form');
const money=n=>new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(Number(n));
const number=n=>new Intl.NumberFormat('pt-BR').format(n);
function message(s){const el=$('#message');el.textContent=s;clearTimeout(message.timer);message.timer=setTimeout(()=>el.textContent='',6000)}
async function request(url, options={}){
  const headers={...(options.headers||{})};if(options.body)headers['Content-Type']='application/json';
  const response=await fetch(url,{...options,headers});
  let body;try{body=await response.json()}catch{body={detail:'Erro na comunicação com o servidor'}}
  if(!response.ok)throw new Error(typeof body.detail==='string'?body.detail:'Confira os dados informados.');return body;
}
function values(){const d=Object.fromEntries(new FormData(form));d.participants=Number(d.participants);d.sizes=[...form.querySelectorAll('input[name=sizes]:checked')].map(x=>Number(x.value));return d}
function betCounts(r){return [6,7,8,9].filter(n=>r.allowed.includes(n)).map(n=>`${number(r['bets_'+n])} ${r['bets_'+n]===1?'jogo':'jogos'} com ${n} dezenas`).join(' · ')}
const labels={minimo:'Orçamento mínimo',medio:'Orçamento médio',maximo:'Orçamento máximo'};
function strategyName(r){if(r.strategy==='mista')return 'Mista · '+r.allowed.join(', ')+' dezenas';const size=Number(r.strategy.split('_')[1]);return (r.allowed.length===1?'Somente ':'Predomínio de ')+size+' dezenas'}
function render(results, participants){const root=$('#results');root.replaceChildren();for(const band of Object.keys(labels)){const rows=results.filter(r=>r.budget_type===band);const section=document.createElement('section');section.className='scenario';const head=document.createElement('div');head.className='scenario-head';head.innerHTML=`<h3>${labels[band]}</h3><div><small>ORÇAMENTO DO GRUPO</small><strong>${money(rows[0].budget)}</strong></div>`;section.append(head);const cards=document.createElement('div');cards.className='cards';for(const [index,r] of rows.entries()){const card=document.createElement('article');card.className='card';card.innerHTML=`<h4><span>POSSIBILIDADE ${index+1}</span>${strategyName(r)}</h4>`;if(!r.available){card.innerHTML+=`<p class="unavailable">Orçamento insuficiente para a composição mista. Mínimo: ${money(r.required)}.</p>`}else{let chance=r.denominator?`1 em ${number(r.denominator)}`:'Sem apostas';let pct=Number(r.probability)*100;card.innerHTML+=`<div class="bets-counts">${betCounts(r)}</div><div class="metric"><small>COMBINAÇÕES COBERTAS*</small><strong>${number(r.combinations)}</strong></div><div class="details"><div><span>Valor usado</span><b>${money(r.used)}</b></div><div><span>Saldo restante</span><b>${money(share(r.used, participants).balance)}</b></div></div><div class="metric"><small>APORTE POR PARTICIPANTE</small><strong>${money(share(r.used, participants).amount)}</strong></div><div class="metric"><small>CHANCE MÁXIMA TEÓRICA</small><strong>${chance}</strong><div class="details">${pct.toLocaleString('pt-BR',{maximumFractionDigits:8})}%</div></div>`
if(r.combinations){const link=document.createElement('button');link.type='button';link.className='bets-link';link.textContent='Clique aqui e veja as combinações';link.setAttribute('aria-label',`Ver combinações: ${labels[band]}, ${strategyName(r)}`);link.addEventListener('click',()=>openBets(r,band,participants));card.append(link)}
}cards.append(card)}section.append(cards);root.append(section)}const note=document.createElement('p');note.textContent='* Soma das combinações dos jogos; a cobertura distinta pode ser menor se houver repetição. O saldo restante é calculado sobre o aporte individual arredondado para cima.';root.append(note)}

function share(used, participants){
  const cents=Math.round(Number(used)*100);
  const perPerson=Math.ceil(cents/participants);
  return {amount:perPerson/100, balance:(perPerson*participants-cents)/100};
}
const dialog=$('#bets-dialog'), betList=$('#bets-list');
let proposal=null;
function sixSubsets(numbers){
  const result=[];
  function visit(start,chosen){
    if(chosen.length===6){result.push(chosen.join('-'));return}
    for(let i=start;i<=numbers.length-(6-chosen.length);i++){chosen.push(numbers[i]);visit(i+1,chosen);chosen.pop()}
  }
  visit(0,[]);return result;
}
function deterministicBet(size, sequence, ranking){
  // A pontuação varia por jogo, mas sempre produz o mesmo resultado para a mesma amostra.
  // A frequência é um peso descritivo, não uma chance prevista para o próximo concurso.
  return ranking.map(({number:n,count})=>{
    let hash=2166136261;const key=`${sequence}:${n}`;
    for(let i=0;i<key.length;i++){hash^=key.charCodeAt(i);hash=Math.imul(hash,16777619)}
    hash^=hash>>>16;hash=Math.imul(hash,0x7feb352d);hash^=hash>>>15;hash=Math.imul(hash,0x846ca68b);hash^=hash>>>16;
    const u=((hash>>>0)+1)/4294967297;
    return {n,score:-Math.log(u)/(count+1)};
  }).sort((a,b)=>a.score-b.score||a.n-b.n).slice(0,size).map(x=>x.n).sort((a,b)=>a-b);
}
async function openBets(result,band,participants){
  proposal=null;$('#report-details').replaceChildren();document.querySelector('.report-summary').hidden=true;betList.replaceChildren();$('#history-analysis').textContent='Consultando histórico oficial…';$('#bets-progress').textContent='';
  $('#bets-description').textContent=`${labels[band]} · ${strategyName(result)} · ${number(result.bets_6+result.bets_7+result.bets_8+result.bets_9)} jogos previstos: ${betCounts(result)}.`;
  dialog.showModal();
  try{
    const history=await request('/api/draw-history?refresh=true');
    if(!dialog.open)return;
    if(!history.available){$('#history-analysis').textContent=history.message;return}
    const dateBR=s=>s.split('-').reverse().join('/');
    const top=history.ranking.slice(0,10).map(x=>`${String(x.number).padStart(2,'0')} (${x.count} vezes; ${x.frequency_percent.toLocaleString('pt-BR')}%)`).join(' · ');
    const box=$('#history-analysis');box.replaceChildren();
    const info=document.createElement('p');info.textContent=`Últimos seis meses: ${dateBR(history.start)} a ${dateBR(history.end)}. ${number(history.draw_count)} concursos, do ${history.first_draw} (${dateBR(history.first_draw_date)}) ao ${history.last_draw} (${dateBR(history.last_draw_date)}).`;
    const leaders=document.createElement('p');leaders.textContent=`Mais frequentes na amostra: ${top}. Percentuais indicam a parcela de concursos da amostra, não a chance futura.`;
    box.append(info,leaders);
    if(history.message){const warning=document.createElement('p');warning.textContent=history.message;box.append(warning)}
    proposal={result,band,participants,history,remaining:[[9,result.bets_9],[8,result.bets_8],[7,result.bets_7],[6,result.bets_6]],seen:new Set(),count:0,sequence:0,ranking:history.ranking,total:result.bets_6+result.bets_7+result.bets_8+result.bets_9};
    document.querySelector('.report-summary').hidden=false;generateBets();
  }catch(e){$('#history-analysis').textContent='Não foi possível carregar o histórico oficial. Tente novamente mais tarde.'}
}
async function generateBets(){
  const p=proposal;
  const controls=['#export-pdf','#export-excel','#print-report'].map(selector=>$(selector));
  controls.forEach(button=>button.disabled=true);
  let exhausted=false;
  while(dialog.open && proposal===p && p.count<p.total){
    let generated=0;
    while(generated<20 && p.count<p.total){
      const group=p.remaining.find(x=>x[1]>0);let numbers, subsets, attempts=0;
      do{numbers=deterministicBet(group[0],p.sequence++,p.ranking);subsets=sixSubsets(numbers);attempts++}while(subsets.some(x=>p.seen.has(x))&&attempts<2000);
      if(subsets.some(x=>p.seen.has(x))){exhausted=true;break}
      subsets.forEach(x=>p.seen.add(x));group[1]--;p.count++;generated++;
      const li=document.createElement('li');li.textContent=`${group[0]} dezenas: ${numbers.map(n=>String(n).padStart(2,'0')).join(' · ')}`;betList.append(li);
    }
    $('#bets-progress').textContent=exhausted?`Foram gerados ${number(p.count)} de ${number(p.total)} jogos. Não foi possível encontrar outro jogo sem repetição nesta tentativa.`:`${number(p.count)} de ${number(p.total)} jogos gerados${p.count<p.total?'…':'.'}`;
    updateSummary();
    if(exhausted)break;
    await new Promise(resolve=>setTimeout(resolve,0));
  }
  if(proposal===p && dialog.open)controls.forEach(button=>button.disabled=false);
}
$('#close-bets').addEventListener('click',()=>dialog.close());

function showPrices(pricing){for(const n of [6,7,8,9])$('#price-'+n).textContent=money(pricing.prices[n]);const date=new Date(pricing.checked_at.length===10?pricing.checked_at+'T12:00:00':pricing.checked_at).toLocaleDateString('pt-BR');$('#price-status').textContent=pricing.live?`Preços oficiais consultados em ${date}.`:`Consulta indisponível. Usando a última tabela confirmada em ${date}; confira os preços antes de apostar.`}
async function calculate(){if(!form.reportValidity())return;const input=values();if(!input.sizes.length){message('Selecione ao menos um tamanho de aposta.');return}$('#results').textContent='Calculando…';try{const response=await request('/api/simulations/preview',{method:'POST',body:JSON.stringify(input)});showPrices(response.pricing);render(response.results,input.participants)}catch(e){$('#results').textContent='Não foi possível calcular.';message(e.message)}}
function summaryLines(){
  if(!proposal)return [];
  const {result:r,band,participants,history:h,count,total}=proposal;
  const pct=(Number(r.probability)*100).toLocaleString('pt-BR',{maximumFractionDigits:8});
  return [`Cenário: ${labels[band]}`,`Possibilidade: ${strategyName(r)}`,`Participantes: ${number(participants)}`,
    `Orçamento do grupo: ${money(r.budget)}`,`Aporte por participante (arredondado para cima): ${money(share(r.used,participants).amount)}`,
    `Valor usado: ${money(r.used)}`,`Saldo restante após os aportes: ${money(share(r.used,participants).balance)}`,
    `Composição: ${betCounts(r)}`,`Combinações de 6 dezenas: ${number(r.combinations)}`,
    `Chance máxima teórica: ${r.denominator?'1 em '+number(r.denominator):'Sem apostas'} (${pct}%)`,
    `${h.fresh?'Histórico verificado':'Histórico não atualizado'}: ${h.start} a ${h.end}; ${h.draw_count} concursos; último concurso ${h.last_draw} de ${h.last_draw_date}.`,
    `Jogos carregados: ${number(count)} de ${number(total)}.`,
    'Frequência passada não prevê sorteios. A chance máxima supõe combinações distintas.',
    'Este site não garante prêmio ou vitória e não se responsabiliza por perdas, ganhos ou quaisquer resultados das apostas realizadas.'];
}
function updateSummary(){const container=$('#report-details');container.replaceChildren();for(const line of summaryLines()){const p=document.createElement('p');p.textContent=line;container.append(p)}}
async function exportReport(format){
  const games=[...betList.children].map((li,i)=>`${i+1}. ${li.textContent}`);
  if(games.length>5000){message('A exportação aceita até 5.000 jogos por arquivo.');return}
  try{const response=await fetch(`/api/export/${format}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({summary:summaryLines(),games})});
    if(!response.ok)throw new Error('Não foi possível gerar o arquivo.');
    const url=URL.createObjectURL(await response.blob());const link=document.createElement('a');link.href=url;link.download=`simulacao-mega-sena.${format}`;document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }catch(error){message(error.message)}
}
$('#export-pdf').addEventListener('click',()=>exportReport('pdf'));
$('#export-excel').addEventListener('click',()=>exportReport('xlsx'));
$('#print-report').addEventListener('click',()=>{
  if(!proposal)return;
  const page=$('#print-page');page.replaceChildren();
  const table=document.createElement('table');table.className='print-table';
  const head=document.createElement('thead'), headingRow=document.createElement('tr'), heading=document.createElement('th');
  const title=document.createElement('strong');title.textContent='Simulador de Apostas da Mega-Sena';
  const subtitle=document.createElement('span');subtitle.textContent=`${labels[proposal.band]} · ${strategyName(proposal.result)}`;
  heading.append(title,subtitle);headingRow.append(heading);head.append(headingRow);table.append(head);
  const body=document.createElement('tbody');
  function addRow(text,style){const row=document.createElement('tr'),cell=document.createElement('td');cell.textContent=text;if(style)cell.className=style;row.append(cell);body.append(row)}
  const lines=summaryLines();addRow('Resumo completo','print-section-title');
  for(const line of lines.slice(0,-1))addRow(line);
  addRow('Jogos gerados','print-section-title');
  [...betList.children].forEach((game,index)=>addRow(`${index+1}. ${game.textContent}`));
  if(lines.length)addRow(lines.at(-1),'print-disclaimer');
  table.append(body);page.append(table);
  dialog.close();
  const restore=()=>{window.removeEventListener('afterprint',restore);if(!dialog.open)dialog.showModal()};
  window.addEventListener('afterprint',restore);
  window.print();
});
form.addEventListener('submit',e=>{e.preventDefault();calculate()});
calculate();
