(() => {
  const el = id => document.getElementById(id)
  const views = document.querySelectorAll('.switch button')
  views.forEach(button => button.onclick = () => {
    for (const tab of views) {
      tab.setAttribute('aria-pressed', tab === button)
      el(tab.getAttribute('aria-controls')).hidden = tab !== button
    }
    const morning = !el('brief').hidden
    el('headline').innerHTML = morning ? 'Your morning <span class="sun" aria-hidden="true"></span> brief.' :
      'Plan your <span class="moon" aria-hidden="true"></span> night shift.'
    el('headline').nextElementSibling.textContent = morning ?
      'See what changed overnight and pick the next task for each repo.' :
      'Choose what your coding agent works on tonight. Review the results in the morning.'
  })
  const demo = [
    ['atlas','Restore keyboard focus after search','fix','small'],
    ['relay','Catch duplicate jobs before import','test','small'],
    ['atlas','Add saved searches to the sidebar','feature','medium'],
    ['fieldnotes','Document offline sync conflicts','docs','small']
  ].map(([repo,goal,kind,size],i)=>({repo,goal,kind,size,id:String(i)}))
  const chosen = new Set()
  const fields = ['project','kind','size']
  const cap=el('cap'), prs=el('prs'), until=el('until'), save=el('save-shift')
  let items, repos
  const title = s => s.charAt(0).toUpperCase()+s.slice(1)
  function update(){
    el('recap').hidden=true
    const n=chosen.size
    const hidden=n-el('work-list').querySelectorAll('input:checked').length
    const invalid = !cap.validity.valid || !prs.validity.valid || !until.validity.valid
    save.disabled=invalid || !n || n>Number(cap.value) || Number(prs.value)>n
    el('total').textContent=invalid?'Check your time and limits':n>Number(cap.value)?'Remove tasks or raise the limit':
      Number(prs.value)>n?'PR limit exceeds selected tasks':
      n+' selected'+(hidden?' ('+hidden+' hidden)':'')+' · '+(Number(prs.value)?'Drafts need --publish':'Local branches only')
    save.textContent=items===demo?'Preview plan':'Save shift.json'
  }
  function render(){
    const list=el('work-list')
    list.replaceChildren()
    for(const row of items){
      if(fields.some(k=>el(k).value&&el(k).value!==row[k==='project'?'repo':k]) ||
        !row.goal.toLowerCase().includes(el('query').value.trim().toLowerCase())) continue
      const label=document.createElement('label'), box=document.createElement('input')
      const name=document.createElement('span'), sub=document.createElement('small'), size=document.createElement('em')
      label.className='work'
      box.type='checkbox'
      box.checked=chosen.has(row.id)
      box.onchange=()=>{if(box.checked)chosen.add(row.id);else chosen.delete(row.id);update()}
      sub.textContent=row.repo+'  ·  '+title(row.kind)+(row.status?'  ·  '+row.status:'')
      sub.style.setProperty('--folder',['#4855e6','#fc681d','#4b8667'][repos.indexOf(row.repo)%3])
      name.append(row.goal,sub)
      size.textContent=title(row.size)
      label.append(box,name,size)
      list.append(label)
    }
    if(!list.childElementCount)list.textContent='No matching tasks. Try another filter.'
    update()
  }
  function load(rows,limit){
    items=rows
    chosen.clear()
    if(items===demo){chosen.add('0');chosen.add('1')}
    repos=[...new Set(rows.map(r=>r.repo))]
    for(const key of fields){
      const field=el(key)
      field.length=1
      for(const v of key==='project'?repos:new Set(rows.map(r=>r[key]))) field.add(new Option(key==='project'?v:title(v),v))
      field.onchange=render
    }
    cap.max=cap.value=limit
    prs.value=0
    el('query').value=''
    render()
  }
  el('open-work').onchange=async e=>{
    const file=e.target.files[0]
    if(!file)return
    try{
      if(file.size>4000000)throw Error()
      const {items:rows,max_tasks:limit}=JSON.parse(await file.text())
      if(!Number.isSafeInteger(limit)||limit<1||!Array.isArray(rows)||rows.length>5000||
        !rows.every(r=>['id','repo','goal','kind','size','status'].every(k=>typeof r[k]==='string')&&
          /^[0-9a-f]{12}$/.test(r.id)&&['suggested','proposed','approved'].includes(r.status))||
        new Set(rows.map(r=>r.id)).size!==rows.length)throw Error()
      load(rows,limit)
      el('work-mode').textContent=rows.length+' local candidates'
    }catch{el('work-mode').textContent='Could not load tonight.json. Previous list kept.'}
    finally{e.target.value=''}
  }
  el('query').oninput=render
  for(const field of [cap,until,prs])field.oninput=update
  el('clear').onclick=()=>{chosen.clear();render()}
  save.onclick=()=>{
    const tasks=[...chosen]
    const plan={tasks,until:until.value,max_prs:Number(prs.value)}
    const recap=el('recap')
    recap.hidden=false
    recap.textContent=(items===demo?'Example only':'Saved shift.json')+' · Stop by '+plan.until+' · Draft PR limit '+plan.max_prs+'\n'+
      tasks.map((id,i)=>{
        const row=items.find(r=>r.id===id)
        const action=row.status==='suggested'?'Pick and approve ':row.status==='proposed'?'Approve ':''
        return (i+1)+'. '+row.repo+' — '+row.goal+(row.status?'  ('+(action||'Approved ')+id+')':'')
      }).join('\n')
    recap.scrollIntoView({block:'nearest'})
    if(items===demo)return
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([JSON.stringify(plan,null,2)],{type:'application/json'}))
    a.download='shift.json'
    a.click()
    setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  load(demo,3)
})()
