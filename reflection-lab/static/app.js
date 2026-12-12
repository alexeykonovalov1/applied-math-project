'use strict';

const $ = id => document.getElementById(id);
const icons = {
  help:'<circle cx="12" cy="12" r="9.5"/><path d="M9.3 9a2.8 2.8 0 1 1 4.6 2.2c-1.2.8-1.9 1.2-1.9 2.5M12 17h.01"/>',
  info:'<circle cx="12" cy="12" r="9.5"/><path d="M12 11v5m0-9v.35"/>',
  download:'<path d="M12 3v11m-5-5 5 5 5-5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
  down:'<path d="m6 9 6 6 6-6"/>',
  reset:'<path d="M3.5 10a8.5 8.5 0 1 1 1.7 7.4M3.5 4v6h6"/>',
  wave:'<path d="M2 12c4.5 0 4-8 8-8s3 16 7 16 3-8 5-8"/>',
  sliders:'<path d="M3 6h4m4 0h10M3 18h10m4 0h4M3 12h12m4 0h2"/><circle cx="9" cy="6" r="2"/><circle cx="17" cy="12" r="2"/><circle cx="15" cy="18" r="2"/>',
  fit:'<path d="M3 9V4a1 1 0 0 1 1-1h5m6 0h5a1 1 0 0 1 1 1v5m0 6v5a1 1 0 0 1-1 1h-5m-6 0H4a1 1 0 0 1-1-1v-5"/><circle cx="12" cy="12" r="2.5"/>',
  expand:'<path d="M8 4H4v4m12-4h4v4m0 8v4h-4M8 20H4v-4"/>',
  collapse:'<path d="M4 8h4V4m12 4h-4V4m0 16v-4h4M4 16h4v4"/>',
  home:'<path d="m3 10 9-7 9 7v9a2 2 0 0 1-2 2h-5v-7h-4v7H5a2 2 0 0 1-2-2Z"/>',
  minus:'<path d="M5 12h14"/>',plus:'<path d="M5 12h14M12 5v14"/>',
  play:'<path fill="currentColor" stroke-width="1.6" d="M6.5 4.8c0-1 .7-1.4 1.5-.9l12 7.2q1.4.9 0 1.8L8 20.1c-.8.5-1.5.1-1.5-.9Z"/>',
  pause:'<path d="M8 5v14m8-14v14" stroke-width="4"/>',
  start:'<path d="M5 5v14M19 5l-10 7 10 7Z" fill="currentColor"/>',
  end:'<path d="M19 5v14M5 5l10 7-10 7Z" fill="currentColor"/>',
  check:'<path d="m5 12 4 4L19 6"/>',
  close:'<path d="m6 6 12 12M6 18 18 6"/>',
  external:'<path d="M14 4h6v6M20 4 10 14M19 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1h5"/>',
  image:'<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
  file:'<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9Z M14 3v6h6M8 13h8m-8 4h8"/>',
  code:'<path d="m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16"/>'
};
const icon = (name,cls='') => '<svg aria-hidden="true" class="icon '+cls+'" viewBox="0 0 24 24">'+icons[name]+'</svg>';
document.querySelectorAll('[data-icon]').forEach(el => el.outerHTML = icon(el.dataset.icon, el.className));

const chart = $('chart');
let presets = [], selected, result, params, lastPreset, homeBounds, view;
let requestId = 0, debounce, controller, playing = false, frame = 60, timer;
let drawn = false, isDefaultView = true, menuOpen, lastPlotSize = '', resizeTimer;
let motionQueue = Promise.resolve(), motionVersion = 0;
const boundFields = ['xmin','xmax','ymin','ymax'];
const baseColors = ['#888888','#4682b4','#ff8c00','#9467bd'];
const round = n => Number(n.toPrecision(7));
const displayNum = n => Number(n.toPrecision(6)).toString();
const readNum = id => $(id).value.trim() === '' ? NaN : Number($(id).value.replace('−','-'));
const mobile = () => chart.clientWidth < 525;
const currentMode = () => $('mode').value;

