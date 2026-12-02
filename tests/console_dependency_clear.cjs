/* Clear confirmation uses inert saved readiness and mocked HTTP only. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const nodes = new Map();
class FakeNode {
  constructor(tag='div') { this.tagName=tag.toUpperCase(); this.children=[]; this.attributes={}; this.listeners={}; this.dataset={}; this.style={}; this.value=''; this.disabled=false; this.open=false; this.classList={toggle(){},contains(){return false;}}; }
  set id(value){this._id=value;nodes.set(value,this);} get id(){return this._id;}
  set textContent(value){this._text=String(value);this.children=[];}
  get textContent(){return (this._text||'')+this.children.map(node=>node.textContent||'').join('');}
  setAttribute(key,value){this.attributes[key]=String(value);if(key==='id')this.id=value;}
  getAttribute(key){return this.attributes[key]??null;} removeAttribute(key){delete this.attributes[key];}
  addEventListener(type,handler){(this.listeners[type]||=[]).push(handler);}
  async dispatch(type,extra={}){await Promise.all((this.listeners[type]||[]).map(fn=>fn({target:this,currentTarget:this,preventDefault(){},...extra})));}
  append(...children){for(const child of children){child.parentNode=this;this.children.push(child);}}
  replaceChildren(...children){this._text='';this.children=[];this.append(...children);}
  contains(node){return this===node||this.children.some(child=>child.contains?.(node));}
  focus(){document.activeElement=this;} showModal(){this.open=true;} close(){this.open=false;}
}
const get=id=>{if(!nodes.has(id)){const node=new FakeNode();node.id=id;}return nodes.get(id);};
const document={getElementById:get,createElement:tag=>new FakeNode(tag),createTextNode:text=>{const node=new FakeNode('#text');node.textContent=text;return node;},querySelectorAll:()=>[],addEventListener(){},body:new FakeNode('body')};
const window={addEventListener(){}};
const source=fs.readFileSync(path.join(__dirname,'../web_console/static/app.js'),'utf8');
const anchor='  boot();\n})();';assert.ok(source.includes(anchor));
vm.runInNewContext(source.replace(anchor,`
  window.ClearUI={state,ACTIONS,wire,maintenance,renderDependencies,bindDependencyJob,
    confirm:typeof confirmDependencyClear==='function'?confirmDependencyClear:undefined,
    close:typeof closeDependencyClear==='function'?closeDependencyClear:undefined,
    setApi(fn){api=fn;},setToast(fn){toast=fn;},setLoadJobs(fn){loadJobs=fn;}};
})();`),{document,window,Node:FakeNode,console,URLSearchParams});
const ui=window.ClearUI;ui.wire();
let calls=[],notices=[];
function reset(profile='native',facts={}){
  ui.close?.();calls=[];notices=[];ui.state.jobs=[];ui.state.dependencyProfiles.clear();
  get('dependency-profile').value=profile;get('dependency-clear').disabled=false;get('dependency-clear-dialog').open=false;
  ui.setToast(message=>notices.push(message));ui.setLoadJobs(async()=>{});
  ui.setApi(async(url,options={})=>{calls.push({url,options});return {id:'clear-job',kind:'maintenance',status:'QUEUED',request:{action:'clear',profile:options.body?.profile}};});
  const entry=ui.bindDependencyJob(profile,{id:'readiness-'+profile,kind:'maintenance',status:'COMPLETED',request:{action:'check',profile},maintenance_result:{profile,status:'READY',owned:true,can_clear:true,clear_target:'C:\\Project\\.toolchains\\esp',...facts}},'check');
  entry.loaded=true;ui.renderDependencies();return entry;
}
const tests=[];const test=(name,run)=>tests.push([name,run]);
test('clear click previews an exact target and Cancel sends no request',async()=>{
  reset();await get('dependency-clear').dispatch('click');
  assert.equal(calls.length,0,'clear must not POST before explicit confirmation');
  assert.equal(get('dependency-clear-dialog').open,true);
  assert.equal(get('dependency-clear-target').textContent,'C:\\Project\\.toolchains\\esp');
  assert.match(get('dependency-clear-description').textContent,/native/i);
  assert.equal(document.activeElement,get('dependency-clear-cancel'));
  await get('dependency-clear-cancel').dispatch('click');
  await ui.confirm?.();
  assert.equal(calls.length,0);assert.equal(get('dependency-clear-dialog').open,false);
  assert.equal(document.activeElement,get('dependency-clear'));
});
test('Escape cancels without a mutation and restores the trigger',async()=>{
  reset();await ui.maintenance('clear');let prevented=false;
  await get('dependency-clear-dialog').dispatch('cancel',{preventDefault(){prevented=true;}});
  await ui.confirm?.();
  assert.equal(prevented,true);assert.equal(calls.length,0);assert.equal(get('dependency-clear-dialog').open,false);
  assert.equal(document.activeElement,get('dependency-clear'));
});
test('Confirm posts the approved profile exactly once even on a double click',async()=>{
  reset('core',{clear_target:'C:\\Project\\.venv'});await ui.maintenance('clear');
  assert.equal(calls.length,0);assert.equal(typeof ui.confirm,'function');
  await Promise.all([ui.confirm(),ui.confirm()]);
  assert.equal(calls.length,1);assert.equal(calls[0].url,'/api/dependencies/clear');
  assert.equal(JSON.stringify(calls[0].options.body),JSON.stringify({profile:'core'}));
  assert.equal(get('dependency-clear-dialog').open,false);
  await ui.confirm();assert.equal(calls.length,1,'an already consumed approval cannot be reused');
});
test('changed profile, readiness or framework state revokes the preview',async()=>{
  for(const mutate of [
    entry=>{get('dependency-profile').value='core';},
    entry=>{entry.generation++;},
    entry=>{entry.job.maintenance_result.clear_target='C:\\Other';},
    entry=>{entry.job.maintenance_result.can_clear=false;},
    entry=>{entry.loading=true;},
    entry=>{entry.error='Disconnected';},
    entry=>{ui.state.jobs=[{id:'active-run',kind:'run',status:'RUNNING'}];},
    entry=>{ui.state.jobs=[{id:'unresolved',status:'UNKNOWN',reconciliation_required:true}];},
  ]){
    const entry=reset();await ui.maintenance('clear');mutate(entry);
    assert.equal(typeof ui.confirm,'function');await ui.confirm();
    assert.equal(calls.length,0,'changed evidence never submits clear');
    assert.equal(get('dependency-clear-dialog').open,false);
    assert.ok(notices.some(message=>/check readiness/i.test(message)));
  }
});
test('missing exact target and unowned or unsupported profiles cannot open approval',async()=>{
  for(const [profile,facts] of [['native',{clear_target:null}],['native',{owned:false}],['native',{can_clear:false}],['native',{status:'UNKNOWN'}],['ui',{}]]){
    reset(profile,facts);await ui.maintenance('clear');
    assert.equal(calls.length,0);assert.equal(get('dependency-clear-dialog').open,false);
  }
});
test('polling or profile changes close a now invalid dialog without automatically checking',async()=>{
  const entry=reset();await ui.maintenance('clear');entry.generation++;ui.renderDependencies();
  assert.equal(get('dependency-clear-dialog').open,false);assert.equal(calls.length,0);
  reset();await ui.maintenance('clear');get('dependency-profile').value='core';
  await get('dependency-profile').dispatch('change');
  assert.equal(get('dependency-clear-dialog').open,false);assert.equal(calls.length,0);
});
test('check and install retain their existing submission behavior',async()=>{
  for(const action of ['check','install']){
    reset();await ui.maintenance(action);
    assert.equal(calls.length,1);assert.equal(calls[0].url,'/api/dependencies/'+action);
    assert.equal(get('dependency-clear-dialog').open,false);
  }
});
test('visible labels and dialog are accessible and the summary keeps IDs in metadata only',()=>{
  const entry=reset();assert.equal(ui.ACTIONS.clear.label,'Clear installed dependencies');
  const summary=get('dependency-result').children[0];assert.ok(!summary.textContent.includes(entry.jobId));
  assert.ok(get('dependency-metadata-output').textContent.includes(entry.jobId));
  const html=fs.readFileSync(path.join(__dirname,'../web_console/static/index.html'),'utf8');
  assert.match(html,/<dialog\b[^>]*id="dependency-clear-dialog"[^>]*aria-labelledby="dependency-clear-title"[^>]*aria-describedby="[^"]*dependency-clear-description/);
  assert.match(html,/<button\b[^>]*id="dependency-clear-cancel"[^>]*autofocus/);
  assert.ok(!html.includes('Clear owned dependencies'));
  for(const word of ['Reports','logs','device','external'])assert.ok(html.toLowerCase().includes(word.toLowerCase()));
});
(async()=>{let failures=0;for(const[name,run]of tests){try{await run();console.log('PASS '+name);}catch(error){failures++;console.error('FAIL '+name+'\n'+error.stack);}}if(failures)process.exitCode=1;else console.log('Dependency clear confirmation regressions passed');})();
