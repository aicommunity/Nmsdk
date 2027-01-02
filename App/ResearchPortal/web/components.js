// This reader uses only the two reviewed RU dictionaries. Match their canonical
// digests against the approved edition in test_component_guide.py before indexing.
const files=[
  ['ComponentGuide.json','c600852007326ad3477502b690d8858c93176b61c58b760661ed6df5d8a48522'],
  ['properties.json','2048037e3bc5c872aa2a723eb9a25fecb94a2b9bb88d4f14f227e329b6d377ee']
];
const $=id=>document.getElementById(id);
const root=$('componentsBody'), heading=$('componentsTitle');
const scope={type:'Свойство типа',family:'Свойство группы',base:'Общее свойство'};
const systems={windows:'Windows',linux:'Linux',exclusive:'Только Windows'};
const scopes=Object.keys(scope);
const normalize=str=>str.toLowerCase().replaceAll('ё','е');
const words=str=>normalize(str).split(/[\s./]+/).filter(Boolean);
const address=(row,p)=>'#components/'+row.library+'/'+row.registered+(p?'/'+p.property:'');
const compact=x=>x.toLocaleString('ru-RU');
const pageSize=18;
let loading, index, returnTo='#components', previous, nextFocus;
function el(tag,cls='',text){
  const n=document.createElement(tag);if(cls)n.className=cls;
  if(text!==undefined)n.textContent=text;return n;
}
function wrap(tag,cls,...nodes){const n=el(tag,cls);n.append(...nodes);return n;}
function link(href,label,cls=''){
  const a=el('a',cls,label);a.href=href;return a;
}
function note(text){return el('p','cpNote',text);}
function paragraph(text){return el('p','',text);}
function tag(s,warning=false){return el('span',warning?'cpTag cpLimited':'cpTag',s);}
function title(text){
  heading.textContent=text;
  document.title=text+' · NeuroModeler';
}
function options(id,first,items,selected){
  const select=el('select');select.id=id;
  select.add(new Option(first,''));
  for(const [key,text] of items)select.add(new Option(text,key));
  select.value=selected;
  return select;
}
function field(name,input){return wrap('label','cpLabel',name,input);}
function search(id,placeholder,value=''){
  const input=el('input');input.type='search';input.autocomplete='off';input.id=id;
  input.placeholder=placeholder;input.value=value;input.maxLength=96;
  return input;
}
function platform(row){return row.linux?'Windows и Linux':'Только Windows';}
async function approved([file,expected]){
  const response=await fetch('/components/'+file);
  if(!response.ok)throw Error();
  const data=await response.json();
  const json=JSON.stringify(data,(_,v)=>v && typeof v==='object' && !Array.isArray(v)
    ?Object.fromEntries(Object.keys(v).sort().map(k=>[k,v[k]])):v);
  const bytes=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(json));
  if(Array.from(new Uint8Array(bytes),n=>n.toString(16).padStart(2,'0')).join('')!==expected)throw Error();
  return data;
}
async function load(){
  const [book,props]=await Promise.all(files.map(approved));
  const map=new Map(), families=new Map(Object.entries(book.families));
  const groups=new Map(props.components.map(group=>[address(group),group.properties]));
  let total=0;
  for(const row of book.components){
    const key=address(row), group=families.get(row.family);
    const list=groups.get(key).map(p=>({...p,term:normalize(p.property)}));
    total+=list.length;
    map.set(key,{...row,group,list,name:normalize(row.registered),
      identity:normalize([row.library,row.registered,row.cpp].join(' ')),
      description:normalize([group.title,row.purpose].join(' '))});
  }
  const rows=Array.from(map.values());
  const libraries=Array.from(new Set(rows.map(r=>r.library))).sort();
  return {map,rows,families,libraries,total};
}
function filters(hash){
  const picked=hash.split('?');
  if(picked[0]!=='components'||picked.length>2)return null;
  const param=new URLSearchParams(picked[1]);
  const keys=['query','platform','library','family','page'];
  for(const key of param.keys())if(!keys.includes(key)||param.getAll(key).length!==1)return null;
  const {query='',platform='',library='',family='',page='1'}=Object.fromEntries(param);
  if(query.length>96 || (platform&&!Object.hasOwn(systems,platform)) || (library&&!index.libraries.includes(library))
    || (family&&!index.families.has(family)) || !/^[1-9]\d{0,3}$/.test(page))return null;
  return {query,platform,library,family,page:Number(page)};
}
function url(params){
  const hash=new URLSearchParams();
  for(const [k,v] of Object.entries(params))if(v && (k!=='page'||v!==1))hash.set(k,v);
  return '#components'+(hash.size?'?'+hash:'');
}
// Every unmatched word must refer to the same property. Do not mix properties
// from different rows, even when their underlying C++ class is the same.
function find(filter){
  const hits=[], tokens=words(filter.query);
  if(filter.query.trim() && !tokens.length)return hits;
  const qualified=normalize(filter.query.trim()).match(/\.([a-z0-9_]+)$/)?.[1];
  const libraries=index.libraries.filter(name=>tokens.includes(normalize(name)));
  for(const row of index.rows){
    if(libraries.some(name=>name!==row.library))continue;
    if(filter.platform==='exclusive'?row.linux:filter.platform&&!row[filter.platform])continue;
    if(filter.family && row.family!==filter.family || filter.library && row.library!==filter.library)continue;
    const rest=tokens.filter(t=>!row.identity.includes(t) || t===qualified);
    const matches=rest.length?row.list.filter(p=>rest.every(t=>p.term.includes(t))):[];
    if(!matches.length && (qualified || !rest.every(t=>row.description.includes(t))))continue;
    const score=(tokens.includes(row.name)?8:0)+(tokens.some(t=>row.name.endsWith(t))?4:0)+
      (matches.some(p=>rest.includes(p.term))?2:0)+(!rest.length?1:0);
    hits.push({row,matches,score});
  }
  return hits.sort((a,b)=>b.score-a.score || a.row.name.localeCompare(b.row.name,'en'));
}
function card({row,matches}){
  const a=link(address(row),row.registered);a.dataset.component=row.registered;
  const item=wrap('article','panel cpCard',
    wrap('div','cpMeta',el('span','',row.library),tag(platform(row),!row.linux)),
    wrap('h2','',a),note(row.group.title),paragraph(row.purpose));
  if(matches.length){
    const props=wrap('div','cpHits',el('span','cpNote','Свойства'));
    for(const p of matches.slice(0,4))props.append(link(address(row,p),p.property));
    if(matches.length>4)props.append(link(address(row),'Ещё '+(matches.length-4)));
    item.append(props);
  }
  item.append(link(address(row),'Все свойства · '+row.list.length,'cpAll'));
  return item;
}
function catalog(hash){
  const f=filters(hash);
  if(!f)return false;
  const found=find(f), start=(f.page-1)*pageSize, end=Math.min(start+pageSize,found.length);
  if(f.page>1 && start>=found.length)return false;
  title('Компоненты и свойства');
  returnTo='#'+hash;
  const query=search('componentQuery','Например, PGenerator.Delay',f.query);
  const os=options('componentPlatform','Все платформы',Object.entries(systems),f.platform);
  const family=options('componentFamily','Все группы',Array.from(index.families,([k,v])=>[k,v.title])
    .sort((a,b)=>a[1].localeCompare(b[1],'ru')),f.family);
  const library=options('componentLibrary','Все библиотеки',index.libraries.map(x=>[x,x]),f.library);
  const submit=el('button','primary','Найти');submit.type='submit';
  const reset=link('#components','Сбросить фильтры');
  reset.onclick=()=>{if(location.hash==='#components'){query.value='';query.focus();}};
  const form=wrap('form','panel cpFilters',field('Компонент, класс или свойство',query),
    wrap('div','cpFiltersRow',field('Платформа',os),field('Библиотека',library),field('Группа',family)),
    wrap('div','cpTools',submit,reset));
  form.id='componentForm';form.setAttribute('role','search');
  function apply(focus){
    const target=url({query:query.value.trim(),platform:os.value,library:library.value,family:family.value});
    if(target===location.hash){$('componentCount').focus();return;}
    nextFocus=focus;location.hash=target;
  }
  form.onsubmit=e=>{e.preventDefault();apply('componentCount');};
  for(const control of [os,family,library])control.onchange=()=>apply(control.id);
  const count=el('p','cpCount',found.length?'Компоненты '+(start+1)+'–'+end+' из '+found.length:
    'Ничего не найдено. Проверьте имя свойства или снимите один из фильтров.');
  count.id='componentCount';count.tabIndex=-1;count.setAttribute('role','status');
  if(f.family){
    const full=el('span','cpChosen',index.families.get(f.family).title);
    full.id='componentGroupLabel';
    family.setAttribute('aria-describedby',full.id);
    count.append(full);
  }
  const lead=wrap('div','cpLead',
    paragraph('Справочник охватывает '+index.rows.length+' зарегистрированных типов компонентов. Для них описано '+compact(index.total)+
      ' свойств. Сверяйте библиотеку и имя регистрации. Один класс C++ может использоваться в нескольких вариантах.'),
    note('Платформы указаны по условиям регистрации в исходном коде. Наличие компонента в запущенной программе зависит от подключённых библиотек.'));
  const grid=wrap('div','cpList',...found.slice(start,end).map(card));grid.id='componentList';
  const tools=el('div','cpTools');tools.id='componentPages';
  if(start>0)tools.append(link(url({...f,page:f.page-1}),'← Назад','quiet'));
  if(end<found.length)tools.append(link(url({...f,page:f.page+1}),'Далее →','quiet'));
  root.replaceChildren(lead,form,count,grid,tools);
  if(!tools.childElementCount)tools.remove();
  return true;
}

