'use strict';
// Lab input allows up to eight decimal places. Keep printed values exact, even at the limits.
function scaledValue(text){
 const [whole,fraction='']=text.trim().replace(/^[-+]/,'').split('.');
 const factor=text.trim().startsWith('-')?-1n:1n;
 return factor*BigInt((whole||'0')+fraction.padEnd(8,'0'));
}
function changeLabel(before,after){
 const delta=scaledValue(after)-scaledValue(before);
 const digits=String(delta<0n?-delta:delta).padStart(9,'0');
 const tail=digits.slice(-8).replace(/0+$/,'');
 return (delta<0n?'-':delta>0n?'+':'')+digits.slice(0,-8)+(tail?'.'+tail:'');
}
if(typeof module!=='undefined')module.exports={scaledValue,changeLabel};
