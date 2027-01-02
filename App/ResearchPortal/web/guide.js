// Typed, local-only manual. Source and links are checked in guide_bundle.py.
const $=id=>document.getElementById(id);
const input=$('guideSearch'), article=$('guideArticle'), dialog=$('guideFigure');
const tags=new Set('h1 h2 h3 p b strong div a ol ul li code img br hr table tr th td nav em kbd pre'.split(' '));
const sections=['Contents','Reader','Fig5','Results'];
const archive='fig5-archive', archiveTitle='Как читать график Fig5';
let loading, index, searchHash, current;
function el(tag, label) {
  const item=document.createElement(tag);
  if(label!==undefined)item.textContent=label;
  return item;
}
function link(path, label) {
  const a=el('a',label);
  a.href='#help/'+path;
  return a;
}
function componentEntry(){
  const q=input.value.trim(), entry=$('guideComponents');
  entry.href=q?'#components?query='+encodeURIComponent(q):'#components';
  entry.textContent=q?'Искать в компонентах и свойствах':'Справочник компонентов и свойств';
}
input.addEventListener('input',componentEntry);
function view(section, title, group, status=''){
  $('guideComponentEntry').hidden=section!=='Contents' && section!=='Results';
  componentEntry();
  for(const name of sections)$('guide'+name).hidden=name!==section;
  $('guideBranch').textContent=group;
  $('guideTitle').textContent=title;
  $('guideStatus').textContent=status;
  document.title=title+' · NeuroModeler';
}
function contents(book){
  const grid=$('guideContents');
  if(grid.childElementCount)return;
  for(const [i,group] of book.groups.entries()){
    const item=el('section'), list=el('ul'), heading=el('h2',group.title);
    item.className='panel';
    heading.prepend(el('span',String(i+1).padStart(2,'0')));
    for(const name of group.pages){
      const li=el('li');
      li.append(link(name,book.pages[name].title));
      list.append(li);
    }
    if(group.pages.includes('portal-runs')){
      const li=el('li');
      li.append(link(archive,archiveTitle));
      list.append(li);
    }
    item.append(heading,list);
    grid.append(item);
  }
}
function imagePath(key){
  return '/guide/'+key+'.png';
}
function render(node,book){
  if(typeof node==='string')return document.createTextNode(node);
  const [tag,meta,children]=node;
  if(!tags.has(tag))throw Error();
  const element=el(tag==='nav'?'div':tag);
  if(tag==='a'){
    if(meta.startsWith('figure/')){
      const key=meta.slice(7);
      if(!Object.hasOwn(book.figures,key))throw Error();
      element.dataset.zoom=key;
      element.href=imagePath(key);
      element.setAttribute('aria-haspopup','dialog');
    }else{
      if(!Object.hasOwn(book.pages,meta.split('/')[0]))throw Error();
      element.href='#help/'+meta;
    }
  }else if(tag==='img'){
    const [key,alt]=meta, figure=book.figures[key];
    if(!Object.hasOwn(book.figures,key))throw Error();
    element.alt=alt;
    element.width=figure.width;
    element.height=figure.height;
    element.src=imagePath(key);
  }else if(tag==='div'){
    element.className='manual-'+meta;
  }else if(/^h[1-3]$/.test(tag)){
    element.id='guide-'+meta;
    element.tabIndex=-1;
  }
  for(const child of children)element.append(render(child,book));
  return element;
}
article.addEventListener('click',event=>{
  const a=event.target.closest('a[data-zoom]');
  if(!a)return;
  event.preventDefault();
  const alt=a.querySelector('img')?.alt || article.querySelector('img[src="'+imagePath(a.dataset.zoom)+'"]')?.alt || a.textContent;
  $('guideCaption').textContent=alt;
  $('guideBig').alt=alt;
  $('guideBig').src=a.href;
  dialog.showModal();
});
$('guideDismiss').onclick=()=>dialog.close();