function toggleMenu(id) {
  const trigger = $(id), menu = $(trigger.getAttribute('aria-controls'));
  const close = menuOpen === trigger;
  closeMenu();
  if (close) return;
  menuOpen = trigger;
  trigger.setAttribute('aria-expanded','true');
  menu.hidden = false;
}
function closeMenu() {
  if (!menuOpen) return;
  $(menuOpen.getAttribute('aria-controls')).hidden = true;
  menuOpen.setAttribute('aria-expanded','false');
  menuOpen = null;
}
for (const id of ['preset','export']) $(id).onclick = () => toggleMenu(id);
document.addEventListener('click', e => {
  if (!menuOpen || menuOpen.contains(e.target)) return;
  closeMenu();
});
document.addEventListener('keydown', e => {
  if (menuOpen && e.key === 'Escape') {
    menuOpen.focus(); closeMenu(); return;
  }
  if (menuOpen && ['ArrowDown','ArrowUp'].includes(e.key)) {
    e.preventDefault();
    const nodes = [...$(menuOpen.getAttribute('aria-controls')).querySelectorAll('button,a')];
    const current = nodes.indexOf(document.activeElement);
    nodes[current<0 ? 0 : (current+(e.key==='ArrowUp'?-1:1)+nodes.length)%nodes.length].focus();
  }
  if (e.key === 'Escape' && $('stage').classList.contains('expanded') && !$('guide').open) expand(false);
});
document.addEventListener('focusin', e => {
  if (menuOpen && !menuOpen.parentElement.contains(e.target)) closeMenu();
});
$('help').ariaLabel = 'How it works';
$('help').onclick = $('about-mutual').onclick = () => { $('guide').showModal(); $('guide').scrollTop=0; };
$('close').onclick = () => $('guide').close();
$('guide').onclick = e => {
  if (e.target === $('guide') && !e.target.contains(document.elementFromPoint(e.clientX,e.clientY)?.parentElement)) {
    const r=e.target.getBoundingClientRect();
    if (e.clientX<r.left || e.clientX>r.right || e.clientY<r.top || e.clientY>r.bottom) e.target.close();
  }
};

