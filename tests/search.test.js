const {findEvidence}=require('../web/retrieval.js');
const assert=require('node:assert/strict');
const lines=[
 {text:'Tests: Example panel',label:'test'},
 {text:'Example Alpha   10 mg   Once daily 5 days',label:'medicine'},
 {text:'Example Beta   20 mg   Twice daily 7 days',label:'medicine'}
];
assert.deepEqual(findEvidence(lines,'What tests are listed?'),[lines[0]]);
assert.deepEqual(findEvidence(lines,'what is the frequency for beta?'),[lines[2]]);
assert.deepEqual(findEvidence(lines,'What medications are listed?'),lines.slice(1));
assert.deepEqual(findEvidence(lines,'missing medicine'),[]);
assert.deepEqual(findEvidence(lines,' '),lines);
console.log('5 source retrieval checks passed');
const {answerLines}=require('../web/retrieval.js');
const tests=[...lines,{text:'Report date: 2026-01-11',label:'date'},
 {text:'Demo Spring 45 AU 35-80',label:'lab'},
 {text:'Medicine | Strength | Duration',label:'other'}];
assert.deepEqual(answerLines(tests,'दवाइयाँ'),lines.slice(1));
assert.deepEqual(answerLines(tests,'तारीख'),[tests[3]]);
assert.deepEqual(answerLines(tests,'How often is Example Beta listed?'),[tests[2]]);
assert.deepEqual(answerLines(tests,'Lab results'),[tests[4]]);
assert.deepEqual(answerLines(tests,'Tests'),[tests[0],tests[4]]);
assert.deepEqual(answerLines(tests,'Which medicine should I take?'),[]);
assert.deepEqual(answerLines(tests,'What is the dose of Mystery?'),[]);
assert.deepEqual(answerLines(tests,'   '),[]);
assert.deepEqual(answerLines(tests,'Medicine'),lines.slice(1));
assert.deepEqual(answerLines(tests,'unknownword'),[]);
console.log('10 question and evidence checks passed');
