'use strict';
const $ = selector => document.querySelector(selector);
const steps = [
  ['Reading the room', 'A TODO in atlas points to a keyboard trap. The runner proposes a small fix with a check you can repeat.'],
  ['A place to work', 'The approved task gets its own branch and worktree. Your main checkout stays where you left it.'],
  ['Show your work', 'Run the check before and after. Keep the diff, result, and loose ends together. If a check fails, say so.'],
  ['Good morning', 'The example change is ready for human review. Nightshift leaves the branch and evidence; you decide what to merge.']
];
let step = 0;
let timer = null;
function showStep(index) {
  step = index;
  $('#step-tag').textContent = steps[index][0];
  $('#step-description').textContent = steps[index][1];
  document.querySelectorAll('.station').forEach((button,i) => {
    button.classList.toggle('active', i === index);
    button.classList.toggle('done', i < index);
    button.setAttribute('aria-pressed',String(i === index));
  });
  $('#shift-state').textContent = index === 3 ? 'A small change. Ready for your eyes.' : 'A little progress, after hours.';
}
function stopDemo() {
  clearInterval(timer); timer = null;
  $('#demo').classList.remove('playing');
  $('#play-demo span').textContent = step === 3 ? 'Replay the night' : 'Play the night';
}
$('.stations').addEventListener('click', event => {
  const button = event.target.closest('[data-step]');
  if (button) { stopDemo(); showStep(Number(button.dataset.step)); }
});
$('#play-demo').addEventListener('click', () => {
  if (timer) { stopDemo(); return; }
  if (step === 3) showStep(0);
  $('#demo').classList.add('playing');
  $('#play-demo span').textContent = 'Pause the night';
  timer = setInterval(() => { showStep(step+1); if(step === 3) stopDemo(); }, 1900);
});
document.addEventListener('visibilitychange', () => { if(document.hidden) stopDemo(); });

const examples = {
  nodes:[
    {id:'atlas',type:'repo',label:'atlas',description:'A sample personal website. One small accessibility fix connects the repo to a check, a draft change, and a lesson for next time.'},
    {id:'relay',type:'repo',label:'relay',description:'A sample API toolkit. An empty-response bug is recorded as blocked because its check still fails.'},
    {id:'fieldnotes',type:'repo',label:'fieldnotes',description:'A sample documentation project. Its proposed setup-guide cleanup is queued for a later night.'},
    {id:'keyboard',type:'task',label:'Keyboard navigation',description:'Make the menu usable with Tab and Escape. The example change has a before-and-after keyboard check.'},
    {id:'api',type:'task',label:'Empty API response',description:'The candidate still fails its configured test. The report keeps the evidence instead of hiding the failure.'},
    {id:'setup',type:'idea',label:'One setup guide',description:'An idea drawn from overlapping setup notes. It is a proposal, not an implemented feature.'},
    {id:'focus',type:'lesson',label:'Keep focus visible',description:'An example lesson tied to the keyboard task. In a real vault, feedback records the outcome that supports the lesson.'},
    {id:'review',type:'review',label:'Morning review',description:'Branches, check results, diff sizes and loose ends collected in the morning report. Nothing is automatically merged.'}
  ],
  edges:[{source:'atlas',target:'keyboard'},{source:'relay',target:'api'},{source:'fieldnotes',target:'setup'},{source:'keyboard',target:'focus'},{source:'keyboard',target:'review'},{source:'api',target:'review'},{source:'setup',target:'review'},{source:'focus',target:'review'}]
};
let graphData = examples;
const svgNS = 'http://www.w3.org/2000/svg';
const positions = [[13,18],[13,49],[13,80],[48,18],[48,49],[48,80],[83,20],[83,70]];
function selectNode(id) {
  const node = graphData.nodes.find(n=>n.id===id);
  if(!node) return;
  document.querySelectorAll('.graph-node').forEach(button=>{
    const active = button.dataset.id === id;
    button.classList.toggle('active',active); button.setAttribute('aria-pressed',String(active));
  });
  document.querySelectorAll('.connections path').forEach(path=>path.classList.toggle('highlight',path.dataset.source===id || path.dataset.target===id));
  $('#node-kind').textContent = node.type === 'repo' ? 'REPOSITORY' : node.type.toUpperCase();
  $('#node-title').textContent = node.label;
  $('#node-description').textContent = node.description || 'A node from your local Nightshift graph export. Its connected notes remain in your local vault.';
  const neighbors = new Set(graphData.edges.filter(e=>e.source===id || e.target===id).map(e=>e.source===id ? e.target : e.source));
  $('#node-links').textContent = graphData.nodes.filter(n=>neighbors.has(n.id)).map(n=>n.label).join(', ') || 'No connections yet';
}
function renderGraph(data) {
  graphData = data;
  const canvas = $('#graph-nodes'), lines = $('.connections');
  canvas.replaceChildren(); lines.replaceChildren();
  const points = new Map();
  data.nodes.forEach((node,index)=>{
    const p = data === examples ? positions[index] : [15+(index%3)*35,12+Math.floor(index/3)*76/Math.max(1,Math.ceil(data.nodes.length/3)-1)];
    points.set(node.id,p);
    const button = document.createElement('button');
    button.className = 'graph-node';
    if(['repo','lesson'].includes(node.type)) button.classList.add(node.type);
    button.dataset.id=node.id; button.style.left=p[0]+'%'; button.style.top=p[1]+'%';
    button.textContent=node.label; button.setAttribute('aria-pressed','false');
    button.addEventListener('click',()=>selectNode(node.id)); canvas.append(button);
  });
  data.edges.forEach(edge=>{
    const a=points.get(edge.source),b=points.get(edge.target);
    const path=document.createElementNS(svgNS,'path');
    path.setAttribute('d',`M${a[0]*7.2},${a[1]*4.2} C${(a[0]+b[0])*3.6},${a[1]*4.2} ${(a[0]+b[0])*3.6},${b[1]*4.2} ${b[0]*7.2},${b[1]*4.2}`);
    path.dataset.source=edge.source;path.dataset.target=edge.target;lines.append(path);
  });
  if(data.nodes.length) selectNode(data.nodes[0].id);
}
function validateGraph(value) {
  if(!value || !Array.isArray(value.nodes) || !Array.isArray(value.edges)) throw new Error('Choose a graph with nodes and edges arrays.');
  if(value.nodes.length < 1 || value.nodes.length > 18 || value.edges.length > 80) throw new Error('This preview supports 1–18 nodes and up to 80 connections. Open larger graphs in Obsidian.');
  const ids=new Set();
  const nodes=value.nodes.map(node=>{
    if(!node || typeof node.id!=='string' || !node.id || node.id.length>200 || ids.has(node.id) || typeof node.label!=='string' || !node.label || node.label.length>100) throw new Error('Each node needs a unique id and a short label.');
    ids.add(node.id);
    return {id:node.id,label:node.label,type:typeof node.type==='string'?node.type.slice(0,30):'note',description:typeof node.description==='string'?node.description.slice(0,1000):''};
  });
  const edges=value.edges.map(edge=>{
    if(!edge || !ids.has(edge.source) || !ids.has(edge.target)) throw new Error('Every connection must point to an existing node.');
    return {source:edge.source,target:edge.target};
  });
  return {nodes,edges};
}
$('#graph-file').addEventListener('change',async event=>{
  const file=event.target.files[0]; if(!file)return;
  try {
    if(file.size>256000) throw new Error('Choose a JSON file under 250 KB.');
    const data=validateGraph(JSON.parse(await file.text()));
    renderGraph(data); $('#graph-label').textContent='Your local graph'; $('#reset-graph').hidden=false;
    $('#graph-note').textContent=`${data.nodes.length} nodes opened locally. Nothing was uploaded.`;
  } catch(error) {$('#graph-note').textContent=error instanceof SyntaxError?'That file is not valid JSON. Export a Nightshift graph and try again.':error.message;}
  event.target.value='';
});
$('#reset-graph').addEventListener('click',()=>{renderGraph(examples);$('#graph-label').textContent='Example knowledge map';$('#reset-graph').hidden=true;$('#graph-note').textContent='Select a node to follow the connection. Imported files stay in your browser.';});
renderGraph(examples);