function setPreset(p, reset=false) {
  selected = p;
  if (reset) {
    $('mutual').checked=false; $('speed').value='1'; $('mode').value='all';
    $('sampling').open=false;
    $('method').value='closest';
    for(const key of ['clamp','adaptive','lock']) $(key).checked=true;
    for(const key of ['evolute','normals']) $(key).checked=false;
  }
  if(/^x\s*=/i.test(p.g) && $('method').value==='vertical') $('method').value='closest';
  for (const k of ['f','g','count']) $(k).value=p[k];
  [$('smin').value,$('smax').value]=p.source;
  [$('mmin').value,$('mmax').value]=p.mirror;
  refreshLabels();
  closeMenu();
  schedule(true,true);
}
function refreshLabels() {
  const p = presets.find(p => p.f === $('f').value.trim() && p.g === $('g').value.trim());
  $('preset-name').textContent = p ? p.name : 'Custom functions';
  for (const item of $('presets').children) {
    const match = p?.id === item.dataset.id;
    item.classList.toggle('active', match);
    item.lastElementChild.toggleAttribute('hidden',!match);
    item.setAttribute('aria-pressed',String(match));
  }
  document.querySelector('.functions').classList.toggle('long-input',Math.max($('f').value.length,$('g').value.length)>10);
  const vertical = /^x\s*=/i.test($('g').value.trim());
  const verticalSource = /^x\s*=/i.test($('f').value.trim());
  $('f-prefix').hidden=verticalSource;
  $('source-axis').textContent=verticalSource?'Source y':'Source x';
  $('g-prefix').hidden=vertical;
  $('rays-label').textContent=$('method').value==='vertical'?'Sample rays':'Sample normals';
  $('mirror-axis').textContent=vertical?'Mirror y':'Mirror x';
  const colors = p?.id==='exponential'?['#93b7d4','#808080']:baseColors;
  document.documentElement.style.setProperty('--f',colors[0]);
  document.documentElement.style.setProperty('--g',colors[1]);
}
function fieldError(field, text) {
  const box=$(field+'-error');
  if (!box) return;
  box.textContent=text;
  const targets = {source:['smin','smax'], mirror:['mmin','mmax'], bounds:boundFields}[field] || [field];
  for (const id of targets) {
    $(id).setAttribute('aria-invalid',String(!!text));
    $(id).setAttribute('aria-describedby',field+'-error');
  }
  if (text && box.closest('details')) box.closest('details').open=true;
}
function alertPlot(text, problem=false) {
  $('notice').textContent=text;
  $('notice').classList.toggle('problem',problem);
  $('notice').hidden=!text;
}
function formData() {
  const data={f:$('f').value.trim(), g:$('g').value.trim(),
    source:[readNum('smin'),readNum('smax')], mirror:[readNum('mmin'),readNum('mmax')],
    count:readNum('count'),mutual:$('mutual').checked,mode:$('method').value,
    clamp:$('clamp').checked,adaptive:$('adaptive').checked,evolute_overlay:$('evolute').checked};
  for (const k of ['f','g','source','mirror','count']) fieldError(k,'');
  for(const k of ['source','mirror']) {
    const [a,b]=data[k];
    if (!Number.isFinite(a)||!Number.isFinite(b)||a>=b) throw {field:k,message:'Enter two increasing numbers.'};
  }
  if (!Number.isInteger(data.count)||data.count<11||data.count>1001)
    throw {field:'count',message:'Use a whole number from 11 to 1001.'};
  return data;
}
function schedule(immediate=false, resetView=false) {
  pause();
  clearTimeout(debounce);
  controller?.abort();
  const version=++requestId;
  debounce=setTimeout(()=>run(version,resetView),immediate?0:340);
}
async function run(version, resetView) {
  const busy=setTimeout(()=>{if(version===requestId) $('loading').hidden=false;},160);
  try {
    const data=formData();
    controller=new AbortController();
    const response=await fetch('/api/reflect',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify(data),signal:controller.signal});
    const answer=await response.json();
    if(version!==requestId) return;
    if(!response.ok) throw answer;
    const p=presets.find(p=>p.f===data.f && p.g===data.g);
    const originalRanges=p && String(p.source)===String(data.source) && String(p.mirror)===String(data.mirror);
    const full=fitBounds(answer);
    const newHome=originalRanges&&!data.mutual&&data.mode==='closest'&&p.bounds ? p.bounds : focusedBounds(full,answer);
    const cropped=!originalRanges && newHome!==full;
    if(resetView || !view || isDefaultView) {
      isDefaultView=true;
      view=initialView(newHome);
    }
    homeBounds=newHome;
    result=answer; params=data; lastPreset=p;
    frame=maxFrame();
    fieldError('bounds','');
    motionVersion++;
    await motionQueue;
    if(version!==requestId) return;
    await renderPlot();
    updatePlayer();
    showStatus(answer,data,cropped);
  } catch (err) {
    if(err.name==='AbortError'||version!==requestId)return;
    if(err.field) {
      fieldError(err.field, err.message);
      alertPlot(drawn?'Showing the last valid plot.':'Check your inputs.',true);
    } else {
      console.error(err);
      alertPlot('Could not draw the plot. Check the connection and try Reset.',true);
    }
  } finally {
    clearTimeout(busy);
    if(version===requestId) $('loading').hidden=true;
  }
}
function showStatus(answer,data,cropped=false) {
  const status=[];
  const sets=[answer.forward,answer.reverse].filter(Boolean);
  if(sets.some(s=>s.clamped.includes(true))) status.push('Squares mark endpoint projections.');
  if(sets.some(s=>s.ties)) status.push('Rings mark equally close images.');
  if(data.evolute_overlay && ![answer.evolute,answer.reverse_evolute].some(line=>line?.length))
    status.push('No finite centres of curvature.');
  if(data.mode==='vertical' && sets.some(s=>s.skipped)) status.push('Some samples fall outside the shared domain.');
  if(answer.gaps) status.push('Undefined regions or jumps are shown as gaps.');
  if(cropped && isDefaultView) status.push('Use Auto fit to see the full range.');
  alertPlot(status.join(' '));
}
$('reset').onclick=()=>setPreset(selected,true);
for (const id of ['f','g','count','smin','smax','mmin','mmax']) {
  $(id).oninput=()=>{refreshLabels();schedule();};
  $(id).onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();schedule(true);$(id).blur();}};
}
for(const key of ['mutual','method','clamp','adaptive','evolute']) {
  $(key).onchange=()=>{refreshLabels();schedule(true);};
}
for(const key of ['lock','normals']) $(key).onchange=()=>{
  if(!drawn)return;
  if(key==='lock' && isDefaultView)view=initialView(homeBounds);
  renderPlot();
};
function pretty(expr) {
  return expr.replace(/\*\*/g,'^').replace(/\^([234])\b/g,(_,n)=>({'2':'²','3':'³','4':'⁴'})[n])
    .replaceAll('*','·').replaceAll('pi','π').replaceAll('-','−');
}
function updateTitle() {
  const f=(/^x\s*=/i.test(params.f)?'':'y = ')+pretty(params.f), g=(result.vertical===null?'y = ':'')+pretty(params.g);
  const long=(f+g).length>55;
  const a=document.createElement('em'), b=document.createElement('em');
  a.textContent=f; b.textContent=g;
  const h=$('title');
  if(mobile() || long) h.textContent=params.mutual?'Mutual reflection':lastPreset?.name||'Custom reflection';
  else h.replaceChildren(params.mutual?'Mutual reflection of ':'Reflection of ',a,params.mutual?' and ':' across ',b);
  h.title=f+(params.mutual?' ↔ ':' → ')+g;
}

