'use strict'
const GTI=(()=>{
const node=typeof module==='object'
const sv=node?require('./semver.cjs'):SV, catalog=node?require('./catalog.json'):CAT
const dict=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)
const ok=(x,s='INPUT_INVALID')=>{if(!x)throw Error(s)}
const keys=Object.keys, has=(a,b)=>Object.hasOwn(a,b)
const token=x=>typeof x==='string'&&/^(?:@[a-z0-9_.-]+\/)?[a-z0-9_][a-z0-9._-]{0,109}$/i.test(x)&&!['constructor','__proto__','prototype'].includes(x)
const text=x=>typeof x==='string'&&x.trim().length>0&&x.length<=256
const hash=x=>typeof x==='string'&&/^[a-f0-9]{64}$/.test(x)&&!/^0+$/.test(x)
const unique=a=>[...new Set(a)].sort()
const stable=x=>Array.isArray(x)?'['+x.map(stable).join(',')+']':dict(x)?'{'+keys(x).sort().map(k=>JSON.stringify(k)+':'+stable(x[k])).join(',')+'}':JSON.stringify(x)
async function digest(x){
 const bytes=new TextEncoder().encode(stable(x))
 const result=await globalThis.crypto.subtle.digest('SHA-256',bytes)
 return Array.from(new Uint8Array(result),v=>v.toString(16).padStart(2,'0')).join('')
}
function parse(raw){
 ok(typeof raw==='string'&&raw.length<=12*1024**2,'INPUT_LIMIT')
 raw=raw.replace(/^\uFEFF/,'')
 let v
 try{v=JSON.parse(raw)}catch{throw Error('INVALID_JSON')}
 ok(dict(v),'OBJECT_REQUIRED')
 // JSON.parse accepts duplicate keys. Reject these before making decisions, including escaped names.
 const stack=[]
 for(const m of raw.matchAll(/"(?:[^"\\]|\\.)*"\s*:?|[{}\[\]]/g)){
  const t=m[0]
  if(t==='{'||t==='['){stack.push(new Set());ok(stack.length<=60,'DEPTH_LIMIT')}
  else if(t==='}'||t===']')stack.pop()
  else if(t.endsWith(':')){
   const k=JSON.parse(t.slice(0,-1))
   ok(!['__proto__','constructor','prototype'].includes(k),'RESERVED_KEY')
   ok(!stack.at(-1).has(k),'DUPLICATE_KEY');stack.at(-1).add(k)
  }
 }
 return v
}
function range(x){
 if(!text(x)||x.split('||').some(t=>!t.trim())||x.split('||').length>16)return null
 try{return new sv.Range(x)}catch{return null}
}
function version(x){return text(x)&&!!sv.valid(x)&&!sv.prerelease(x)}
// For stable versions a non-empty intersection starts at zero or one of the lower bounds.
function joint(ranges){
 const rs=ranges.map(range)
 if(rs.some(r=>!r))return {state:'unknown'}
 const starts=new Set(['0.0.0'])
 for(const r of rs)for(const set of r.set)for(const c of set){
  if(!c.value||c.operator.startsWith('<'))continue
  const v=c.semver,b=[v.major,v.minor,v.patch].join('.')
  if(c.operator==='>'&&!v.prerelease.length){const next=sv.inc(b,'patch');if(next)starts.add(next)}
  else starts.add(b)
 }
 const witness=[...starts].sort(sv.compare).find(v=>rs.every(r=>r.test(v)))
 return witness?{state:'overlap',witness}:{state:'disjoint'}
}
function licMatches(label,spdx){
 const a=label.toLowerCase(),b=spdx.toLowerCase()
 return a===b||a.startsWith(b+' ')||a.startsWith(b+';')
}
// Conservative screening only. A restricted alternative needs explicit rights review.
function restricted(label, policy){
 const value=label.toLowerCase().trim()
 const tokens=new Set(value.split(/[()\s]+/))
 return policy.some(id=>value===id.toLowerCase().trim()||tokens.has(id.toLowerCase().trim()))
}
function validDate(s){return typeof s==='string'&&/^\d{4}-\d\d-\d\d$/.test(s)&&!isNaN(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s}
const standard=['license','assetRights','notices','dependencyGraph','hooks','permissions','advisories','security','platform','functional','performance','visual','saves','negativeControl','recovery','rollback','adapter','release','noExtraCost']
const defaults={format:'npm',platform:'web',target:'unspecified',offline:true,commercial:true,selected:[],custom:[],denyLicenses:[],os:'',cpu:'',reviewFrom:''}
function profile(raw={}){
 ok(dict(raw),'PROFILE_INVALID')
 const p={...defaults,...raw}
 ok(!has(raw,'materialReview')||typeof raw.materialReview==='boolean','MATERIAL_POLICY_INVALID')
 ok(keys(raw).every(k=>has(defaults,k)||k==='materialReview'),'PROFILE_UNKNOWN_FIELD')
 ok(['npm','upm','neutral'].includes(p.format)&&['web','native','other'].includes(p.platform)&&text(p.target)&&typeof p.offline==='boolean'&&typeof p.commercial==='boolean','PROFILE_INVALID')
 ok(Array.isArray(p.custom)&&p.custom.length<=60&&Array.isArray(p.selected)&&p.selected.every(token)&&p.selected.length<=85,'SELECTION_INVALID')
 ok(p.reviewFrom===''||validDate(p.reviewFrom),'REVIEW_FROM_INVALID')
 ok(Array.isArray(p.denyLicenses)&&p.denyLicenses.length<=100&&p.denyLicenses.every(text)&&[p.os,p.cpu].every(t=>t===''||token(t)),'POLICY_INVALID')
 let ids=catalog.items.map(x=>x.id),names=catalog.items.map(x=>x.package).filter(Boolean)
 const custom=p.custom.map(c=>{
  ok(dict(c)&&token(c.id)&&!ids.includes(c.id)&&text(c.name)&&token(c.package)&&!names.includes(c.package)&&version(c.version)&&['web','native','any','other'].includes(c.platform)&&['verify','requires-network'].includes(c.offline)&&text(c.license)&&dict(c.peers)&&keys(c.peers).length<=30&&keys(c.peers).every(k=>token(k)&&text(c.peers[k])),'CUSTOM_INVALID')
  ok(!c.scope||['tool','runtime','engine'].includes(c.scope),'CUSTOM_SCOPE')
  ids.push(c.id);names.push(c.package)
  return {id:c.id,name:c.name,package:c.package,scope:c.scope||'runtime',category:'项目自定义',platform:c.platform,version:c.version,peers:c.peers,optionalPeers:[],license:c.license,offline:c.offline,artifacts:[],checks:'按项目预算复测正反例和回滚。',review:'项目提供的候选，需核查来源。'}
 })
 ok(p.selected.every(id=>ids.includes(id)),'UNKNOWN_CANDIDATE')
 return {...p,selected:unique(p.selected),custom}
}
const dependencyFields=['dependencies','devDependencies','optionalDependencies','peerDependencies']
function project(m,l,p){
 const issues=[],warnings=[],deps=Object.create(null),pins=Object.create(null),licences=Object.create(null),sources=Object.create(null)
 const fail=(code,key)=>issues.push(code+(key?'/'+key:''))
 const warn=(code,key)=>warnings.push(code+(key?'/'+key:''))
 let count=0,hookCount=0,integrityGaps=0,peerCount=0
 const essential=new Set(catalog.items.concat(p.custom).filter(d=>p.selected.includes(d.id))
  .flatMap(d=>[d.package,...keys(d.peers).filter(k=>!d.optionalPeers.includes(k))]))
 const npm=p.format==='npm'
 if(!dict(m))fail('MANIFEST_MISSING')
 else if(npm&&!['name','version','dependencies','devDependencies','optionalDependencies','peerDependencies','private'].some(k=>has(m,k)))fail('MANIFEST_UNRECOGNISED')
 if(!dict(l))fail('LOCK_MISSING')
 m=m||{};l=l||{}
 if(!npm&&!dict(m.dependencies))fail('DEPENDENCIES_MISSING')
 if(m.workspaces||m.overrides||m.resolutions)fail('UNSUPPORTED_RESOLUTION')
 if(npm&&m.packageManager&&!/^npm@/.test(m.packageManager))fail('MANAGER_MISMATCH')
 if(m.scripts&&keys(m.scripts).some(k=>/install|prepare|publish/.test(k)))hookCount++
 for(const field of dependencyFields){
  if(has(m,field)&&!dict(m[field])){fail('BAD_DEPENDENCIES');continue}
  for(const [k,v] of Object.entries(m[field]||{})){
   ok(token(k),'PACKAGE_NAME_INVALID')
   if(!range(v))fail('RANGE_UNKNOWN',k)
   if(deps[k]&&deps[k]!==v)fail('MULTIPLE_ROOT_SPECS',k)
   deps[k]=v
  }
 }
 const entries=npm?l.packages:l.dependencies
 if(npm&&(![2,3].includes(l.lockfileVersion)||!dict(entries)||!dict(entries[''])))fail('LOCK_FORMAT')
 if(!npm&&(!dict(entries)||l.lockfileVersion||l.packages))fail('LOCK_FORMAT')
 if(npm&&has(l,'dependencies')&&l.lockfileVersion===2){
  if(!dict(l.dependencies))fail('LOCK_FORMAT')
  else for(const [k,v] of Object.entries(l.dependencies))if(!token(k)||!dict(v)||v.version!==entries?.['node_modules/'+k]?.version)fail('LEGACY_LOCK_DRIFT')
 }
 if(npm&&dict(entries?.[''])){
  const root=entries['']
  for(const k of ['name','version'])if(m[k]&&((root[k]&&root[k]!==m[k])||(l[k]&&l[k]!==m[k])))fail('LOCK_ROOT_DRIFT',k)
  for(const f of dependencyFields)if(stable(m[f]??{})!==stable(root[f]??{}))fail('LOCK_ROOT_DRIFT',f)
 }
 if(dict(entries)){
  ok(keys(entries).length<=20000,'LOCK_LIMIT')
  const graph=new Map()
  for(const [path,row] of Object.entries(entries)){
   if(npm&&path==='')continue
   let parts=npm?path.split('node_modules/'):[path],k=parts.at(-1)
   if(!token(k)||npm&&(parts.length<2||parts[0]!==''||parts.length>32||parts.slice(1,-1).some(s=>!s.endsWith('/')||!token(s.slice(0,-1))))){fail('UNSUPPORTED_PATH');continue}
   count++
   if(!dict(row)){fail('BAD_LOCK_ENTRY',k);continue}
   if(row.link||row.name&&row.name!==k||row.resolved&&(!/^https:\/\//.test(row.resolved)||/@/.test(row.resolved.split('/')[2])))fail('SOURCE_REVIEW',k)
   if(p.format==='upm'&&!['registry','builtin'].includes(row.source))fail('SOURCE_REVIEW',k)
   if(typeof row.license==='string'&&restricted(row.license,p.denyLicenses))fail('DENIED_LOCK_LICENSE',k)
   if(p.denyLicenses.length && has(row,'license') && !text(row.license))fail('LICENSE_REVIEW',k)
   for(const field of ['os','cpu']){
    if(!has(row,field))continue
    const rules=row[field],target=p[field]
    if(!Array.isArray(rules)||!rules.every(text)){fail('PLATFORM_RULE_INVALID',k);continue}
    if(!target){warn('HOST_UNSPECIFIED');continue}
    if(rules.includes('!'+target)||rules.some(t=>!t.startsWith('!'))&&!rules.includes(target)&&!rules.includes('any')){
     if(row.optional&&!essential.has(k))warn('OPTIONAL_HOST_FILTER')
     else fail('HOST_MISMATCH',k)
    }
   }
   if(!version(row.version))fail('UNSTABLE_OR_INVALID_PIN',k)
   if(row.hasInstallScript||row.scripts)hookCount++
   if(npm&&!/^sha(256|384|512)-[A-Za-z0-9+/]{43,}={0,2}$/.test(row.integrity||''))integrityGaps++
   if(p.format==='neutral'&&!hash(row.sha256))integrityGaps++
   if(parts.length===(npm?2:1)){
    pins[k]=row.version
    if(typeof row.license==='string'&&/^[A-Za-z0-9 +.()-]{1,80}$/.test(row.license))licences[k]=row.license
    sources[k]=row
   }else if(k==='three'||p.custom.some(c=>has(c.peers,k)))fail('DUPLICATE_RUNTIME',k)
   graph.set(path,row)
  }
  let edges=0
  for(const [path,row] of graph){
   for(const f of ['dependencies','optionalDependencies','peerDependencies']){
    if(has(row,f)&&!dict(row[f])){fail('BAD_DEPENDENCIES');continue}
    for(const [k,v] of Object.entries(row[f]||{})){
     ok(++edges<=100000&&token(k),'GRAPH_LIMIT_OR_NAME')
     const peer=f==='peerDependencies'
     if(peer)peerCount++
     let parent=peer?path.slice(0,path.lastIndexOf('node_modules/')).replace(/\/$/,''):path
     let match
     if(!npm)match=graph.get(k)
     else while(true){
      match=graph.get((parent?parent+'/':'')+'node_modules/'+k)
      if(match||!parent)break
      parent=parent.slice(0,parent.lastIndexOf('node_modules/')).replace(/\/$/,'')
     }
     if(!match&&(f==='optionalDependencies'||peer&&row.peerDependenciesMeta?.[k]?.optional===true))continue
     if(!match)fail(peer?'LOCK_PEER_MISSING':'EDGE_MISSING',k)
     else if(!range(v)||!sv.satisfies(match.version,v))fail(peer?'LOCK_PEER_MISMATCH':'EDGE_MISMATCH',k)
    }
   }
  }
 }
 for(const [k,v] of Object.entries(deps)){
  if(!has(pins,k)){
   if(m.peerDependenciesMeta?.[k]?.optional===true&&!m.dependencies?.[k]&&!m.devDependencies?.[k])continue
   fail('PIN_MISSING',k)
  }else if(!range(v)||!sv.satisfies(pins[k],v))fail('PIN_OUTSIDE_MANIFEST',k)
 }
 if(hookCount)warn('HOOK_REVIEW')
 if(integrityGaps)warn('INTEGRITY_GAPS')
 if(p.target==='unspecified')warn('TARGET_REQUIRED')
 // Missing peer metadata in the lock cannot erase an audited constraint on an installed revision.
 for(const d of catalog.items.concat(p.custom)){
  if(!d.package||!d.version||pins[d.package]!==d.version)continue
  for(const [name,r] of Object.entries(d.peers)){
   if(d.optionalPeers.includes(name)&&!pins[name])continue
   if(!pins[name]||!sv.satisfies(pins[name],r))fail('INSTALLED_PEER_CONFLICT',d.package)
  }
 }
 return {issues:unique(issues),warnings:unique(warnings),deps,pins,licences,sources,metrics:{direct:keys(deps).length,locked:count,peerCount,hookCount,integrityGaps}}
}
function checkEvidence(e,spec){
 const missing=[],failed=[]
 if(e===undefined)return {missing:['EVIDENCE_MISSING'],failed}
 if(!dict(e)||e.binding!==spec.binding)return {missing,failed:['EVIDENCE_STALE']}
 if(!dict(e.gates)||keys(e.gates).length>100||!keys(e.gates).every(token))return {missing,failed:['GATES_INVALID']}
 for(const key of keys(e.gates))if(e.gates[key]?.result==='fail')failed.push('FAILED/'+key)
 for(const key of spec.required){
  const g=e.gates[key]
  if(!dict(g)||g.result!=='pass'||!hash(g.sha256)||!text(g.ref))missing.push('GATE/'+key)
 }
 if(!/^[a-f0-9]{40}$/.test(e.sourceCommit)||/^0+$/.test(e.sourceCommit)||spec.commit&&e.sourceCommit!==spec.commit)missing.push('SOURCE_COMMIT')
 if(!hash(e.artifactSHA256))missing.push('ARTIFACT_DIGEST')
 if(!text(e.toolchain)||!text(e.rollback)||!text(e.baselineRevision)||!text(e.outcome)||!text(e.risks)||!text(e.migration)||!text(e.recheck)||!text(e.pilot)||!text(e.source))missing.push('REVIEW_RECORD')
 if(!validDate(e.reviewDate))missing.push('REVIEW_DATE')
 else if(spec.reviewFrom&&e.reviewDate<spec.reviewFrom)failed.push('REVIEW_EXPIRED')
 const a=e.baseline,b=e.candidate
 const fields=['route','seed','camera','scene','device','resolution','buildSettings']
 if(spec.required.includes('materialBefore')){
  fields.push('lighting','exposure','displayTransform','renderer')
  const before=e.gates.materialBefore,after=e.gates.materialAfter
  if(hash(before?.sha256)&&before.sha256===after?.sha256)failed.push('IDENTICAL_MATERIAL_CAPTURES')
  const stills=[before?.sha256,after?.sha256].filter(hash)
  for(const key of ['reflectionMotion','materialFallback'])
   if(stills.includes(e.gates[key]?.sha256))failed.push('STILL_REUSED/'+key)
 }
 if(!dict(a)||!dict(b)||fields.some(k=>!text(a[k])||a[k]!==b[k])||a.device!==spec.target||e.runtime!=='target')missing.push('MATCHED_TARGET')
 const m=e.measurement
 if(!dict(m)||!text(m.metric)||!text(m.unit)||!['max','min'].includes(m.bound)||![m.baseline,m.predicted,m.actual,m.budget].every(Number.isFinite))missing.push('MEASUREMENT')
 else if(m.bound==='max'?m.actual>m.budget:m.actual<m.budget)failed.push('BUDGET_FAILED')
 return {failed:unique(failed),missing:unique(missing)}
}
async function inspect(input){
 const {manifest,lock,evidence}=input,p=profile(input.profile)
 ok(input.profile&&['format','platform','target','commercial','offline','selected'].every(k=>has(input.profile,k)),'PROFILE_INCOMPLETE')
 const all=catalog.items.concat(p.custom),x=project(manifest,lock,p)
 const [manifestHash,lockHash,catalogHash]=await Promise.all([manifest||null,lock||null,catalog].map(digest))
 const selected=p.selected,context={manifestHash,lockHash,catalogHash,profile:p,engine:'gti/1.0'}
 const binding=await digest(context)
 if(evidence!=null)ok(dict(evidence)&&evidence.schema==='gti.evidence/1'&&dict(evidence.items)&&keys(evidence.items).length<=85&&keys(evidence.items).every(id=>all.some(d=>d.id===id)),'EVIDENCE_FORMAT')
 const spec={},results=[]
 const requiredEngines=new Set(all.filter(d=>selected.includes(d.id)&&d.scope==='runtime')
  .flatMap(d=>keys(d.peers).filter(k=>!d.optionalPeers.includes(k))))
 const engines=all.filter(d=>d.scope==='engine'&&(has(x.deps,d.package)||requiredEngines.has(d.package)))
 const groups=new Map()
 for(const d of all){
  const fail=[],missing=[],info=[],requirements=[],pin=x.pins[d.package]
  const chosen=selected.includes(d.id)
  if(d.scope==='research')fail.push('RESEARCH_ONLY')
  if(d.platform!=='any'&&d.platform!==p.platform)fail.push('PLATFORM')
  if(p.offline&&d.offline==='requires-network')fail.push('NETWORK_REQUIRED')
  if(d.scope==='engine'&&engines.some(c=>c.id!==d.id))fail.push('ENGINE_MIX')
  const required=[...standard]
  if(p.materialReview)required.push('materialBefore','materialAfter','reflectionMotion','materialFallback')
  if(p.offline)required.push('offlineColdStart','offlineReload')
  if(d.id==='singlefile')required.push('fileProtocol','zeroExternalRequests')
  if(d.id==='gnm')required.push('weights','localOnly')
  if(d.id==='lygia'&&p.commercial)required.push('commercialPermission')
  if(d.id==='trystero')required.push('networkPermission')
  if(d.id==='vfx')required.push('brandingExcluded')
  if(selected.length>1&&chosen)required.push('combinedRegression')
  if(x.metrics.integrityGaps)required.push('integrityExceptions')
  if(x.metrics.hookCount)required.push('hookReview')
  if(x.warnings.includes('HOST_UNSPECIFIED')||x.warnings.includes('OPTIONAL_HOST_FILTER'))required.push('hostCompatibility')
  if(!d.version&&!d.commit)missing.push('REVISION_UNKNOWN')
  if(d.version&&!version(d.version))fail.push('PREVIEW_OR_PLACEHOLDER')
  if(d.package&&!pin)missing.push('CANDIDATE_NOT_LOCKED')
  if(d.package&&pin&&!has(x.deps,d.package))missing.push('NOT_DIRECT_DEPENDENCY')
  if(pin&&d.version&&pin!==d.version){
   if(d.scope==='engine')missing.push('BASELINE_DIFFERS')
   else fail.push('SNAPSHOT_MISMATCH')
  }
  if(d.package&&x.licences[d.package]){
   const lic=x.licences[d.package]
   if(lic==='UNLICENSED'||lic==='NONE'||!licMatches(d.license,lic))fail.push('LICENSE_MISMATCH')
  }
  if(['unlicensed','none','denied'].includes(d.license.toLowerCase())||restricted(d.license,p.denyLicenses)||p.denyLicenses.some(l=>licMatches(d.license,l)))fail.push('LICENSE_DENIED')
  if(d.license==='unknown')missing.push('LICENSE_UNKNOWN')
  if(d.package&&x.deps[d.package]&&d.version&&!sv.satisfies(d.version,x.deps[d.package])&&d.scope!=='engine')fail.push('CANDIDATE_RANGE')
  for(const [name,r] of Object.entries(d.peers)){
   if(d.optionalPeers.includes(name)&&!has(x.pins,name)&&!has(x.deps,name))continue
   const found=x.pins[name],asked=x.deps[name]
   const state=joint(asked?[asked,r]:[r]).state
   const reason=state==='unknown'?'RANGE_UNKNOWN':state==='disjoint'?'MANIFEST_PEER':!found?'PEER_MISSING':!sv.satisfies(found,r)?'PIN_PEER':null
   if(reason)fail.push(reason+'/'+name)
   requirements.push({name,range:r,requested:range(asked)?asked:null,pin:version(found)?found:null,match:!reason})
   if(chosen){
    if(!groups.has(name))groups.set(name,[])
    groups.get(name).push({id:d.id,range:r})
   }
  }
  const necessary={binding:await digest([binding,d.id]),target:p.target,reviewFrom:p.reviewFrom,required,commit:d.commit||null}
  spec[d.id]=necessary
  const e=evidence?.items[d.id],check=checkEvidence(e,necessary)
  fail.push(...check.failed);missing.push(...check.missing,...x.warnings.filter(w=>w==='TARGET_REQUIRED'))
  if(d.id==='lygia'&&p.commercial&&check.missing.some(s=>s==='EVIDENCE_MISSING'||s.endsWith('commercialPermission')))fail.push('COMMERCIAL_PERMISSION')
  if(d.id==='trystero'&&!p.offline&&check.missing.some(s=>s==='EVIDENCE_MISSING'||s.endsWith('networkPermission')))fail.push('NETWORK_PERMISSION')
  if(x.issues.length)fail.push('PROJECT_BLOCKED')
  if(pin&&d.scope==='engine')info.push('CURRENT_ENGINE')
  const status=fail.length?'blocked':!chosen&&pin&&d.scope==='engine'?'keep':missing.length||!chosen?'pilot':'eligible'
  results.push({id:d.id,name:d.name,selected:chosen,evidenceHash:e===undefined?null:await digest(e),status,admission:status==='eligible'?'eligible':'blocked',version:d.version||d.commit||null,pin:version(pin)?pin:null,license:d.license,lockedLicense:x.licences[d.package]||null,platform:d.platform,offline:d.offline,requirements,failed:unique(fail),missing:unique(missing),info,next:d.checks,...(status==='eligible'?{measurement:{metric:e.measurement.metric,unit:e.measurement.unit,baseline:e.measurement.baseline,predicted:e.measurement.predicted,actual:e.measurement.actual,delta:e.measurement.actual-e.measurement.baseline,budget:e.measurement.budget,bound:e.measurement.bound},reviewDate:e.reviewDate}:{} )})
 }
 const combinations=[],blockers=[...x.issues]
 for(const [name,items] of groups){
  const rs=items.map(i=>i.range),decl=x.deps[name],pin=x.pins[name]
  const peers=joint(rs),withManifest=joint(decl?rs.concat(decl):rs)
  const pinMatches=version(pin)&&rs.every(r=>sv.satisfies(pin,r))
  if(peers.state!=='overlap')blockers.push('COMBINATION_'+peers.state.toUpperCase()+'/'+name)
  if(withManifest.state!=='overlap')blockers.push('PROJECT_RANGE/'+name)
  if(!pinMatches)blockers.push('PROJECT_PIN/'+name)
  combinations.push({name,items,peers,withManifest,pin:version(pin)?pin:null,pinMatches})
 }
 const chosen=results.filter(r=>r.selected)
 if(engines.length>1)blockers.push('ENGINE_MIX')
 if(chosen.filter(r=>all.find(d=>d.id===r.id).scope==='engine').length>1)blockers.push('ENGINE_MIX')
 for(const r of chosen)if(r.failed.length)blockers.push('BLOCKED/'+r.id)
 const status=blockers.length?'blocked':!chosen.length?'keep':chosen.every(r=>r.status==='eligible')?'eligible':'pilot'
 const report={schema:'gti.report/1',version:'1.0',catalogDate:catalog.reviewDate,manifestHash,lockHash,catalogHash,binding,profile:{format:p.format,platform:p.platform,target:p.target,offline:p.offline,commercial:p.commercial,os:p.os,cpu:p.cpu,denyLicenses:p.denyLicenses,reviewFrom:p.reviewFrom,...(p.materialReview?{materialReview:true}:{}),selected},baseline:{status:'keep',verified:false},project:{...x.metrics,issues:x.issues,warnings:x.warnings,three:{declared:range(x.deps.three)?x.deps.three:null,locked:version(x.pins.three)?x.pins.three:null}},decision:{status,admission:status==='eligible'?'eligible':'blocked',blockers:unique(blockers),combinations,autoApply:false},items:results}
 return {report,spec,all}
}
function template(result){
 const items=Object.create(null)
 for(const id of result.report.profile.selected){
  const s=result.spec[id]
  const cohort={route:'',seed:'',camera:'',scene:'',device:s.target,resolution:'',buildSettings:''}
  if(s.required.includes('materialBefore'))Object.assign(cohort,{lighting:'',exposure:'',displayTransform:'',renderer:''})
  items[id]={binding:s.binding,sourceCommit:s.commit||'',artifactSHA256:'',source:'',reviewDate:'',toolchain:'',baselineRevision:'',runtime:'',baseline:{...cohort},candidate:{...cohort},measurement:{metric:'',unit:'',bound:'max',baseline:null,predicted:null,actual:null,budget:null},outcome:'',risks:'',migration:'',pilot:'',rollback:'',recheck:'',gates:Object.fromEntries(s.required.map(k=>[k,{result:'pending',ref:'',sha256:''}]))}
 }
 return {schema:'gti.evidence/1',items}
}
return {parse,inspect,template,profile,defaults,joint,catalog,stable,digest}
})()
if(typeof module==='object')module.exports=GTI
