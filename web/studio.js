'use strict';
const pages={
 home:['homeTab','',''],
 review:['reviewTab','Document review','Compare the fields with the original. Leave unclear medicine details blank.'],
 history:['savedTab','Scan history','Reviewed entries in this workspace. Original documents are not saved here.'],
 agenda:['agendaTab','Reminders','Choose review times yourself. Export a calendar alert for reminders when the app is closed.']
};
const iconBox=(icon,cls='')=>{
 const box=node('span',undefined,'medIcon '+cls),i=node('i');
 i.dataset.icon=icon;box.append(i);decorate(box);return box;
};
function pair(label,value){
 const row=node('div',undefined,'pair');row.append(node('b',label),node('span',value));return row;
}
function tile(icon,cls,title,desc,fn){
 const b=node('button',undefined,'tile'),info=node('span'),end=node('i');end.dataset.icon='right';
 info.append(node('b',title),node('small',desc));
 b.append(iconBox(icon,cls),info,end);b.onclick=fn;decorate(b);return b;
}
function blank(icon,headline,body){
 const panel=node('div',undefined,'blanks panel');
 panel.append(iconBox(icon),node('h3',headline),node('p',body));return panel;
}
function show(target){
 if(target==='review'&&!doc){$('new').onclick();return}
 screen=target;
 for(const [key,[tab]] of Object.entries(pages)){
   $(key).hidden=key!==target;
   $(tab).classList.toggle('active',key===target);
   $(tab).setAttribute('aria-current',key===target?'page':'false');
 }
 $('heading').hidden=target==='home';
 $('title').textContent=pages[target][1];$('sub').textContent=pages[target][2];
 $('count').textContent=historyItems.length;
 if(target==='home')overview();
 if(target==='history')drawHistory();
 if(target==='agenda')drawAgenda();
 if(target==='review'&&!viewText)fit();
 window.scrollTo(0,0);
}
for(const [key,[tab]] of Object.entries(pages))$(tab).onclick=()=>show(key);
$('homeNew').onclick=()=>$('new').onclick();
$('quick').onclick=()=>load('example/sample');
$('seeAll').onclick=()=>filterHistory('all');
const allNames=rec=>[...rec.rows,...rec.labs].map(r=>r.name).join(' · ');
const shortName=rec=>allNames(rec).length>58?allNames(rec).slice(0,57)+'…':allNames(rec);
const subtitle=rec=>(rec.sample?'Example · ':'')+(rec.date||'Undated')+' · Saved '+new Date(rec.created).toLocaleString();
function overview(){
 $('accountName').textContent=profile||'Sign in';
 $('role').textContent=profile?'PERSONAL':'GUEST';
 $('ocrState').textContent=hasOCR?'PDF, pasted text and printed image OCR available':'PDF text and paste available · Install Tesseract for photos';
 $('stats').replaceChildren();
 const counters=[
  ['file',historyItems.length,'Saved records',()=>filterHistory('all')],
  ['lab',historyItems.filter(s=>s.labs.length).length,'Lab reports',()=>filterHistory('labs')],
  ['calendar',tasks.filter(r=>!r.done).length,'Open reminders',()=>show('agenda')]
 ];
 for(const [icon,value,label,action] of counters){
   const btn=node('button',undefined,'panel'),text=node('span');
   text.append(node('b',String(value)),node('small',label));btn.append(iconBox(icon),text);
   btn.onclick=action;$('stats').append(btn);
 }
 $('sampleList').replaceChildren();
 for(const [name,icon,cls,title,subtitle] of [
    ['sample','pill','','Printed prescription','Two medicines and a lab request'],
    ['lab','lab','teal','Lab report','Compare four values against printed limits'],
    ['followup','history','teal','Follow-up report','Save both reports to compare results'],
    ['review','alert','amber','Unclear prescription','Check a missing field and a model disagreement']
 ])$('sampleList').append(tile(icon,cls,title,subtitle,()=>load('example/'+name)));
 const box=$('recents');box.replaceChildren();
 if(!historyItems.length){
   const empty=blank('save','Your history starts here','Open an example and check each entry. Records you save will appear here.');
   empty.className='blanks';box.append(empty);
 }
 historyItems.slice(0,4).forEach(rec=>box.append(tile(rec.labs.length?'lab':'file',rec.labs.length?'teal':'',shortName(rec),subtitle(rec),()=>details(rec))));
}
function profileModal(create=false){
 const c=openModal(profile?'Your local profile':create?'Create local profile':'Sign in on this computer');
 if(profile){
   c.append(node('h3',profile),node('p','Your session lasts up to 12 hours. Signing out clears the open scan and returns to this browser’s separate guest workspace.'));
   const signout=button('Sign out',null,'secondary',async()=>{
     if(editing&&!window.confirm('Sign out and discard unsaved edits?'))return;
     try{await api('logout','POST',{});editing=false;location.reload()}catch(e){c.append(node('p',e.message,'error'))}
   });
   c.append(signout);return;
 }
 c.append(node('p','Profiles keep separate histories on this computer. Guest entries stay in the guest workspace. Use a test passphrase and fictional data only. The database is unencrypted.'));
 const form=node('form');
 form.innerHTML='<label>Username<input required autocomplete="username" maxlength="32" minlength="3" pattern="[A-Za-z0-9_\\-]+" id="userName" placeholder="3–32 letters, digits, underscores or hyphens"></label><label>Passphrase<input type="password" id="pass" minlength="10" maxlength="128" required placeholder="At least 10 characters"></label>';
 const submit=button(create?'Create profile':'Sign in',null,'primary');
 submit.type='submit';form.append(submit);
 const err=node('p','','error');err.setAttribute('role','alert');
 c.append(form,err,button(create?'Already registered? Sign in':'Create a local profile','person','link',()=>profileModal(!create)));
 $('pass').autocomplete=create?'new-password':'current-password';
 form.onsubmit=async event=>{
   event.preventDefault();
   if(editing&&!window.confirm('Switch workspaces and discard unsaved edits?'))return;
   submit.disabled=true;busy=true;
   try{
     await api('profile/'+(create?'register':'login'),'POST',{username:$('userName').value,password:$('pass').value});
     editing=false;location.reload();
   }catch(e){err.textContent=e.message;submit.disabled=false}
   finally{busy=false}
 };
 $('userName').focus();
}
$('account').onclick=()=>{if(!busy&&!saving)profileModal()};

