(() => {
  const get = id => document.getElementById(id)
  const sample = [
    ['atlas','Restore keyboard focus after search closes','Closing search leaves keyboard users at the top of the page.','Fix focus trapping in search','Keep the dialog layout intact.'],
    ['relay','Check duplicate job links','Two URLs can point to the same application.','Import roles from company boards','Keep existing applications in the ledger.'],
    ['fieldnotes','Test offline reading','Opening a saved note without a connection needs a regression test.','Cache notes for offline use','Avoid changes to sync.']
  ].map(([repo,goal,evidence,latest,note])=>({repo,goal,evidence,latest,brief:'# Scope\n'+note+'\n\n- [ ] '+goal,check:['npm','test'],picked:false}))
  sample[0].reviews=[{title:'Search shortcuts',branch:'nightshift/search-shortcuts',commit:'41f6cab4',files:['src/search.ts','tests/search.test.ts']}]
  sample[2].reviews=[{title:'Local cache',branch:'nightshift/cache',commit:'b21d360a',files:['src/cache.ts']}]
  let choices=sample, current
  function render(item){
    current=item
    const demo=choices===sample
    get('repo-list').replaceChildren(...choices.map((row,i)=>{
      const b=document.createElement('button')
      b.setAttribute('aria-pressed',row===item)
      const folder=document.createElement('i')
      folder.style.background=['#4054ed','#ed6321','#537e6a'][i%3]
      b.append(folder, row.repo, row.picked?' ✓':'')
      b.onclick=()=>render(row)
      return b
    }))
    get('task-name').textContent=item.goal
    get('task-note').textContent=item.evidence
    get('last-run').textContent=demo?['Ready for review · Search shortcuts','Blocked · Import test failed','Ready for review · Local cache'][sample.indexOf(item)]:
      (Array.isArray(item.outcomes)?item.outcomes.filter(x=>typeof x==='string').join(' · '):'')||'No recorded task in the last run'
    for(const review of Array.isArray(item.reviews)?item.reviews:[]){
      if(typeof review?.branch!=='string'||typeof review.title!=='string'||
        typeof review.commit!=='string'||!/^[a-f0-9]{7,64}$/.test(review.commit)||
        !Array.isArray(review.files)||!review.files.every(path=>typeof path==='string'))continue
      const details=document.createElement('details'), label=document.createElement('summary')
      label.textContent=review.branch+' · '+review.files.length+(review.files.length===1?' file':' files')
      const files=document.createElement('code')
      files.textContent=[review.title,...review.files,'git show '+review.commit].join('\n')
      details.append(label,files)
      get('last-run').append(details)
    }
    get('last-change').textContent=item.latest.replace(/^([a-f0-9]{8})[a-f0-9]{32} /,'$1 · ')
    get('task-check').textContent=item.check.join(' ')||'Choose a check before approval'
    get('owner-text').value=item.brief
    get('brief-path').textContent='.nightshift/briefs/'+item.repo+'.md'
    get('pick').disabled=!!item.queued||!!item.dirty
    get('pick').textContent=item.queued?'Already queued':item.picked?'Undo selection':'Choose task'
    get('task-action').textContent=item.dirty?'Save the Markdown file and rerun morning.':item.picked?(demo?'Selected in this example. No agent runs.':'Keep your config and state flags. Replace morning with pick '+item.id+' in your last command.'):''
  }
  get('pick').onclick=()=>{current.picked=!current.picked;render(current)}
  get('owner-text').oninput=e=>{
    current.brief=e.target.value
    get('task-action').textContent='Save the file to the path shown and rerun morning to refresh.'
    if(choices!==sample)get('pick').disabled=true
    current.dirty=choices!==sample;current.picked=false
  }
  get('save-brief').onclick=()=>{
    const a=document.createElement('a')
    a.href=URL.createObjectURL(new Blob([current.brief],{type:'text/markdown'}))
    a.download=current.repo+'.md';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
  }
  get('plan-file').onchange=async e=>{
    const file=e.target.files[0]
    if(!file)return
    try{
      if(file.size>2000000)throw Error()
      const {choices:rows,counts}=JSON.parse(await file.text())
      if(!Array.isArray(rows)||!rows.length||!rows.every(r=>typeof r.id==='string'&&/^[a-f0-9]{12}$/.test(r.id)&&
        ['repo','goal','evidence','brief','latest'].every(k=>typeof r[k]==='string')&&/^[a-zA-Z0-9][\w.-]{0,63}$/.test(r.repo)&&
        Array.isArray(r.check)&&r.check.every(c=>typeof c==='string')))throw Error()
      choices=rows
      get('plan-mode').textContent='Local brief · '+(Number(counts?.ready)||0)+' ready · '+(Number(counts?.blocked)||0)+' blocked'
      render(rows[0])
    }catch{get('plan-mode').textContent='Choose a valid morning.json with at least one repo.'}
    e.target.value=''
  }
  render(sample[0])
})()