function plain(node){
  if(typeof node==='string')return node;
  const [tag,meta,children]=node;
  if(tag==='img')return meta[1];
  return children.map(plain).join(['li','tr','ol','ul','table'].includes(tag)?' ':'');
}
function normalized(s){
  return s.toLowerCase().replace(/ё/g,'е').replace(/\s+/g,' ').trim();
}
function buildIndex(book){
  const rows=[];
  for(const [name,page] of Object.entries(book.pages)){
    let row;
    // Some original contents pages nest whole sections inside a nav element.
    function add(node){
      if(Array.isArray(node)&&node[0]==='nav'){
        node[2].forEach(add);
        return;
      }
      if(Array.isArray(node)&&/^h[1-3]$/.test(node[0])){
        const title=plain(node).trim();
        row={page:page.title,path:name+'/'+node[1],title,body:''};
        rows.push(row);
      }else if(row)row.body+=' '+plain(node);
    }
    page.nodes.forEach(add);
  }
  rows.push({page:'Публикации',path:archive,title:archiveTitle,
             body:$('guideFig5').querySelector('article').textContent});
  return rows.map(row=>{
    row.body=row.body.replace(/\s+/g,' ').trim();
    row.heading=normalized(row.title);
    row.text=normalized(row.heading+' '+row.body);
    return row;
  });
}
function find(book,q){
  index??=buildIndex(book);
  const query=normalized(q), words=query.split(' '), list=$('guideResults');
  list.replaceChildren();
  const flag=/^--?[\w?-]+$/.test(q);
  const matches=index.filter(row=>flag?
    (Object.hasOwn(book.switches,q)&&row.path==='console/'+book.switches[q])||
    (Object.hasOwn(book.guiSwitches,q)&&row.path==='gui-start/'+book.guiSwitches[q])||
    (Object.hasOwn(book.serviceSwitches,q)&&book.serviceSwitches[q].some(id=>row.path==='service-start/'+id)):
    words.every(part=>row.text.includes(part)));
  const rank=row=>row.heading===query?3:row.heading.includes(query)?2:row.text.includes(query)?1:0;
  matches.sort((a,b)=>rank(b)-rank(a));
  for(const row of matches){
    const block=el('article'), title=el('h2');
    title.append(link(row.path,row.title));
    const offset=Math.max(0,normalized(row.body).indexOf(words[0])-56);
    const excerpt=(offset?'…':'')+row.body.slice(offset,offset+198)+(offset+198<row.body.length?'…':'');
    block.append(el('span',row.page),title);
    if(excerpt)block.append(el('p',excerpt));
    list.append(block);
  }
  const note=matches.length?'Найдено разделов — '+matches.length+'.':
    flag?'Ключ не найден. Проверьте регистр и число дефисов.':'Ничего не найдено. Попробуйте часть слова или имя параметра.';
  view('Results','Результаты поиска','Поиск',note);
}
function reader(book,name,id){
  const page=book.pages[name];
  const heading=id||page.entries[0].id;
  if(!page.entries.some(e=>e.id===heading))return false;
  const group=book.groups.find(g=>g.pages.includes(name));
  view('Reader',page.title,group.title);
  const back=$('guideBack'), menu=$('guideOutline');
  back.href=searchHash||'#help';
  back.textContent=searchHash?'← К результатам':'← Все разделы';
  if(current!==name){
    current=name;
    const items=page.nodes.map(n=>render(n,book));
    const start=items.findIndex(n=>n.tagName==='H1');
    // The title and breadcrumb live in the enclosing portal header.
    article.replaceChildren(...items.slice(start+1));
    if(name==='component-property-editor'){
      const note=el('p'), a=el('a','справочник компонентов и свойств');
      a.href='#components';a.id='guideEditorComponents';
      note.append('Чтобы уточнить назначение свойства, единицы измерения и ограничения, откройте ',a,'.');
      article.querySelector('p').after(note);
    }
    menu.replaceChildren();
    for(const e of page.entries.slice(1)){
      const a=link(name+'/'+e.id,e.title);
      if(e.level===3)a.className='guideChild';
      menu.append(a);
    }
  }
  for(const a of menu.children){
    if(a.hash==='#help/'+name+'/'+heading)a.setAttribute('aria-current','location');
    else a.removeAttribute('aria-current');
  }
  if(heading!==page.entries[0].id){
    const target=$('guide-'+heading);
    target.focus({preventScroll:true});
    target.scrollIntoView({block:'start'});
  }
  return true;
}
async function loadBook(){
  const response=await fetch('/guide.json');
  if(!response.ok)throw Error();
  const book=await response.json();
  if(book.version!==1||book.language!=='ru')throw Error();
  return book;
}
export async function show(hash,moveFocus){
  const book=await (loading??=loadBook().catch(error=>{loading=null;throw error;}));
  if(location.hash!=='#'+hash)return;
  if(dialog.open)dialog.close();
  if(moveFocus)$('guideTitle').focus({preventScroll:true});
  const [,name,part,...extra]=hash.split('/');
  if(!extra.length&&name==='search'&&part){
    let q='';
    try{q=decodeURIComponent(part).trim();}catch{}
    if(q&&q.length<=input.maxLength){
      searchHash='#'+hash;
      input.value=q;
      find(book,q);
      return;
    }
  }
  if(name===archive&&!part&&!extra.length){
    view('Fig5',archiveTitle,'Публикации');
    return;
  }
  if(!extra.length&&Object.hasOwn(book.pages,name)&&reader(book,name,part))return;
  input.value='';
  searchHash=null;
  contents(book);
  view('Contents','Справка NeuroModeler','Руководство',hash==='help'?
       'Ищите по заголовкам, тексту и именам параметров. Для ключей консоли важен регистр.':
       'Раздел не найден. Выберите страницу из содержания.');
}
$('guideForm').onsubmit=event=>{
  event.preventDefault();
  const q=input.value.trim();
  const target=q?'#help/search/'+encodeURIComponent(q):'#help';
  if(target===location.hash){
    window.scrollTo(0,0);
    $('guideTitle').focus({preventScroll:true});
  }else location.hash=target;
};
input.addEventListener('keydown',event=>{
  if(event.key==='Escape'){
    event.preventDefault();
    input.value='';
    componentEntry();
    location.hash='help';
  }
});