function fitBounds(data) {
  const points=[...data.original,...data.mirror].filter(Boolean);
  for (const set of [data.forward,data.reverse]) {
    if(set) for (const p of set.points) points.push([p[4],p[5]],[p[2],p[3]]);
  }
  function range(axis) {
    const values=points.map(p=>p[axis]);
    let lo=Math.min(...values), hi=Math.max(...values);
    const pad=Math.max((hi-lo)*.065,1e-5,Math.max(Math.abs(lo),Math.abs(hi))*1e-7);
    if (lo===hi) return [lo-1,hi+1];
    return [round(lo-pad),round(hi+pad)];
  }
  return [...range(0),...range(1)];
}
// Extreme outliers at poles and the ends of high powers can otherwise
// squeeze the entire central construction into a single pixel.
function focusedBounds(full,data) {
  const [l,r,b,t]=full;
  const span=r-l;
  if(t-b<2.6*span) return full;
  const heights=[...data.original,...data.mirror].filter(Boolean).map(p=>p[1]).sort((a,b)=>a-b);
  const center=heights[Math.floor(heights.length/2)];
  const halfSpan=span*.77;
  if(Math.abs(center)*1e-6 > halfSpan) return full;
  return [l,r,round(center-halfSpan),round(center+halfSpan)];
}
function margins() {
  return mobile()?{l:44,r:15,t:14,b:42,pad:0}:{l:58,r:25,t:15,b:54,pad:0};
}
function size() {
  const m=margins();
  return [Math.max(30,chart.clientWidth-m.l-m.r), Math.max(30,chart.clientHeight-m.t-m.b)];
}
// Pad the shorter dimension of the initial view. The data and both sampling
// intervals stay untouched. Manually entered limits are never expanded.
function initialView(base) {
  if(!$('lock').checked) return [...base];
  const [w,h]=size(), [l,r,b,t]=base;
  let dx=r-l, dy=t-b, ratio=w/h;
  if(dx/dy<ratio) dx=Math.min(dy*ratio,Math.max(dx,dy*1.65));
  else dy=Math.min(dx/ratio,Math.max(dy,dx*1.2));
  const quantize = n => n>=3 && n<50 ? Math.floor(n*2+.001)/2 : n;
  dx=Math.max(r-l,quantize(dx)); dy=Math.max(t-b,quantize(dy));
  return [(l+r-dx)/2,(l+r+dx)/2,(t+b-dy)/2,(t+b+dy)/2].map(round);
}
function writeBounds() {
  boundFields.forEach((k,i)=>{ if(document.activeElement!==$(k)) $(k).value=displayNum(view[i]); });
}
function plotArea() {
  const [w,h]=size(), [l,r,b,t]=view;
  if(!$('lock').checked)return {x:[0,1],y:[0,1],w,h};
  const scale=Math.min(w/(r-l),h/(t-b));
  const x=Math.min(1,scale*(r-l)/w), y=Math.min(1,scale*(t-b)/h);
  return {x:[(1-x)/2,(1+x)/2],y:[(1-y)/2,(1+y)/2],w:w*x,h:h*y};
}
function legendPlace(area) {
  const exp=lastPreset?.id==='exponential', id=lastPreset?.id;
  const pos=exp?[.5,.98,'center','top']:id==='line_across_parabola'?[.98,.028,'right','bottom']:
    id==='line_quartic'?[.50,.48,'center','middle']:id==='cubic_diagonal'?[.02,.98,'left','top']:
    id==='sine_horizontal'?[.98,.98,'right','top']:[.02,.98,'left','top'];
  // Prefer the original legend location. If data overlaps it, choose
  // the least occupied corner, counting both reflection directions.
  const candidates=[pos,[.02,.98,'left','top'],[.98,.98,'right','top'],
                    [.98,.03,'right','bottom'],[.02,.03,'left','bottom']];
  const [l,r,b,t]=view;
  const w=(mobile()?145:180)/area.w, h=(result.reverse?104:82)/area.h;
  const points=[...result.original,...result.mirror].filter(Boolean);
  for(const set of [result.forward,result.reverse]) {
    if(set) for(const p of set.points) points.push([p[4],p[5]]);
  }
  let best=pos, score=Infinity;
  for(const candidate of candidates) {
    const [x,y,xa,ya]=candidate;
    const x0=x-(xa==='right'?w:xa==='center'?w/2:0);
    const y0=y-(ya==='top'?h:ya==='middle'?h/2:0);
    let overlap=0;
    for(const [u,v] of points){
      const nx=(u-l)/(r-l), ny=(v-b)/(t-b);
      if(nx>=x0-.008 && nx<=x0+w+.008 && ny>=y0-.01 && ny<=y0+h+.01) overlap++;
    }
    if(overlap<score) {score=overlap;best=candidate;}
    if(!score)break;
  }
  const [x,y,xa,ya]=best;
  return {x:area.x[0]+x*(area.x[1]-area.x[0]),y:area.y[0]+y*(area.y[1]-area.y[0]),
    xanchor:xa,yanchor:ya};
}
function buildLayout() {
  const area=plotArea(), compact=mobile();
  const axis=(range,domain,letter,length)=>({
    range,domain,autorange:false,showline:true,mirror:true,linecolor:'#313842',linewidth:1.15,
    gridcolor:'#e5e8ed',gridwidth:1,zeroline:false,showgrid:true,showticklabels:true,
    ticks:'outside',ticklen:compact?3:5,tickcolor:'#343a43',tickfont:{size:compact?11:13},
    nticks:Math.max(4,Math.round(length/(compact?44:60))+1),
    title:{text:letter,font:{size:compact?13:16},standoff:compact?4:9},automargin:false,
    fixedrange:false,showexponent:'last',exponentformat:'e'
  });
  return {
    width:chart.clientWidth,height:chart.clientHeight,margin:margins(),
    plot_bgcolor:'#fff',paper_bgcolor:'#fff',font:{family:'Inter, Arial, sans-serif',size:13,color:'#222c3c'},
    dragmode:'pan',hovermode:'closest',hoverdistance:12,
    xaxis:axis(view.slice(0,2),area.x,'x',area.w),
    yaxis:{...axis(view.slice(2),area.y,'y',area.h),
      scaleanchor:$('lock').checked?'x':false,scaleratio:1,constrain:'domain'},
    uirevision:'reflection-lab',
    showlegend:true,
    legend:{...legendPlace(area),orientation:'v',bordercolor:'#d1d6dd',borderwidth:1,
      bgcolor:'rgba(255,255,255,0.90)',font:{size:compact?10:13},itemwidth:compact?30:36,
      traceorder:'normal',itemsizing:'trace'},
    hoverlabel:{bgcolor:'#19253a',bordercolor:'#19253a',font:{family:'Inter, sans-serif',color:'white',size:12}},
    transition:{duration:0},separators:'.,'
  };
}
function updateView(next, isHome=false) {
  if(!drawn)return;
  view=next;
  isDefaultView=isHome;
  fieldError('bounds','');
  writeBounds();
  const layout=buildLayout();
  Plotly.relayout(chart,{'xaxis.range':view.slice(0,2),'yaxis.range':view.slice(2),
    'xaxis.domain':layout.xaxis.domain,'yaxis.domain':layout.yaxis.domain,
    'xaxis.nticks':layout.xaxis.nticks,'yaxis.nticks':layout.yaxis.nticks,legend:layout.legend});
}
function manualView() {
  const v=boundFields.map(readNum);
  if (!v.every(Number.isFinite)|| v[1]<=v[0] || v[3]<=v[2] ||
      Math.min(v[1]-v[0],v[3]-v[2])<1e-9 || Math.max(...v.map(Math.abs))>1e100) {
    fieldError('bounds','Enter increasing, finite limits at least 0.000000001 apart.'); return;
  }
  updateView(v);
}
boundFields.forEach(k=>{
  $(k).onchange=manualView;
  $(k).onkeydown=e=>{
    if (e.key==='Enter') $(k).blur();
    if (e.key==='Escape') { $(k).value=displayNum(view[boundFields.indexOf(k)]); $(k).blur(); fieldError('bounds',''); }
  };
});
function zoom(factor) {
  if(!view)return;
  const [l,r,b,t]=view, x=(r-l)*(factor-1)/2, y=(t-b)*(factor-1)/2;
  updateView([l-x,r+x,b-y,t+y].map(n=>Number(n.toPrecision(12))));
}
$('plus').onclick=()=>zoom(.8);
$('minus').onclick=()=>zoom(1.25);
$('home').onclick=()=>{if(homeBounds) updateView(initialView(homeBounds),true);};
$('fit').onclick=()=>{
  if(!result)return;
  updateView(initialView(fitBounds(result)));
  if(!$('notice').classList.contains('problem')) showStatus(result,params);
};
function expand(active) {
  $('stage').classList.toggle('expanded',active);
  $('expand').innerHTML=icon(active?'collapse':'expand');
  $('expand').ariaLabel=$('expand').title=active?'Exit expanded view':'Expand plot';
  $('expand').setAttribute('aria-pressed',String(active));
}
$('expand').onclick=()=>expand(!$('stage').classList.contains('expanded'));