function filterHistory(kind){
 $('historySearch').value='';$('kind').value=kind;show('history');
}
$('kind').onchange=$('historySearch').oninput=drawHistory;
function drawHistory(){
 const el=$('records'),kind=$('kind').value,term=$('historySearch').value.trim().toLowerCase();
 const results=historyItems.filter(r=>(kind==='all'||r[kind].length)&&[allNames(r),r.tests,r.date].join(' ').toLowerCase().includes(term));
 el.replaceChildren();$('compare').disabled=historyItems.length<2;
 if(!historyItems.length){
   const empty=blank('history','No records yet','Check every row and save your first scan to start a history.');
   empty.append(button('Open sample','file','secondary',()=>load('example/sample')));el.append(empty);
 }else if(!results.length)el.append(blank('search','No matches','Try another name or change the filter.'));
 results.forEach(rec=>{
   const row=node('div',undefined,'historyRow panel'),info=node('div',undefined,'info'),actions=node('div',undefined,'actionGroup');
   info.append(node('h3',shortName(rec)),node('small',subtitle(rec)));
   const remove=button('Delete','trash','danger',()=>{
     const c=openModal('Delete saved scan?');
     c.append(node('p','This permanently removes this record and its local reminders. Exported copies stay on your device.'));
     c.append(button('Delete permanently','trash','danger',async()=>{
       try{
         await api('history/'+rec.id,'DELETE');
         historyItems=historyItems.filter(s=>s.id!==rec.id);tasks=tasks.filter(t=>t.scan!==rec.id);
         if(savedId===rec.id){stored=false;savedId=null;refresh()}
         closeModal();show('history');msg('Record deleted.');
       }catch(e){c.append(node('p',e.message,'error'))}
     }));
   });
   actions.append(button('View details','file','secondary',()=>details(rec)),remove);
   row.append(iconBox(rec.labs.length?'lab':'file'),info,actions);el.append(row);
 });
}
function details(rec){
 const c=openModal('Saved scan');
 c.append(node('small',subtitle(rec)));
 for(const row of rec.rows)c.append(pair(row.name,[row.strength||'Strength unclear',row.frequency||'Frequency unclear',row.duration||'Duration unclear'].join(' · ')));
 if(rec.tests)c.append(pair('Tests',rec.tests));
 for(const row of rec.labs)c.append(pair(row.name,row.value+' '+row.unit+' · '+row.low+' – '+row.high+' · '+rangeLabel(row)));
 const actions=node('div',undefined,'actionGroup');
 actions.append(button('Export JSON','download','secondary',()=>download('MedTrace-'+rec.id.slice(0,8)+'.json','application/json',JSON.stringify(rec,null,2))),
   button('Print / PDF','file','secondary',()=>printRecord(rec)),
   button('Review reminder','calendar','primary',()=>reminderForm(rec)));
 c.append(actions,node('p','Export contains the reviewed fields. Keep this fictional sample on your device.'));
}
function printRecord(rec){
 const sheet=$('printCopy');
 sheet.replaceChildren();
 sheet.append(node('h1','MedTrace · Review summary'),node('p','FICTIONAL SAMPLE  /  FOR SOFTWARE TESTING ONLY'),
   pair('Document date',rec.date||'Unspecified'),pair('Saved locally',new Date(rec.created).toLocaleString()));
 if(rec.rows.length)sheet.append(node('h2','Reviewed medicine fields'));
 for(const row of rec.rows)sheet.append(pair(row.name,[row.strength||'Strength unclear',row.frequency||'Frequency unclear',row.duration||'Duration unclear'].join(' · ')));
 if(rec.tests)sheet.append(pair('Tests listed',rec.tests));
 if(rec.labs.length)sheet.append(node('h2','Reviewed lab fields'));
 for(const row of rec.labs)sheet.append(pair(row.name,row.value+' '+row.unit+' · '+row.low+' – '+row.high+' · '+rangeLabel(row)));
 sheet.append(node('p','Human-reviewed demo data. Do not use for health or treatment decisions.'));
 closeModal();sheet.hidden=false;
 window.print();
}
window.addEventListener('afterprint',()=>{
 $('printCopy').hidden=true;$('printCopy').replaceChildren();
});
function compare(){
 const c=openModal('Compare saved records',true);
 c.append(node('p','Pick an earlier record on the left and a later one on the right. Only matching names and identical unit text are compared numerically.'));
 const selections=node('div',undefined,'delta'),result=node('div');c.append(selections,result);
 const selects=['Earlier','Later'].map((title,index)=>{
   const label=node('label',title),select=node('select');
   for(const [i,rec] of historyItems.entries()){
     const opt=node('option',(i+1)+' · '+(rec.date||'Undated')+' · '+shortName(rec));
     opt.value=rec.id;select.append(opt);
   }
   select.value=historyItems[1-index].id;label.append(select);selections.append(label);return select;
 });
 function render(){
   result.replaceChildren();
   const [a,b]=selects.map(sel=>historyItems.find(r=>r.id===sel.value));
   if(a===b){result.append(node('p','Choose two different records.'));return}
   if(a.date&&b.date&&a.date>b.date)result.append(node('p','Dates are in reverse order. The change is right minus left.','note'));
   for(const kind of ['labs','rows']){
     const norm=r=>r.name.trim().toLowerCase();
     const names=new Set([...a[kind],...b[kind]].map(norm));
     for(const name of names){
       const sets=[a,b].map(rec=>rec[kind].filter(r=>norm(r)===name));
       const x=sets[0][0],y=sets[1][0],lab=kind==='labs';
       const section=node('div',undefined,'inspect'),grid=node('div',undefined,'delta');
       section.append(node('h3',(x||y).name),grid);
       for(const list of sets){
         const cell=node('div');
         if(!list.length)cell.append(node('b','Absent'));
         for(const r of list)cell.append(node('b',lab?r.value+' '+r.unit:[r.strength,r.frequency,r.duration].map(v=>v||'—').join(' · ')));
         grid.append(cell);
       }
       if(lab&&x&&y){
          if(sets.every(set=>set.length===1)&&x.unit===y.unit){
            const diff=changeLabel(x.value,y.value);
            section.append(node('small','Change '+diff+' '+y.unit));
          }else section.append(node('small','No calculation · repeated name or different units'));
       }
       result.append(section);
     }
   }
 }
 selects.forEach(sel=>sel.onchange=render);render();
}
$('compare').onclick=compare;
function reminderForm(rec){
 const c=openModal('Add a review reminder');
 c.append(node('p','Choose a local time to revisit this sample. No medicine schedule is inferred. Import the calendar file to get an alert while MedTrace is closed.'));
 const form=node('form'),err=node('p','','error');
 form.innerHTML='<label>Local date and time<input type="datetime-local" required></label>';
 const field=form.querySelector('input'),submit=button('Save reminder','calendar','primary');
 submit.type='submit';form.append(submit);c.append(form,err);
 form.onsubmit=async e=>{
   e.preventDefault();const when=new Date(field.value);
   if(!(when>new Date())){err.textContent='Choose a future time.';return}
   submit.disabled=true;
   try{
     const task=await api('reminders','POST',{scan:rec.id,due:when.toISOString()});
     tasks.push(task);closeModal();show('agenda');msg('Reminder saved. Use Calendar for an external alert.');
   }catch(e){err.textContent=e.message;submit.disabled=false}
 };
}
function calendar(task){
 const format=d=>d.toISOString().replace(/[-:]/g,'').split('.')[0]+'Z';
 const dt=new Date(task.due);
 const text=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//MedTrace//Local Demo//EN','BEGIN:VEVENT',
   'UID:'+task.id+'@medtrace.local','DTSTAMP:'+format(new Date()),'DTSTART:'+format(dt),'DTEND:'+format(new Date(+dt+600000)),
   'SUMMARY:Review sample record','BEGIN:VALARM','TRIGGER:PT0M','ACTION:DISPLAY','DESCRIPTION:Review sample record',
   'END:VALARM','END:VEVENT','END:VCALENDAR',''].join('\r\n');
 download('MedTrace-review-reminder.ics','text/calendar',text);
}
function drawAgenda(){
 const panel=$('agenda');panel.replaceChildren();
 if(!tasks.length){
   const empty=blank('calendar','No reminders scheduled','Open a saved scan and select Review reminder. You choose the time.');
   empty.append(button('Open history','history','secondary',()=>filterHistory('all')));panel.append(empty);
 }
 [...tasks].sort((a,b)=>Number(a.done)-Number(b.done)||new Date(a.due)-new Date(b.due)).forEach(task=>{
   const rec=historyItems.find(r=>r.id===task.scan);if(!rec)return;
   const row=node('div',undefined,'historyRow panel'),info=node('div',undefined,'info'),actions=node('div',undefined,'actionGroup');
   const due=new Date(task.due),status=task.done?'Completed':due<=new Date()?'Due':'Upcoming';
   info.append(node('h3',status+' · '+due.toLocaleString()),button(shortName(rec),null,'link',()=>details(rec)));
   const modify=async removing=>{
     if(removing&&!window.confirm('Remove this local reminder?'))return;
     try{
       await api('reminders/'+task.id,removing?'DELETE':'PATCH',removing?undefined:{done:!task.done});
       if(removing)tasks=tasks.filter(t=>t.id!==task.id);else task.done=!task.done;
       drawAgenda();
     }catch(e){msg(e.message)}
   };
   if(!task.done)actions.append(button('Calendar','download','secondary',()=>calendar(task)));
   actions.append(button(task.done?'Reopen':'Done','check','secondary',()=>modify(false)),button('Remove','trash','danger',()=>modify(true)));
   row.append(iconBox('calendar',task.done?'teal':status==='Due'?'amber':''),info,actions);panel.append(row);
 });
}
setInterval(()=>{if(screen==='agenda'&&!$('modal').open)drawAgenda()},60000);

