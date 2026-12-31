#!/usr/bin/env node
'use strict'
// Local, read-only agent adapter for the offline Game Technology Compatibility Inspector.
const fs = require('node:fs')
const path = require('node:path')
const {createHash} = require('node:crypto')
const g = require('./inspector/engine.cjs')
const files = {
  npm: ['package.json','package-lock.json'],
  upm: ['Packages/manifest.json','Packages/packages-lock.json'],
  neutral: ['game3d/manifest.json','game3d/lock.json']
}
function need(ok, code) { if (!ok) throw Error(code) }
function options(args) {
  const out = {phase:args.shift()}
  need(['recommend','adopt','template'].includes(out.phase),'PHASE_REQUIRED')
  while (args.length) {
    const key = args.shift()
    need(['--root','--profile','--select','--evidence','--card'].includes(key) && args.length &&
      !Object.hasOwn(out,key.slice(2)), 'ARGUMENT_INVALID')
    out[key.slice(2)] = args.shift()
    need(out[key.slice(2)]?.trim(),'EMPTY_OPTION')
  }
  return out
}
function reader(root) {
  const dir = fs.realpathSync(root)
  const known = new Map()
  let bytes = 0
  function local(name, optional=false) {
    need(typeof name==='string' && name.length<=512 && !name.includes('\\') &&
      !name.includes(':') && !name.includes('\0') && !path.isAbsolute(name),'PATH_INVALID')
    let current = dir
    for (const part of name.split('/')) {
      need(part && !part.startsWith('.') && part.trim()===part,'PATH_INVALID')
      current = path.join(current,part)
      const st = fs.lstatSync(current,{throwIfNoEntry:false})
      if (!st && optional) return null
      need(st && !st.isSymbolicLink(),'LOCAL_FILE_REQUIRED')
    }
    const st = fs.statSync(current)
    need(st.isFile() && st.size>0 && fs.realpathSync(current)===current,'LOCAL_FILE_REQUIRED')
    return {current,size:st.size}
  }
  function json(name, optional=false) {
    const entry = local(name,optional)
    if (!entry) return null
    need(entry.size<=12*1024**2,'INPUT_LIMIT')
    return g.parse(fs.readFileSync(entry.current,'utf8'))
  }
  function verify(name, expected, gate) {
    if (!known.has(name)) {
      const {current,size} = local(name)
      bytes += size
      need(bytes<=512*1024**2 && known.size<1024,'PROOF_LIMIT')
      const fd=fs.openSync(current,'r')
      const hash=createHash('sha256'), chunk=Buffer.alloc(65536)
      let start=''
      try {
        let read=0, n
        while ((n=fs.readSync(fd,chunk,0,chunk.length,null))>0) {
          if(!read) start=chunk.toString('utf8',0,Math.min(n,4096))
          read+=n
          need(read<=size,'PROOF_CHANGED')
          hash.update(chunk.subarray(0,n))
        }
        need(read===size,'PROOF_CHANGED')
      } finally { fs.closeSync(fd) }
      known.set(name,{sha:hash.digest('hex'),current,size,json:/^\s*\{/.test(start)})
    }
    const entry=known.get(name)
    need(entry.sha===expected,'PROOF_HASH_MISMATCH')
    if (entry.json && ['visual','materialBefore','materialAfter','reflectionMotion','materialFallback'].includes(gate)) {
      // A diagnostic report stays diagnostic regardless of key order or formatting.
      need(entry.size<=12*1024**2,'VISUAL_JSON_LIMIT')
      const data=fs.readFileSync(entry.current)
      need(createHash('sha256').update(data).digest('hex')===expected,'PROOF_CHANGED')
      const report=g.parse(data.toString('utf8'))
      need(!['INVENTORY','REVIEW','INVALID'].includes(report.status),'INVENTORY_IS_NOT_VISUAL_PROOF')
    }
  }
  return {json,verify}
}
async function main(args) {
  const opt=options(args)
  const {json,verify}=reader(opt.root || '.')
  if (opt.card) {
    need(/^[a-zA-Z0-9_][a-zA-Z0-9_-]*$/.test(opt.card) && !opt.profile && !opt.evidence,'CARD_INVALID')
    opt.profile='game3d/technology/'+opt.card+'/profile.json'
  }
  const raw=opt.profile==='-' ? g.parse(fs.readFileSync(0,'utf8')) :
    json(opt.profile || 'game3d/technology.json')
  if (opt.select) {
    const ids=opt.select.split(',').sort()
    need(Array.isArray(raw.selected) && ids.length===new Set(ids).size &&
      JSON.stringify(ids)===JSON.stringify([...raw.selected].sort()),'SELECTION_MISMATCH')
  }
  const profile=g.profile(raw)
  need(profile.selected.length===raw.selected?.length,'SELECTION_INVALID')
  if (opt.phase==='adopt' && profile.selected.length) need(opt.select,'SELECTION_REQUIRED')
  const [mf,lf]=files[profile.format]
  const manifest=json(mf,true), lock=json(lf,true)
  const evidence=opt.phase==='template' ? null :
    json(opt.card ? 'game3d/technology/'+opt.card+'/evidence.json' :
      opt.evidence || 'game3d/technology-evidence.json',!opt.evidence)
  const result=await g.inspect({profile:raw,manifest,lock,evidence})
  if (opt.phase==='template') {
    const tpl=g.template(result)
    tpl.source=''; tpl.build=''
    for (const e of Object.values(tpl.items)) e.artifactPath=''
    return [tpl,0]
  }
  const r=result.report, d=r.decision, selected=r.items.filter(i=>i.selected)
  const issues=[]
  if (profile.format==='npm' && json('npm-shrinkwrap.json',true)) issues.push('SHRINKWRAP_REQUIRES_ADAPTER')
  if (d.status==='eligible') {
    if (![evidence.source,evidence.build].every(x=>typeof x==='string' && x.trim() &&
      x.length<=256 && x.trim().toLowerCase()!=='unbuilt')) issues.push('BUILD_IDENTITY_REQUIRED')
    for (const row of selected) {
      const e=evidence.items[row.id]
      // Reject dates that cannot be today in any time zone. Keep the pure inspector clock-free.
      const latest=new Date(Date.now()+14*3600000).toISOString().slice(0,10)
      if (e.reviewDate>latest) issues.push(row.id+'/FUTURE_REVIEW')
      try {
        verify(e.artifactPath,e.artifactSHA256)
        for (const gate of result.spec[row.id].required) {
          const ref=e.gates[gate]
          verify(ref.ref,ref.sha256,gate)
        }
      } catch(err) {
        issues.push(row.id+'/'+safe(err))
      }
    }
  }
  if (issues.length) {
    d.blockers.push(...issues)
    d.status='blocked'
    d.admission='blocked'
  }
  const eligible=selected.length>0 && d.status==='eligible' && d.admission==='eligible'
  const receipt=eligible && opt.phase==='adopt' ? {
    source:evidence.source, build:evidence.build,
    sha256:await g.digest(['game3d/technology/v1',r.binding,evidence])
  } : null
  const output={schema:'game3d/technology/v1',phase:opt.phase,binding:r.binding,
    catalogDate:r.catalogDate,profile:r.profile,project:r.project,decision:d,receipt,
    candidates:selected.map(({id,status,failed,missing,requirements,next})=>
      ({id,screening:status,failed,missing,requirements,next}))}
  const code=eligible || (opt.phase==='recommend' && d.status==='keep') ? 0 :
    d.status==='pilot' ? 2 : 3
  return [output,code]
}
function safe(err) {
  return /^[A-Z_]{3,60}$/.test(err.message) ? err.message : 'INPUT_ERROR'
}
if (require.main===module) main(process.argv.slice(2)).then(([output,code])=>{
  console.log(JSON.stringify(output))
  process.exitCode=code
}).catch(err=>{
  console.log(JSON.stringify({schema:'game3d/technology/v1',decision:{
    status:'blocked',admission:'blocked',blockers:[safe(err)],autoApply:false},receipt:null}))
  process.exitCode=4
})
module.exports={main}
