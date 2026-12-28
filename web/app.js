'use strict';
const $ = id => document.getElementById(id);
const icons = {
 grid:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
 person:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
 lab:'M8 3h8m-6 0v7L3 20q0 1 1 1h16q1 0 1-1l-7-10V3M7 15h10',

 scan:'M3 9V5a2 2 0 0 1 2-2h4m6 0h4a2 2 0 0 1 2 2v4m0 6v4a2 2 0 0 1-2 2h-4m-6 0H5a2 2 0 0 1-2-2v-4M4 12h16',
 history:'M3 11a9 9 0 1 1 2 7M3 4v7h6m3-4v6l3 2',
 help:'M22 12a10 10 0 1 1-20 0a10 10 0 1 1 20 0M9 9a3 3 0 1 1 5 2.2c-1.2.9-2 1.2-2 2.8m0 3h.01',
 upload:'M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4M12 16V3m-5 5 5-5 5 5',
 file:'M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M8 13h8m-8 4h6',
 spark:'M10 4l2.25 6.75L19 13l-6.75 2.25L10 22l-2.25-6.75L1 13l6.75-2.25zM19 2v6m-3-3h6',
 expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
 search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
 shield:'M12 2 4 5v6c0 6 4 9 8 11 4-2 8-5 8-11V5zM8.5 12l2 2 5-5',
 plus:'M5 12h14M12 5v14',minus:'M5 12h14',right:'m9 6 6 6-6 6',left:'m15 6-6 6 6 6',
 save:'M6 3h12v18l-6-4-6 4z',x:'M6 6l12 12M6 18 18 6',
 pill:'M4 12 12 4a5.65 5.65 0 0 1 8 8l-8 8a5.65 5.65 0 0 1-8-8M8 8l8 8',
 trash:'M3 6h18M9 6V3h6v3m4 0-1 14a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1L5 6m5 4v7m4-7v7',
 alert:'M12 3 2 21h20zM12 10v4m0 3h.01',
 check:'M4 12l5 5L20 6',download:'M12 3v13m-5-5 5 5 5-5M4 17v4h16v-4',
 calendar:'M4 5h16v16H4zM8 3v4m8-4v4M4 10h16'
};
function decorate(root=document){
 root.querySelectorAll('i[data-icon]').forEach(el=>{
   el.setAttribute('aria-hidden','true');
   el.innerHTML='<svg viewBox="0 0 24 24"><path d="'+icons[el.dataset.icon]+'"/></svg>';
 });
}
function node(tag,content,cls){
 const el=document.createElement(tag);if(cls)el.className=cls;
 if(content!==undefined)el.textContent=content;return el;
}
function button(text,icon,cls,fn){
 const btn=node('button',undefined,cls);
 if(icon){const i=node('i');i.dataset.icon=icon;btn.append(i);decorate(btn)}
 btn.append(document.createTextNode(text));btn.onclick=fn;return btn;
}
function msg(text){
 $('toast').textContent=text;$('toast').hidden=false;
 clearTimeout(msg.timer);msg.timer=setTimeout(()=>$('toast').hidden=true,3700);
}
function openModal(title,big=false){
 const d=$('modal');d.classList.toggle('big',big);$('modalTitle').textContent=title;
 $('contents').replaceChildren(); if(!d.open)d.showModal();d.scrollTop=0;
 return $('contents');
}
const closeModal=()=>{if(!busy)$('modal').close()};
$('close').onclick=closeModal;
$('modal').oncancel=e=>{if(busy)e.preventDefault()};
$('modal').addEventListener('click',e=>{
 const r=$('modal').getBoundingClientRect();
 if(e.target===$('modal')&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))closeModal();
});
let workspace, profile, tasks=[], savedId;
let doc=null,historyItems=[],busy=false,hasOCR=false,zoom=1,page=0,viewText=false;
let editing=false,stored=false,isExample=false,saving=false, screen='home';
const keys=['name','strength','frequency','duration'];