const reviews = [
  {title:'The menu is no longer a dead end.',text:'Tab reaches every menu item. Escape closes the menu and returns focus to the button that opened it. The change stays on its own review branch.',rows:[['Before','Keyboard check failed','fail'],['After','Keyboard check passed',''],['Branch','night/atlas-keyboard','']],note:'Example evidence only. A real report contains the actual command, exit code, diff size, and remaining risks.'},
  {title:'The empty response still needs work.',text:'The agent attempted a fix, but the configured response check still fails. Nightshift preserves the branch and records the blocker. It does not mark the task ready or weaken the test.',rows:[['Before','Response check failed','fail'],['After','Response check still failing','fail'],['Outcome','Blocked — review required','fail']],note:'A clear failure is a useful result. Inspect the recorded output before retrying.'},
  {title:'One less setup rabbit hole.',text:'The scanner found setup instructions in more than one place. Consolidating them could help future contributors. This idea has not been approved or built.',rows:[['Source','Overlapping setup notes',''],['Status','Proposed, not started',''],['Next step','Choose a check and approve','']],note:'Discovery produces candidates. Opt-in autonomous discovery still needs a configured repo check and a run budget.'}
];
function showReview(index) {
  const item=reviews[index], container=$('#review-detail');container.replaceChildren();
  const h=document.createElement('h4');h.textContent=item.title;container.append(h);
  const p=document.createElement('p');p.textContent=item.text;container.append(p);
  const rows=document.createElement('div');rows.className='check-lines';
  item.rows.forEach(([label,result,style])=>{const row=document.createElement('div'),span=document.createElement('span'),strong=document.createElement('strong');span.textContent=label;strong.textContent=result;strong.className=style;row.append(span,strong);rows.append(row);});
  container.append(rows);const note=document.createElement('p');note.className='review-footnote';note.textContent=item.note;container.append(note);
  document.querySelectorAll('.review-item').forEach((button,i)=>{button.classList.toggle('selected',i===index);button.setAttribute('aria-pressed',String(i===index));});
}
document.querySelectorAll('.review-item').forEach(button=>button.addEventListener('click',()=>showReview(Number(button.dataset.review))));
showReview(0);
$('#copy-command').addEventListener('click',async()=>{
  try{await navigator.clipboard.writeText($('#run-command').textContent);$('#copy-status').textContent='Copied. Run this in your local Nightshift folder after configuring and approving a task.';}
  catch{$('#copy-status').textContent='Clipboard is unavailable. Select and copy the command above.';}
});