function maxFrame() {
  if(!result||currentMode()==='all') return 60;
  return Math.max(...[result.forward,result.reverse].filter(Boolean).map(s=>s.points.length));
}
function positions(set,step) {
  const x=[], y=[], trace=currentMode()==='trace';
  const count=trace ? Math.min(step,set.points.length) : set.points.length;
  for(let i=0;i<count;i++) {
    const p=set.points[i];
    if(trace||step===60){x.push(p[4]);y.push(p[5]);}
    else {x.push(p[0]+step/30*(p[2]-p[0]));y.push(p[1]+step/30*(p[3]-p[1]));}
  }
  return {x,y};
}
function guideLine(set,step) {
  if(currentMode()!=='trace'||step===0||step===maxFrame()||step>set.points.length) return {x:[],y:[]};
  const [x,y,u,v,r,s]=set.points[step-1];
  return {x:[x,u,r],y:[y,v,s]};
}
function branchLines(set,step) {
  const pos=positions(set,step), x=[], y=[];
  for(const path of set.paths) {
    for(const index of path) {
      if(index>=pos.x.length) break;
      x.push(pos.x[index]);y.push(pos.y[index]);
    }
    x.push(null);y.push(null);
  }
  return {x,y};
}
function rays(set,color) {
  const x=[], y=[], stride=Math.ceil(set.points.length/14);
  for(let i=0;i<set.points.length;i+=stride){
    const [a,b,u,v,r,s]=set.points[i];
    x.push(a,u,r,null);y.push(b,v,s,null);
  }
  return {type:'scatter',mode:'lines',x,y,line:{color,width:1,dash:'dot'},
    opacity:.7,hoverinfo:'skip',showlegend:false};
}
function inspect(point) {
  const i=chart.data.findIndex(t=>t.uid==='inspection');
  if(i<0)return;
  const row=result[point?.data.meta?.direction]?.points[point.pointNumber];
  if(!row && !chart.data[i].x.length)return;
  const [a,b,u,v,r,s]=row||[];
  Plotly.restyle(chart,{x:[row?[a,u,r]:[]],y:[row?[b,v,s]:[]]},[i]);
}
function curves() {
  const exp=lastPreset?.id==='exponential', color=exp?['#4682b480','#808080',...baseColors.slice(2)]:baseColors;
  const hover='<b>%{x:.4~g}, %{y:.4~g}</b><extra></extra>';
  const line=(points,name,i)=>({x:points.map(p=>p?.[0]??null),y:points.map(p=>p?.[1]??null),
    name,mode:'lines',type:'scatter',line:{color:color[i],width:mobile()?1.8:2.35,simplify:false},connectgaps:false,
    hovertemplate:name+'<br>'+hover,showlegend:true});
  const samples=(set,i)=>({
    type:'scatter',mode:'markers',...positions(set,frame),
    uid:'samples'+i,legendgroup:'images'+i,meta:{direction:i===2?'forward':'reverse'},
    name:i===2?'Reflected samples':'Reverse reflection',
    marker:{color:color[i],size:set.points.map((_,j)=>set.tied[j]?12:set.clamped[j]?7:mobile()?4:5),
      symbol:set.points.map((_,j)=>set.tied[j]?'circle-open':set.clamped[j]?'square':'circle'),
      line:{width:set.tied.map(t=>t?2:0),color:color[i]}},
    customdata:set.points.map(([x,y,u,v],j)=>[Math.hypot(u-x,v-y),set.clamped[j]?' · endpoint':set.tied[j]?' · tie':'']),
    hovertemplate:'<b>(%{x:.5~g}, %{y:.5~g})</b><br>‖P − Q‖ = %{customdata[0]:.5~g}%{customdata[1]}<extra></extra>',
    showlegend:true});
  const guide=(set,i)=>({type:'scatter',mode:'lines+markers',...guideLine(set,frame),
    marker:{color:color[i],size:8,line:{color:'white',width:1}},line:{color:color[i],dash:'dot',width:1.8},
    showlegend:false,hoverinfo:'skip'});
  const combined=[
    line(result.original,exp?'Original curve':'Original  <i>f(x)</i>',0),
    line(result.mirror,exp?'Mirror (y-axis)':result.vertical===null?'Mirror  <i>g(x)</i>':'Vertical mirror',1),
    samples(result.forward,2)
  ];
  if(result.reverse) combined.push(samples(result.reverse,3));
  combined.push(guide(result.forward,2));
  if(result.reverse) combined.push(guide(result.reverse,3));
  const sets=[result.forward,result.reverse].filter(Boolean);
  sets.forEach((set,j)=>combined.push({type:'scatter',mode:'lines',...branchLines(set,frame),
    uid:'branches'+j,legendgroup:'images'+(j+2),hoverinfo:'skip',showlegend:false,
    line:{color:color[j+2],width:1.6,simplify:false},connectgaps:false}));
  if($('normals').checked)sets.forEach((set,j)=>combined.push({...rays(set,color[j+2]),legendgroup:'images'+(j+2)}));
  for(const [j,points] of [result.evolute,result.reverse_evolute].entries()) {
    if(!points?.length)continue;
    const overlay=line(points,j?'Reverse evolute':'Evolute',j);
    overlay.line={color:j?'#b04779':'#098674',width:1.7,dash:'dash'};
    combined.push(overlay);
  }
  combined.push({type:'scatter',uid:'inspection',x:[],y:[],mode:'lines+markers',hoverinfo:'skip',
    showlegend:false,line:{color:'#20385b',width:1.7},marker:{size:[6,9,6],color:'#20385b'}});
  return combined;
}
async function renderPlot(resizing=false) {
  updateTitle();
  const traces=curves();
  if(resizing && chart.data) traces.forEach((t,i)=>{t.visible=chart.data[i]?.visible??true;});
  await Plotly.react(chart,traces,buildLayout(),{displayModeBar:false,scrollZoom:true,doubleClick:false,
    responsive:false,displaylogo:false,showTips:false});
  if(!drawn) {
    chart.on('plotly_relayout',event=>{
      if(!('xaxis.range[0]' in event || 'yaxis.range[0]' in event))return;
      const a=chart.layout.xaxis.range, b=chart.layout.yaxis.range;
      isDefaultView=false;view=[...a,...b];writeBounds();
    });
    chart.on('plotly_hover',event=>inspect(event.points[0]));
    chart.on('plotly_unhover',()=>inspect(null));
    chart.on('plotly_doubleclick',()=>$('home').click());
    drawn=true;
  }
  lastPlotSize=chart.clientWidth+','+chart.clientHeight;
  writeBounds();
  // Keep the discreet rounded frame of the original Matplotlib legend.
  chart.querySelector('.legend .bg')?.setAttribute('rx','5');
}
new ResizeObserver(()=>{
  clearTimeout(resizeTimer);
  resizeTimer=setTimeout(()=>{
    if(!drawn||lastPlotSize===chart.clientWidth+','+chart.clientHeight)return;
    if(isDefaultView)view=initialView(homeBounds);
    renderPlot(true);
  },65);
}).observe(chart);

