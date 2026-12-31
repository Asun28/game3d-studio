import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import crypto from 'node:crypto';
// Only run the reviewed exact sample; this VM is not a security boundary.
const bytes=fs.readFileSync(process.argv[2]);
const blob=crypto.createHash('sha1').update(Buffer.from('blob '+bytes.length+'\0')).update(bytes).digest('hex');
assert.equal(blob,'974115f5e76d7139460cda69b5aaf63565307ed5','Unexpected source; stop and review');
const src=bytes.toString('utf8');
const context=vm.createContext({AudioContext:class {}},{codeGeneration:{strings:false,wasm:false}});
const mod=new vm.SourceTextModule(src,{context});
await mod.link(()=>{throw new Error('unexpected import')});
await mod.evaluate({timeout:1000});
const z=mod.namespace.ZZFX;
const results=[];
for(const [attack,release] of [[0,.1],[.01,.15],[.02,.25]]){
  const samples=z.buildSamples(0.5,0,440,attack,.02,release);
  const expected=Math.trunc((attack*44100||9)+.02*44100+release*44100);
  assert.equal(samples.length,expected);
  assert(samples.every(Number.isFinite));
  const samples2=z.buildSamples(0.5,0,440,attack,.02,release);
  assert(samples.every((x,i)=>x===samples2[i]));
  results.push({len:expected,peak:Math.max(...samples.map(Math.abs)),deterministic:true});
}
console.log(JSON.stringify(results));
