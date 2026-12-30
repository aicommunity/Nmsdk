// Like mlcourse/ui/viewport.js the displayed frame is separate from the source series.
// Here selection always resolves to a recorded row. No subsampling or interpolation.
export const views = {
  all:    {lo:0,   hi:3199, floor:-.105, step:.01,  ticks:5, x:[0,80,160,240,320,400]},
  window: {lo:839, hi:1599, floor:-.085, step:.005, ticks:5, x:[105,120,140,160,180,200]},
  detail: {lo:863, hi:999,  floor:-.072, step:.002, ticks:5, x:[108,111,114,117,120,123,125]}
};
export const labels = ['CSNM','IaF'];
const colors = ['#087968','#c65427'];
const columns = [2,5];
export const fmt = (v, places=3) => v.toFixed(places).replace('.',',').replace('-','−');
export const time = i => fmt((i+1)/8)+' мс';
export const potential = (data,i,k) => fmt(data[i][columns[k]],8);
export const limit = (v,low,high) => Math.min(high,Math.max(low,v));

export function validFig5(data,kind) {
  const names=['t0','t1','CSNM.Output[0]','CSNM.Output[1]','CSNM.Output[2]',
               'IaF.Output[0]','IaF.Output[1]','IaF.Output[2]','PGenerator.Output'];
  return data?.kind===kind && data.version===1 && data.hz===8000 && data.rows===3200 &&
    Array.isArray(data.columns) && data.columns.length===names.length &&
    names.every((name,i)=>data.columns[i]===name) &&
    Array.isArray(data.samples) && data.samples.length===data.rows &&
    data.samples.every((r,i)=>Array.isArray(r) && r.length===names.length && r.every(Number.isFinite) &&
      Math.abs(r[0]-i/data.hz)<=1e-12 && Math.abs(r[1]-(i+1)/data.hz)<=1e-12);
}

export function maxima(data) {
  const {lo,hi} = views.window;
  return columns.map(c => {
    let peak = lo;
    for (let i=lo+1; i<=hi; ++i) if (data[i][c]>data[peak][c]) peak=i;
    return peak;
  });
}

function point(x,y,r,fill,stroke,width=2) {
  return `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="${stroke}" stroke-width="${width}"/>`;
}
function line(x1,y1,x2,y2,cls='grid') {
  return `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" class="${cls}"/>`;
}

export function createPlot(svg,data,select,signal) {
  let frame = null;
  let cacheKey = '';
  const drawing = svg.querySelector('g');
  function refresh(view,w,h) {
    const {lo,hi,ticks,x} = views[view];
    let {floor,step} = views[view];
    // Keep the familiar archive scale unless a new trace exceeds its limits.
    let ceiling=floor+step*ticks;
    for(let i=lo;i<=hi;++i) {
      floor=Math.min(floor,data[i][2],data[i][5]);
      ceiling=Math.max(ceiling,data[i][2],data[i][5]);
    }
    if(floor!==views[view].floor || ceiling!==views[view].floor+step*ticks) {
      floor=Math.floor(floor*1000)/1000;
      step=Math.ceil((ceiling-floor)*1000/ticks)/1000;
    }
    const compact = w < 500;
    const left=compact?49:64, right=w-(compact?14:21), top=39, bottom=h-31;
    const start = view==='all' ? -1 : lo;
    const xAt = i => left + (right-left)*(i-start)/(hi-start);
    const yAt = v => bottom - (v-floor)*(bottom-top)/(step*ticks);
    frame = {left,right,top,bottom,xAt,yAt,start,lo,hi};
    svg.setAttribute('viewBox',`0 0 ${w} ${h}`);
    let grid = '<text x="0" y="18">Усл. ед.</text>';
    for (let n=0;n<=ticks;++n) {
      const v=floor+n*step, y=yAt(v);
      grid+=line(left,y,right,y);
      grid+=`<text x="${left-8}" y="${y+4}" text-anchor="end">${fmt(v,3)}</text>`;
    }
    for (let n=0;n<x.length;++n) {
      if(compact && n%2 && n+1<x.length) continue;
      const pos=xAt(x[n]*8-1);
      grid+=line(pos,top,pos,bottom);
      grid+=`<text x="${pos}" y="${bottom+19}" text-anchor="middle">${x[n]}</text>`;
    }
    grid+='<text x="'+right+'" y="18" text-anchor="end">Время, мс</text>';
    if(view==='all') {
      grid+=`<rect x="${xAt(839)}" y="${top}" width="${xAt(1599)-xAt(839)}" height="${bottom-top}" fill="#087968" opacity=".065"/>`;
    }
    for (const [k,col] of columns.entries()) {
      let d='';
      for(let i=lo;i<=hi;++i) d+=(i===lo?'M':'L')+xAt(i).toFixed(2)+' '+yAt(data[i][col]).toFixed(2);
      grid+=`<path class="signal" d="${d}" stroke="${colors[k]}" stroke-dasharray="${k?'7 5':'none'}"/>`;
    }
    drawing.innerHTML=grid+'<g class="overlay"></g>';
  }
  function draw(view,index,marks) {
    const w=svg.clientWidth, h=svg.clientHeight;
    if(!w||!h) {cacheKey='';return;}
    const key=[w,h,view].join('/');
    if(key!==cacheKey){refresh(view,w,h);cacheKey=key;}
    const {left,right,top,bottom,xAt,yAt,lo,hi}=frame;
    const x=xAt(index);
    const anchor=limit(x,95,right-110);
    let g=line(x,top-5,x,bottom,'cursor');
    g+=`<rect x="${anchor-40}" y="${top-27}" width="80" height="22" rx="6" fill="#28484a"/>
        <text class="label" x="${anchor}" y="${top-12}" text-anchor="middle">${time(index)}</text>`;
    for(const [k,col] of columns.entries()){
      const m=marks[k];
      if(m!==null && m>=lo && m<=hi){
        const px=xAt(m),py=yAt(data[m][col]);
        g+=point(px,py,8,'white',colors[k]);
        g+=point(px,py,3,colors[k],colors[k]);
      }
      g+=point(x,yAt(data[index][col]),4.6,colors[k],'white');
    }
    drawing.querySelector('.overlay').innerHTML=g;
  }
  function pick(e) {
    if(!frame) return;
    const {left,right,lo,hi,start}=frame;
    const x=e.clientX-svg.getBoundingClientRect().left;
    select(limit(Math.round(start+(x-left)*(hi-start)/(right-left)),lo,hi));
  }
  svg.addEventListener('pointerdown',e=>{
    if(e.button!==0) return;
    svg.setPointerCapture(e.pointerId);
    pick(e);
  },{signal});
  svg.addEventListener('pointermove',e=>{if(svg.hasPointerCapture(e.pointerId))pick(e);},{signal});
  return draw;
}