function updatePlayer() {
  const limit=maxFrame();
  $('progress').max=limit;
  $('progress').value=frame;
  $('progress').style.setProperty('--progress',(100*frame/limit)+'%');
  $('step').innerHTML=(currentMode()==='trace'?'Point ':'Step ')+'<strong>'+frame+'</strong> / '+limit;
  $('progress').setAttribute('aria-valuetext',$('step').textContent);
  $('play').ariaLabel=$('play').title=playing?'Pause':'Play';
  $('play').innerHTML=icon(playing?'pause':'play');
}
function move(step) {
  if(!drawn) return;
  frame=Math.max(0,Math.min(maxFrame(),step));
  updatePlayer();
  const version=++motionVersion;
  motionQueue=motionQueue.then(async()=>{
    if(version!==motionVersion) return;
    const sets=[result.forward,result.reverse].filter(Boolean);
    const layers=[...sets.map(s=>positions(s,frame)),...sets.map(s=>guideLine(s,frame)),...sets.map(s=>branchLines(s,frame))];
    await Plotly.restyle(chart,{x:layers.map(p=>p.x),y:layers.map(p=>p.y)},layers.map((_,i)=>i+2));
    chart.querySelector('.legend .bg')?.setAttribute('rx','5');
  }).catch(err=>{console.error(err);pause();alertPlot('Playback stopped. Try resetting the plot.',true);});
}
function pause() {
  clearTimeout(timer);playing=false;
  if(result)updatePlayer();
}
function start() {
  if(!drawn) return;
  playing=true;
  if(frame===maxFrame()) move(0);
  updatePlayer();
  function tick() {
    if(!playing)return;
    move(frame+1);
    if(frame===maxFrame()) pause();
    else next();
  }
  function next(){timer=setTimeout(tick,80/Number($('speed').value));}
  next();
}
$('play').onclick=()=>playing?pause():start();
$('restart').onclick=()=>{pause();move(0);};
$('finish').onclick=()=>{pause();move(maxFrame());};
$('progress').oninput=()=>{const n=Number($('progress').value);pause();move(n);};
$('mode').onchange=()=>{pause();move(0);};
document.addEventListener('visibilitychange',()=>{if(document.hidden)pause();});

