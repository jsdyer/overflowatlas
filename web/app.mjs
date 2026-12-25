import {display as f,outletTotals,find,csv,measure} from './model.mjs';
const $=id=>document.getElementById(id);
function el(tag,text,cls){
  const node=document.createElement(tag);
  if(text!=null)node.textContent=text;
  if(cls)node.className=cls;
  return node;
}
function table(target,rows){
  const t=el('table');
  for(const [i,row] of rows.entries()){
    const tr=el('tr');
    for(const [j,cell] of row.entries())tr.append(el(!i||!j?'th':'td',i&&j?f(cell):cell));
    t.append(tr);
  }
  const scroll=el('div',null,'scroll');scroll.tabIndex=0;scroll.append(t);
  $(target).replaceChildren(scroll);
}
function download(filename,rows){
  const link=el('a');
  link.download=filename+'.csv';
  link.href=URL.createObjectURL(new Blob(['\uFEFF',csv(rows)],{type:'text/csv'}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
}
function link(label,url){
  const a=el('a',label);a.href=url;return a;
}
function setup(manifest,edition,annual,city,fed){
  const years=annual.rows;
  let active='volume';
  $('year').replaceChildren(...years.slice().reverse().map(r=>new Option(r.year,r.year)));
  $('pending').hidden=!annual.pending;
  const indicators={volume:'Overflow volume in ML',events:'Combined overflow events',precipitation:'Precipitation in mm'};
  function chart(){
    const year=+$('year').value, selected=years.find(r=>r.year===year);
    $('amount').textContent=f(selected.total/1000)+' billion';
    $('units').textContent='Litres · '+year+' · '+f(selected.total)+' ML combined';
    $('overflowEvents').textContent=f(selected.events);
    $('rain').textContent=selected.precipitation?f(selected.precipitation)+' mm':'—';
    $('wat').textContent=f(selected.runoff)+' ML';
    $('sew').textContent=f(selected.wastewater)+' ML';
    $('summary').textContent=selected.runoff!=null?'Runoff made up about '+Math.round(100*selected.runoff/selected.total)+'% of the estimated volume. The city recorded '+f(selected.rain_events)+' rainfall events of 5 mm or more at The Forks.':'The city’s breakdown for this year awaits review.';
    for(const key of Object.keys(indicators))$(key).setAttribute('aria-pressed',active===key);
    $('chartLabel').textContent=indicators[active]+(active==='volume'?' · blue runoff, orange wastewater':'');
    const max=Math.max(...years.map(r=>measure(r,active)??0),1);
    $('chart').replaceChildren(...years.map(r=>{
      const value=measure(r,active);
      const row=el('button',null,'bar'), track=el('div',null,'track');
      const parts=active==='volume'&&r.runoff!=null?[r.runoff,r.wastewater]:[value];
      for(const num of parts){
        const span=el('span');span.style.width=100*(num??0)/max+'%';track.append(span);
        if(active==='volume'&&parts.length===1)span.style.background='#798699';
      }
      row.append(el('b',r.year),track,el('b',f(value)));
      row.setAttribute('aria-pressed',year===r.year);
      row.onclick=()=>{$('year').value=r.year;chart();$('chart').children[years.indexOf(r)].focus({preventScroll:true})};
      return row;
    }));
  }
  $('year').onchange=chart;
  for(const k of Object.keys(indicators))$(k).onclick=()=>{active=k;chart()};
  chart();
  const details=[['Year','Total ML','Runoff ML','Wastewater ML','Events','Precipitation mm','Rain ≥5 mm','Treated ML'],
    ...years.map(r=>[r.year,r.total,r.runoff,r.wastewater,r.events,r.precipitation,r.rain_events,r.treated])];
  table('exact',details);$('annualCSV').onclick=()=>download('winnipeg-estimates',details);
  $('outlet').replaceChildren(...city.columns.map((name,i)=>new Option(name.replaceAll('_',' ').replace(/\b\w/g,x=>x.toUpperCase()),i)).sort((a,b)=>a.text.localeCompare(b.text)));
  $('outlet').value=Math.max(0,city.columns.indexOf('cockburn'));
  function local(){
    const ix=+$('outlet').value, label=city.columns[ix];
    const rows=outletTotals(city,ix);
    const shown=[['Year','Dates','Unknown amounts','Known m³'],...rows.map(r=>[r.year,r.days,r.unknown,r.m3])];
    table('local',shown);
    $('localCSV').onclick=()=>download('winnipeg-'+label,shown.map((r,i)=>[i?label:'outlet',...r]));
  }
  $('outlet').onchange=local;local();
  const provinces=[...new Set(fed.rows.map(r=>r[6]))].sort();
  const dates=[...new Set(fed.rows.map(r=>r[2]))].sort().reverse();
  $('province').replaceChildren(new Option('All provinces',''),...provinces.map(p=>new Option(p,p)));
  $('report').replaceChildren(new Option('All years',''),...dates.map(y=>new Option(y,y)));
  $('q').value=manifest.examples[0]??'';
  let limit=9;
  function search(){
    const hits=find(fed.rows,$('q').value,$('province').value,$('report').value);
    $('hits').textContent=f(hits.length)+' system-year rows';
    $('fedCSV').disabled=!hits.length;
    $('fedCSV').onclick=()=>download('federal-cso-points',[['workbook_row','facility_id','year','owner','system','city','province','points_discharging','total_points'],...hits]);
    $('more').hidden=hits.length<=limit;
    $('results').replaceChildren(...hits.slice(0,limit).map(([line,id,year,owner,name,place,province,n,total])=>{
      const box=el('article'), detail=el('div'),stats=el('div');
      detail.append(el('b',name),el('p',[place,province,id?'ID '+id:null,'Row '+line].filter(Boolean).join(' · '),'small'),el('p',owner,'small'));
      stats.append(el('b',n==null?'Unknown / '+f(total):f(n)+' of '+f(total)),el('p','Points discharging','small'));
      if(n!=null&&total>0){
        const track=el('div',null,'track'), fill=el('span');fill.style.width=100*n/total+'%';track.append(fill);stats.append(track);
      }
      box.append(el('strong',year),detail,stats);
      return box;
    }));
  }
  $('q').oninput=$('province').onchange=$('report').onchange=()=>{limit=9;search()};
  $('more').onclick=()=>{limit+=24;search()};
  $('examples').replaceChildren(...[...manifest.examples,''].map(text=>{
    const b=el('button',text||'Clear filters');
    b.onclick=()=>{$('q').value=text;$('province').value='';$('report').value='';limit=9;search()};
    return b;
  }));
  search();
  $('files').replaceChildren('Selected edition saved '+edition.observed+'. ');
  for(const [key,label] of [['annual','Annual model'],['city','Outlet data'],['federal','Federal reports']]){
    const entry=edition[key];
    $('files').append(el('br'),link(label,entry.url),' through '+entry.last+' · ',link('Saved JSON','./'+entry.file),' · captured '+entry.captured);
  }
  $('checked').textContent='Last source check '+manifest.checked;
}
async function load(url){
  const r=await fetch(url);if(!r.ok)throw Error(r.status);return r.json();
}
function failed(error){
  $('loading').hidden=false;$('loading').textContent='Could not load this edition. Select another or use the original sources below.';console.error(error);
}
load('./overflows.json').then(data=>{
  $('edition').replaceChildren(...data.editions.map((ed,i)=>new Option(ed.observed+' · '+(i+1),i)).reverse());
  async function show(){
    $('app').hidden=true;$('edition').disabled=true;$('loading').hidden=false;
    try{
      const e=data.editions[+$('edition').value];
      const [annual,city,fed]=await Promise.all([e.annual,e.city,e.federal].map(r=>load('./'+r.file)));
      setup(data,e,annual,city,fed);$('loading').hidden=true;$('app').hidden=false;
    }catch(error){failed(error)}finally{$('edition').disabled=false}
  }
  $('edition').onchange=show;
  return show();
}).catch(failed);
