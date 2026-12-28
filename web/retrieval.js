/* Extractive document search. All results are verbatim, with page and line numbers.
   BM25 rewards words that occur on few lines. It never generates health advice. */
function findEvidence(lines,query) {
  const stop=new Set('a an and are at be by did do does for from has have how i in is it listed me my of on or please show the this to was were what when which with there here list report document scan printed tell'.split(' '));
  const tokens=s=>(s.toLowerCase().match(/[a-z0-9]+/g)||[]).filter(w=>!stop.has(w));
  const q=query.toLowerCase().trim();
  if(query.trim() && /[^\x00-\x7F]/.test(query) && !/[a-z0-9]/i.test(query)){
    return lines.filter(l=>l.text.toLowerCase().includes(q));
  }
  if(!q)return lines;
  const groups={medicine:'medicine',medicines:'medicine',medication:'medicine',medications:'medicine',dose:'medicine',dosage:'medicine',strength:'medicine',frequency:'medicine',duration:'medicine',test:'test',tests:'test',lab:'test',labs:'test',results:'lab',result:'lab',interval:'lab',intervals:'lab',range:'lab',ranges:'lab',date:'date'};
  const literal=lines.filter(l=>l.text.toLowerCase().includes(q));
  if(literal.length&&!Object.hasOwn(groups,q))return literal;
  const words=[...new Set(tokens(q))];
  const kinds=words.filter(w=>Object.hasOwn(groups,w)).map(w=>groups[w]);
  if(kinds.includes('lab'))kinds.splice(0,kinds.length,'lab');
  else if(kinds.includes('test'))kinds.push('lab');
  const terms=words.filter(w=>!Object.hasOwn(groups,w));
  const docs=lines.map(l=>tokens(l.text));
  const n=docs.length;
  const avg=docs.reduce((s,d)=>s+d.length,0)/n||1;
  const weight=terms.map(t=>{
    const df=docs.filter(d=>d.includes(t)).length;
    return Math.log(1+(n-df+0.5)/(df+0.5));
  });
  return lines.map((l,i)=>{
    const d=docs[i];
    if(kinds.length&&!kinds.includes(l.label))return {l,score:0};
    if(!terms.length)return {l,score:kinds.length?1:0};
    let hits=0,score=0;
    terms.forEach((t,j)=>{
       const freq=d.filter(w=>w===t).length;
       if(freq)hits++;
       score+=weight[j]*freq*2.2/(freq+1.2*(.25+.75*d.length/avg));
    });
    return {l,score:hits===terms.length?score:0};
  }).filter(r=>r.score>0).sort((a,b)=>b.score-a.score).map(r=>r.l);
}

function answerLines(lines,question){
  let q=question.trim().toLowerCase();
  if(!q||/\b(should|recommend|safe|change|increase|decrease|diagnose|diagnosis|instead|why|dangerous|take|stop|prescribe|cure)\b/.test(q))return [];
  const prompts={'दवाइयाँ':'medicines','जाँच':'tests','तारीख':'date','रिपोर्ट':'results'};
  const topic=prompts[q];
  if(typeof topic==='string')q=topic;
  else if(/[\u0900-\u097F]/.test(q))return [];
  q=q.replace(/\b(how often|how many times)\b/g,'frequency').replace(/\bhow long\b/g,'duration');
  return findEvidence(lines,q);
}
if(typeof module!=='undefined')module.exports={findEvidence,answerLines};