function download(url,filename) {
  const link=document.createElement('a'); link.href=url; link.download=filename; link.click();
}
$('csv').onclick=()=>{
  if(!result)return;
  let csv='direction,source_x,source_y,mirror_x,mirror_y,reflected_x,reflected_y,clamped,tied\r\n';
  for(const dir of ['forward','reverse']) {
    const set=result[dir];
    set?.points.forEach((p,i)=>{csv+=[dir,...p,set.clamped[i],set.tied[i]].join(',')+'\r\n';});
  }
  const url=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  download(url,(lastPreset?.id||'reflection')+'.csv');
  setTimeout(()=>URL.revokeObjectURL(url),2000);
};
for(const format of ['png','svg']) $(format).onclick=async()=>{
  if(!drawn)return;
  pause();await motionQueue;
  try {
    const layout=buildLayout();
    layout.height+=44;
    layout.margin.t+=44;
    layout.title={text:$('title').textContent,x:.5,xanchor:'center',font:{size:mobile()?14:18}};
    const url=await Plotly.toImage({data:chart.data,layout},{format,width:layout.width,height:layout.height,scale:format==='png'?2:1});
    download(url,(lastPreset?.id||'reflection')+'.'+format);
  } catch(e){console.error(e);alertPlot('Image export failed. Try again after resetting the view.',true);}
};

async function init() {
  try {
    const res=await fetch('/api/presets');
    presets=await res.json();
    for(const p of presets) {
      const item=document.createElement('button');
      item.dataset.id=p.id; item.textContent=p.name;
      item.insertAdjacentHTML('beforeend',icon('check'));
      item.onclick=()=>{setPreset(p);$('preset').focus({preventScroll:true});};
      $('presets').appendChild(item);
    }
    await document.fonts.ready;
    setPreset(presets[0],true);
  } catch(err) {
    console.error(err);
    alertPlot('Unable to load the project. Refresh the page to retry.',true);
  }
}
init();