$('ask').onclick=()=>{
 const c=openModal('Ask this scan');
 c.append(node('p','Search the original extracted text, before your edits. Select a quote to check its page and line. This tool cannot answer medical questions.'));
 const search=node('form',undefined,'entry');
 search.innerHTML='<input required maxlength="180" aria-label="Question" placeholder="What tests are listed?"><button type="submit" class="primary">Find</button>';
 const input=search.querySelector('input'),chips=node('div',undefined,'chips'),result=node('div');result.id='answers';result.setAttribute('aria-live','polite');
 const run=q=>{
   input.value=q;result.replaceChildren();
   const lines=answerLines(doc.lines,q);
   if(!lines.length){
     result.append(node('div','No supported answer found. Try a name, “tests” or “date”.','note'));return;
   }
   result.append(node('p','Showing '+Math.min(12,lines.length)+' of '+lines.length+' matching source lines.'));
   for(const line of lines.slice(0,12)){
      const b=node('button',undefined,'evidence');
      b.append(node('small','Page '+line.page+' · Line '+line.line),node('span',line.text));
      b.onclick=()=>{closeModal();goToLine(doc.lines.indexOf(line))};result.append(b);
   }
 };
 for(const q of ['Medicines','Tests','Date','Lab results','दवाइयाँ','जाँच','तारीख'])chips.append(button(q,null,'',()=>run(q)));
 search.onsubmit=e=>{e.preventDefault();run(input.value)};
 c.append(search,chips,result);input.focus();
};
$('inspect').onclick=()=>{
 const c=openModal('How the fields were found',true);
 c.append(node('p','The line classifier selects medicine candidates. Rules copy literal fragments into the form. A separate model labels individual words as a second check. The right column shows its original predictions, including any mistakes.'));
 if(!allRows().some(r=>r.ref!=null))c.append(node('p','No extracted rows to inspect. Added entries are manual.'));
 for(const row of allRows()){
   if(row.ref==null)continue;
   const l=doc.lines[row.ref],section=node('div',undefined,'inspect');
   const source=button('Page '+l.page+' · Line '+l.line,'scan','link',()=>{closeModal();goToLine(row.ref)});
   section.append(source,node('p',l.text,'sourcetext'));
   if(l.ocr!=null)section.append(node('small','Lowest OCR word score on line · '+l.ocr+' / 100'));
   if(row.predictions){
     section.append(pair('Current fields','Token model'));
     for(const key of keys){
       const value=row.predictions.filter(p=>p.field===key).map(p=>p.text).join(' ');
       section.append(pair(key+' · '+(row[key]||'—'),value||'—'));
     }
   }else section.append(node('small','Rule-based lab table extraction · '+rangeLabel(row)));
   if(row.flags.length)section.append(node('small',row.flags.join(' · '),'flag'));
   c.append(section);
 }
};
$('metrics').onclick=async()=>{
 const c=openModal('Model results');
 const panel=node('div');c.append(panel);
 try{
   const res=await fetch('/web/benchmark.json');
   if(!res.ok)throw Error('Report unavailable');
   const b=await res.json(),line=b.line_classifier,word=b.field_tagger,d=b.development_set;
   panel.append(node('div',b.scope,'note'),node('p','F1 balances precision and recall. Macro F1 gives each label equal weight. The scores below measure different tasks.'));
   panel.append(node('h3','Line classification'),pair('Training lines',b.models.lines.train_size),pair('Synthetic holdout',line.lines+' lines'),pair('Macro F1',line.macro_f1));
   panel.append(node('h3','Word labels'),pair('Training lines',b.models.tokens.train_size),pair('Holdout with new names',word.unseen_name_lines+' lines'),pair('Token macro F1',word.token_macro_f1),pair('Every token correct',word.all_tokens_correct_lines+' / '+word.unseen_name_lines+' lines'));
   panel.append(node('h3','Sample extraction checks'),node('p',d.lines+' development examples, including '+d.expected_medicine_rows+' medicine rows.'));
   for(const [field,correct] of Object.entries(d.correct_fields))panel.append(pair(field,correct+' / '+d.expected_medicine_rows));
   for(const e of d.errors)panel.append(node('p','Missed '+(e.field||e.issue)+' in “'+e.line+'”.','note'));
 }catch{panel.append(node('p','The model report is unavailable. Run python benchmark.py with development dependencies.'))}
};
$('guide').onclick=()=>{
 const c=openModal('MedTrace guide');
 for(const [heading,detail] of [
   ['1. Start with fictional records','Open a dashboard example or choose New scan. Use a printed English PDF, paste text or install Tesseract with English data for scanned pages and photos.'],
   ['2. Check the original','Select any source link to jump to that line. Ask this scan retrieves exact quotes and supports the Hindi topic shortcuts. Model output compares your current fields with the token labels. Missing fields and rows are possible.'],
   ['3. Review every item','Check the date and test names. Fix the fields before marking rows Reviewed. For lab rows enter both limits printed on the source. The interval comparison is arithmetic only.'],
   ['4. Use your workspace','History stores reviewed fields in local unencrypted SQLite. Guest access depends on a 30-day browser cookie. Sign in before saving to keep a separate profile. No original file is stored in history.'],
   ['5. Explore changes','Save the lab report and follow-up, then choose Compare two in History. Open a record to export JSON or set a review reminder. Import its calendar file for an alert outside the app.']
 ])c.append(node('h3',heading),node('p',detail));
 const link=node('a','Download fictional PDF');link.href='/sample.pdf';link.download='MedTrace-example.pdf';c.append(link);
};
async function init(){
 decorate();
 try{
   const data=await api('history');
   historyItems=data.items;tasks=data.reminders;workspace=data.workspace;
   hasOCR=data.ocr;profile=data.profile;
   $('intro').hidden=true;show('home');
 }catch(e){
   $('intro').textContent='Unable to open the workspace. '+e.message;
   $('intro').append(node('br'),button('Retry',null,'secondary',()=>location.reload()));
 }
}
window.addEventListener('beforeunload',event=>{
 if(editing){event.preventDefault();event.returnValue=''}
});
init();