async function api(path,method='GET',body){
 const opts={method,headers:{'X-MedTrace':'local'}};
 if(workspace)opts.headers['X-Workspace']=workspace;
 if(body instanceof FormData)opts.body=body;
 else if(body){opts.headers['Content-Type']='application/json';opts.body=JSON.stringify(body)}
 const res=await fetch('/api/'+path,opts);
 if(!res.ok){
    const err=await res.json().catch(()=>({}));
    throw Error(err.detail||'Something went wrong. Check the document and try again.');
 }
 return res.json();
}
$('new').onclick=()=>{
 if(saving||busy)return;
 const c=openModal('New scan');
 c.append($('newTemplate').content.cloneNode(true));decorate(c);
 if(!hasOCR)$('ocrNote').textContent='Tesseract is not installed. Use a PDF with selectable text or paste text.';
 const upload=file=>{
   if(!file||busy)return;
   if(file.size>8*1024*1024){$('err').textContent='Choose a file under 8 MB.';return}
   const form=new FormData();form.append('file',file);load('scan',form);
 };
 $('file').onchange=e=>upload(e.target.files[0]);
 $('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('drag')};
 $('drop').ondragleave=()=>$('drop').classList.remove('drag');
 $('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('drag');upload(e.dataTransfer.files[0])};
 $('extract').onclick=()=>{
   if(!$('pasted').value.trim()){$('err').textContent='Paste some fictional document text first.';return}
   load('text',{text:$('pasted').value});
 };

 if(editing)c.prepend(node('p','Starting another scan replaces unsaved edits.'));
 $('useLab').onclick=()=>load('example/lab');
 $('useSample').onclick=()=>load('example/sample');
 $('useReview').onclick=()=>load('example/review');
};
async function load(path,body){
 if(busy||saving)return;
 if(editing&&!window.confirm('Replace your current unsaved review?'))return;
 busy=true;
 $('home').inert=true;
 $('new').disabled=true;
 const error=$('modal').open?$('err'):null;
 if(error){error.textContent='Reading document…';$('contents').querySelectorAll('button,input').forEach(el=>el.disabled=true)}
 try{
    const result=await api(path,body?'POST':'GET',body);
    doc=result;page=0;zoom=1;isExample=path.startsWith('example/');editing=stored=false;
    allRows().forEach(row=>row.reviewed=false);
    savedId=null;
    $('warnings').textContent=doc.alerts.join(' ');
    $('warnings').hidden=!doc.alerts.length;
    $('scanSummary').textContent=doc.method+' · '+doc.lines.length+' source lines · '+doc.elapsed+' ms';
    $('modal').close();$('contents').replaceChildren();$('date').value=doc.date;$('tests').value=doc.tests;
    $('filename').textContent=doc.filename;$('filetype').textContent=doc.method;
    $('paper').removeAttribute('src');
    $('viewModes').hidden=!doc.images.length;
    $('filter').value='';show('review');view(!doc.images.length);renderRows();
 }catch(e){
   if(error)error.textContent=e.message;else msg(e.message);
 }finally{
    busy=false;$('home').inert=false;$('new').disabled=false;
    $('contents').querySelectorAll('button,input').forEach(el=>el.disabled=false);
 }
}
function fit(){
 if(!doc||viewText||!$('paper').naturalWidth)return;
 const ratio=$('paper').naturalWidth/$('paper').naturalHeight;
 const width=Math.min($('canvas').clientWidth-32,($('canvas').clientHeight-38)*ratio);
 $('paper').parentElement.style.width=Math.floor(width*zoom)+'px';
 $('zoomLabel').textContent=Math.round(zoom*100)+'%';$('less').disabled=zoom<=.75;$('more').disabled=zoom>=3;
}
function imagePage(){
 $('paper').onload=fit;$('paper').src=doc.images[page];
 $('prev').disabled=page===0;$('next').disabled=page+1===doc.images.length;
 $('page').textContent='Page '+(page+1)+' of '+doc.images.length;fit();
}
function view(text,highlight=-1){
 viewText=text;
 $('canvas').hidden=text;$('source').hidden=!text;
 $('zoom').hidden=$('pageTools').hidden=text;$('lineInfo').hidden=!text;
 $('docTab').classList.toggle('sel',!text);$('textTab').classList.toggle('sel',text);
 if(text){$('filter').value='';drawLines(highlight)}
 else imagePage();
}
function drawLines(highlight=-1){
 $('lines').replaceChildren();const term=$('filter').value.toLowerCase().trim();
 let target;
 findEvidence(doc.lines,term).forEach(l=>{
   const i=doc.lines.indexOf(l);
   const row=node('div',undefined,'line');
   row.append(node('span','P'+l.page+' · '+l.line),document.createTextNode(l.text));
   if(l.ocr!=null&&l.ocr<70)row.classList.add('outside');
   if(i===highlight){row.classList.add('highlight');target=row}
   $('lines').append(row);
 });
 $('lineInfo').textContent=$('lines').childElementCount+' lines · Page and line numbers shown';
 if(!$('lines').childElementCount)$('lines').append(node('p','No matching lines. Try a name, “medicines” or “tests”.','muted'));
 if(target)target.scrollIntoView({block:'nearest'});
}
$('filter').oninput=()=>drawLines();
$('docTab').onclick=()=>view(false);$('textTab').onclick=()=>view(true);
$('prev').onclick=()=>{page--;imagePage()};$('next').onclick=()=>{page++;imagePage()};
$('less').onclick=()=>{zoom-=.25;fit()};$('more').onclick=()=>{zoom+=.25;fit()};
$('zoomLabel').onclick=()=>{zoom=1;fit()};
$('expand').onclick=()=>{const c=openModal('Original document · page '+(page+1),true);const img=node('img');img.src=doc.images[page];img.alt='Enlarged document';c.append(img)};
window.addEventListener('resize',fit);
function changed(){editing=true;stored=false;refresh()}
function download(name,type,text){
 const a=node('a');a.download=name;a.href=URL.createObjectURL(new Blob([text],{type}));
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}

const labKeys=['name','value','unit','low','high'];
const allRows=()=>[...doc.rows,...doc.labs];
const collection=kind=>kind==='labs'?labKeys:keys;
const numeric=/^[-+]?(?:\d{1,10}(?:\.\d{1,8})?|\.\d{1,8})$/;
function validLab(row){
 return row.name.trim()&&row.unit.trim()&&['value','low','high'].every(k=>numeric.test(row[k].trim()))&&scaledValue(row.low)<=scaledValue(row.high);
}
function rangeLabel(row){
 if(!validLab(row))return 'Check the result, unit and both limits';
 if(scaledValue(row.value)<scaledValue(row.low))return 'Below printed interval';
 if(scaledValue(row.value)>scaledValue(row.high))return 'Above printed interval';
 return 'Within printed interval';
}
function metaChanged(){allRows().forEach(row=>row.reviewed=false);changed()}
$('date').oninput=metaChanged;$('tests').oninput=metaChanged;

function refresh(){
 for(const kind of ['rows','labs']){
   const isLab=kind==='labs';
   const cards=$(isLab?'labs':'meds').children;
   doc[kind].forEach((row,i)=>{
     const card=cards[i],check=card.querySelector('.check input');
     card.classList.toggle('done',row.reviewed);
     check.checked=row.reviewed;
     check.disabled=isLab?!validLab(row):!row.name.trim();
     const flags=[...row.flags];
     if(collection(kind).some(k=>!row[k].trim()))flags.unshift('Missing field');
     card.querySelector('.flag').textContent=flags.join(' · ');
     card.querySelectorAll('input[data-key]').forEach(input=>input.classList.toggle('missing',!row[input.dataset.key].trim()));
     if(isLab){
       const badge=card.querySelector('.range');
       badge.textContent=rangeLabel(row);
       badge.classList.toggle('outside',!badge.textContent.startsWith('Within'));
     }
   });
 }
 const n=allRows().length, checked=allRows().filter(r=>r.reviewed).length;
 const ready=n>0&&n===checked;
 $('medCount').textContent=doc.rows.length;$('labCount').textContent=doc.labs.length;
 $('empty').hidden=n!==0;$('add').disabled=doc.rows.length>=24;$('addLab').disabled=doc.labs.length>=40;
 $('progress').textContent=checked+' of '+n+' reviewed';$('progress').classList.toggle('done',ready);
 $('save').disabled=!ready||stored||saving;
 $('tip').textContent=saving?'Saving…':stored?'Saved. View this record in History.':ready?'Only reviewed data will be saved.':'Check each entry, then tick Reviewed.';
}
function goToLine(ref){
 page=doc.lines[ref].page-1;
 view(true,ref);
 $('source').scrollIntoView({block:'nearest'});
}
function renderRows(){
 for(const kind of ['rows','labs']){
   const isLab=kind==='labs';
   const target=$(isLab?'labs':'meds');
   target.replaceChildren();
   doc[kind].forEach((row,index)=>{
     const card=node('article',undefined,'med');
     card.innerHTML='<div class="medHead"><span class="medIcon"><i data-icon="'+(isLab?'lab':'pill')+'"></i></span><input class="name" data-key="name"><label class="check"><input type="checkbox">Reviewed</label></div><div class="medGrid"></div><div class="medFoot"><span class="flag"></span></div>';
     const grid=card.querySelector('.medGrid'),foot=card.querySelector('.medFoot');
     if(isLab){
       grid.classList.add('labGrid');
       card.append(node('div',undefined,'range'));
     }
     const mark=card.querySelector('.check input');
     mark.onchange=()=>{row.reviewed=mark.checked;changed()};
     const remove=button('','trash','glyph',()=>{
       const c=openModal('Remove this entry?');
       c.append(node('p','This removes the row from the current review. Saved records are unchanged.'));
       c.append(button('Remove entry','trash','danger',()=>{
         doc[kind].splice(index,1);closeModal();renderRows();changed();
       }));
     });
     remove.setAttribute('aria-label','Remove '+(isLab?'result ':'medicine ')+(index+1));
     card.querySelector('.medHead').append(remove);
     collection(kind).forEach(key=>{
       let input;
       if(key==='name'){
         input=card.querySelector('.name');input.placeholder=isLab?'Test name':'Medicine name';
       }else{
         const label=node('label',key[0].toUpperCase()+key.slice(1));input=node('input');
         input.dataset.key=key;input.placeholder=isLab?'—':'Unclear';label.append(input);grid.append(label);
       }
       input.value=row[key];input.maxLength=Math.max(key==='unit'?24:100,input.value.length);
       input.setAttribute('aria-label',(isLab?'Lab ':'Medicine ')+key+' '+(index+1));
       input.oninput=()=>{row[key]=input.value;row.reviewed=false;changed()};
     });
     if(row.ref!=null){
       const l=doc.lines[row.ref];
       foot.prepend(button('Source · P'+l.page+' line '+l.line,'scan','link',()=>goToLine(row.ref)));
     }
     decorate(card);target.append(card);
   });
 }
 refresh();
}
function addBlank(kind){
 const row=Object.fromEntries(collection(kind).map(k=>[k,'']));
 doc[kind].push({...row,reviewed:false,flags:[],ref:null});
 renderRows();changed();$(kind==='rows'?'meds':'labs').lastElementChild.querySelector('input').focus();
}
$('add').onclick=()=>addBlank('rows');
$('addLab').onclick=()=>addBlank('labs');
$('save').onclick=async()=>{
 if(saving||stored||!allRows().length||allRows().some(r=>!r.reviewed))return;
 const data={date:$('date').value||null,tests:$('tests').value.trim(),sample:isExample};
 for(const kind of ['rows','labs']){
   data[kind]=doc[kind].map(r=>Object.fromEntries([...collection(kind).map(k=>[k,r[k].trim()]),['reviewed',true]]));
   if(data[kind].some(r=>collection(kind).some(k=>r[k].length>100))){msg('Shorten fields to 100 characters before saving.');return}
 }
 saving=true;$('review').inert=true;refresh();
 try{
   const rec=await api('history','POST',data);
   historyItems.unshift(rec);stored=true;editing=false;savedId=rec.id;
   $('historySearch').value='';$('kind').value='all';
   show('history');msg('Reviewed record saved.');
 }catch(e){msg(e.message)}
 finally{saving=false;$('review').inert=false;refresh()}
};
