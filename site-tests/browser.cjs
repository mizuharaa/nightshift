const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
(async () => {
  const browser = await chromium.launch({channel:'chrome',headless:true});
  const errors = [], external = [];
  const root = process.env.SITE_URL || 'http://127.0.0.1:4174';
  const origin = new URL(root).origin;
  const output = path.resolve('.impeccable/review/site'); fs.mkdirSync(output,{recursive:true});
  const page = await browser.newPage();
  page.on('pageerror',error=>errors.push(error.message));
  await page.route('**/*',route=>{const url=new URL(route.request().url());if(url.origin===origin || url.protocol==='data:') return route.continue();external.push(url.href);return route.abort();});
  await page.goto(root);await page.evaluate(()=>document.fonts.ready);
  for(const [width,height] of [[320,900],[390,900],[768,1024],[1440,1000]]) {
    await page.setViewportSize({width,height});
    await page.evaluate(()=>window.scrollTo(0,0));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),`Overflow at ${width}`);
    await page.screenshot({path:path.join(output,`${width===1440?'desktop':width===390?'mobile':width+'px'}.png`),fullPage:true});
    if(width===1440 || width===390) await page.screenshot({path:path.join(output,`opening-${width}.png`)});
  }
  await page.setViewportSize({width:1440,height:1000});
  await page.selectOption('#project','atlas');
  await page.selectOption('#size','small');
  assert.equal(await page.locator('.work').count(),1);
  await page.click('#save-shift');
  assert.match(await page.locator('#recap').textContent(),/Example only/);
  const data={max_tasks:1,items:['123456789abc','abcdef123456'].map(id=>({id,repo:'a',status:'suggested',kind:'test',goal:'<b>test</b>',size:'small'}))};
  await page.setInputFiles('#open-work',{name:'tonight.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(data))});
  await page.locator('#work-mode').filter({hasText:'local candidates'}).waitFor();
  assert.equal(await page.locator('.work b').count(),0);
  await page.locator('.work input').first().check();
  await page.locator('.work input').last().check();
  assert(await page.isDisabled('#save-shift'));
  await page.locator('.work input').last().uncheck();
  const download=page.waitForEvent('download');
  await page.click('#save-shift');
  assert.deepEqual(JSON.parse(fs.readFileSync(await (await download).path(),'utf8')),{tasks:['123456789abc'],until:'07:00',max_prs:0});
  await page.getByRole('button',{name:'Morning brief'}).click();
  await page.click('#last-run summary')
  assert.match(await page.innerText('#last-run code'),/tests\/search.test.ts/)
  await page.locator('#repo-list').getByRole('button',{name:'relay',exact:true}).click();
  assert.match(await page.locator('#last-run').textContent(),/Blocked/);
  assert.match(await page.locator('#task-name').textContent(),/duplicate/);
  await page.locator('#pick').click();
  assert.match(await page.locator('#task-action').textContent(),/example/);
  const plan={choices:[{repo:'demo',id:'abcd12345678',goal:'<b>Text only</b>',evidence:'demo.md',brief:'Instructions',latest:'fix',check:[],reviews:[{title:'Patch',branch:'nightshift/demo',commit:'deadbeef',files:['<b>safe.txt</b>']}]}]};
  await page.locator('#plan-file').setInputFiles({name:'morning.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(plan))});
  await page.locator('#repo-list button').filter({hasText:'demo'}).waitFor();
  assert.equal(await page.locator('#task-name b').count(),0);
  await page.locator('#pick').click();
  assert.match(await page.locator('#task-action').textContent(),/Replace morning with pick abcd12345678/);
  await page.click('#last-run summary')
  assert.equal(await page.locator('#last-run b').count(),0)
  assert.match(await page.innerText('#last-run code'),/git show deadbeef/)
  await page.locator('.desk summary').last().click();
  await page.locator('#owner-text').fill('Changed instruction');
  assert(await page.locator('#pick').isDisabled());
  await page.locator('[data-step="1"]').click();assert.match(await page.locator('#step-tag').textContent(),/place to work/);
  await page.locator('#play-demo').click();assert.match(await page.locator('#play-demo').textContent(),/Pause/);
  await page.waitForFunction(()=>document.querySelector('#step-tag').textContent==='Good morning');
  assert.match(await page.locator('#play-demo').textContent(),/Replay/);
  await page.locator('[data-review="1"]').click();assert.match(await page.locator('#review-detail').textContent(),/still fails/);
  await page.locator('[data-review="2"]').click();assert.match(await page.locator('#review-detail').textContent(),/not been approved/);
  await page.locator('.graph-node').filter({hasText:'Keep focus visible'}).click();assert.equal(await page.locator('#node-title').textContent(),'Keep focus visible');
  const upload = async value => {
    const previous = await page.locator('#graph-note').textContent();
    await page.locator('#graph-file').setInputFiles({name:'graph.json',mimeType:'application/json',buffer:Buffer.from(typeof value==='string'?value:JSON.stringify(value))});
    await page.waitForFunction(last=>document.querySelector('#graph-note').textContent!==last,previous);
  };
  await upload('broken json');assert.match(await page.locator('#graph-note').textContent(),/not valid JSON/);
  await upload({nodes:[{id:'one',label:'<img src=x onerror=alert(1)>',type:'repo'}],edges:[]});
  assert.equal(await page.locator('#node-title').textContent(),'<img src=x onerror=alert(1)>');assert.equal(await page.locator('#node-title img').count(),0);
  await upload({nodes:[{id:'x',label:'x'},{id:'x',label:'duplicate'}],edges:[]});assert.match(await page.locator('#graph-note').textContent(),/unique id/);
  await upload({nodes:[{id:'x',label:'x'}],edges:[{source:'x',target:'absent'}]});assert.match(await page.locator('#graph-note').textContent(),/existing node/);
  await page.locator('#reset-graph').click();assert.equal(await page.locator('.graph-node').count(),8);
  await page.evaluate(()=>Object.defineProperty(navigator,'clipboard',{value:{writeText:async text=>{window.copied=text}},configurable:true}));
  await page.locator('#copy-command').click();assert.match(await page.evaluate(()=>window.copied),/--until 07:00/);
  await page.getByText('Can it keep working until morning?',{exact:true}).click();assert(await page.locator('.questions details').nth(1).getAttribute('open')!==null);
  await page.emulateMedia({reducedMotion:'reduce'});assert.equal(await page.evaluate(()=>getComputedStyle(document.documentElement).scrollBehavior),'auto');
  const badLinks=await page.locator('a[href^="#"]').evaluateAll(links=>links.filter(a=>a.hash && !document.getElementById(a.hash.slice(1))).map(a=>a.hash));assert.deepEqual(badLinks,[]);
  assert.deepEqual(errors,[]);assert.deepEqual(external,[]);
  console.log('Site checks passed: four widths, demo stages and playback, review states, graph selection/import/validation/XSS, clipboard, FAQ, reduced motion, internal links; zero page errors or external requests.');
  await browser.close();
})().catch(error=>{console.error(error);process.exit(1)});
