const {scaledValue,changeLabel}=require('../web/numbers.js');
const assert=require('node:assert/strict');
assert.equal(changeLabel('8.4','7.9'),'-0.5');
assert.equal(changeLabel('8.4','8.40'),'0');
assert.equal(changeLabel('-1.2','1.3'),'+2.5');
assert.equal(changeLabel('9999999999.00000001','9999999999.00000002'),'+0.00000001');
assert.equal(changeLabel('-.5','+.2'),'+0.7');
assert.equal(scaledValue('  .07  '),7000000n);
console.log('6 printed-number checks passed');
