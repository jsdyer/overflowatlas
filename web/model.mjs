function fold(str){return String(str??'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')}
export function display(n){return n==null?'—':n.toLocaleString('en-CA',{maximumFractionDigits:3})}
export function outletTotals(data,outlet){
  const years=new Map();
  for(const [date,,values] of data.rows){
    const year=date.slice(0,4);
    if(!years.has(year))years.set(year,{year,days:new Set(),unknown:0,sum:0,known:0});
    const row=years.get(year);
    for(const [i,n] of values){
      if(i!==outlet)continue;
      row.days.add(date);
      if(n==null)row.unknown++;
      else{row.sum+=n;row.known++}
    }
  }
  return Array.from(years.values(),r=>({year:r.year,days:r.days.size||null,unknown:r.days.size?r.unknown:null,m3:r.known?Math.round(r.sum*1000)/1000:null})).sort((a,b)=>b.year-a.year);
}
export function find(rows,query,where,year){
  const keys=fold(query).trim().split(/\s+/);
  return rows.filter(r=>(!where||r[6]===where)&&(!year||r[2]===+year)&&
    keys.every(k=>fold([r[1],r[3],r[4],r[5],r[6]].join(' ')).includes(k)))
    .sort((a,b)=>b[2]-a[2]||a[4].localeCompare(b[4]));
}
export function csv(rows){
  const quote=cell=>{
    let s=String(cell??'');
    if(/^\s*[-+=@]/.test(s))s="'"+s;
    return '"'+s.replaceAll('"','""')+'"';
  };
  return rows.map(row=>row.map(quote).join(',')).join('\r\n');
}
export function measure(r,label){return label==='volume'?r.total:r[label]}