function propCard(row,p,active){
  const name=link(address(row,p),p.property);name.dataset.property=p.property;
  if(active)name.setAttribute('aria-current','page');
  const box=wrap('article','panel cpProp',wrap('div','cpMeta',
    wrap(active?'h2':'h3','',name),tag(scope[p.scope])),paragraph(p.meaning));
  if(p.unit)box.append(wrap('p','cpUnit',el('strong','','Единица измерения'),el('span','',p.unit)));
  if(p.limits)box.append(wrap('div','cpLimits',el('strong','','Условия применения'),paragraph(p.limits)));
  return box;
}
function propertyList(row,prior){
  const query=search('componentFindProperty','Часть имени свойства');
  const count=el('p','cpNote');count.setAttribute('role','status');
  const list=el('div','cpProps');list.id='componentProperties';
  function draw(){
    const tokens=words(query.value);
    const matches=row.list.filter(p=>tokens.every(t=>p.term.includes(t)));
    count.textContent='Свойства '+matches.length+' из '+row.list.length;
    list.replaceChildren();
    for(const group of scopes){
      const rows=matches.filter(p=>p.scope===group);
      if(!rows.length)continue;
      for(const p of rows)list.append(propCard(row,p,false));
    }
    if(!matches.length)list.append(paragraph('Нет свойств с таким именем. Уточните запрос.'));
  }
  query.oninput=draw;
  query.onkeydown=e=>{
    if(e.key==='Escape'){e.preventDefault();query.value='';draw();}
  };
  if(prior?.row===row && prior.p)query.value=prior.filter||'';
  draw();
  return wrap('section','cpPropertyList',el('h2','','Свойства компонента'),
    wrap('div','cpTools',field('Поиск по свойствам '+row.registered,query),count),list);
}
function details(hash,prior){
  const parts=hash.split('/');
  if(parts.length!==3 && parts.length!==4)return false;
  const row=index.map.get('#'+parts.slice(0,3).join('/'));
  if(!row)return false;
  const p=row.list.find(prop=>prop.property===parts[3]);
  if(parts.length===4 && !p)return false;
  const name=row.registered;
  const box=wrap('article','panel cpSummary',
    wrap('div','cpMeta',el('span','',row.library),tag(platform(row),!row.linux)),
    el('h2','','Назначение'),paragraph(row.purpose));
  if(row.limit)box.append(wrap('div','cpLimits',el('strong','','Что учитывать'),paragraph(row.limit)));
  const context=wrap('aside','panel cpGroup',
    el('h2','',row.group.title),paragraph(row.group.purpose),note(row.group.limit),
    wrap('dl','cpIds',el('dt','','Библиотека'),el('dd','',row.library),
      el('dt','','Имя регистрации'),el('dd','',name),el('dt','','Класс C++'),el('dd','',row.cpp)),
    link(url({family:row.family}),'Открыть всю группу'),link('#help/component-property-editor','Редактор свойств'));
  const actions=wrap('div','cpTools',link(returnTo,'← К списку компонентов'));
  const filter=prior?.row===row?($('componentFindProperty')?.value||''):'';
  if(p){
    title(name+' · '+p.property);
    actions.append(link(address(row),'Все свойства '+name+' · '+row.list.length));
    const selected=propCard(row,p,true);
    selected.id='componentSelected';
    selected.append(link(url({query:p.property}),'Где ещё встречается '+p.property+'?'));
    root.replaceChildren(actions,wrap('div','cpLayout',wrap('div','cpLeft',selected,box),context));
  }else{
    title(name);
    root.replaceChildren(actions,wrap('div','cpLayout',box,context),propertyList(row,prior));
  }
  previous={row,p,filter};
  return true;
}
export async function show(hash,moveFocus){
  const active=()=>location.hash.slice(1)===hash && !$('components').hidden;
  if(!index){
    try{index=await(loading??=load());}
    catch{
      loading=null;
      if(active()){
        title('Справочник недоступен');
        root.replaceChildren(paragraph('Не удалось сверить обе части справочника. Проверьте комплект поставки и обновите страницу.'),link('#help','Открыть справку'));
      }
      return;
    }
  }
  if(!active())return;
  const prior=previous, focus=nextFocus;
  previous=nextFocus=null;
  const list=hash==='components'||hash.startsWith('components?');
  if(!(list?catalog(hash):details(hash,prior))){
    title('Адрес не найден');
    root.replaceChildren(paragraph('Проверьте библиотеку, точное имя регистрации и имя свойства.'),
      link('#components','К справочнику компонентов'));return;
  }
  const back=list?prior?.row && root.querySelector('[data-component="'+prior.row.registered+'"]'):
    prior?.p && previous.row===prior.row && !previous.p && root.querySelector('[data-property="'+prior.p.property+'"]');
  const selected=focus?$(focus):back;
  if(selected && moveFocus){
    selected.focus({preventScroll:true});
    selected.scrollIntoView({block:'center'});
  }else if(moveFocus)heading.focus({preventScroll:true});
}
