// Run against isolated local servers. No external-provider consent or mock responses.
import {chromium as pw} from 'playwright';
import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
const X=process.env.SMOKE_OUTPUT;
const port=Number(process.env.WEB_PORT || 3000);
const base='http://127.0.0.1:'+port+'/';
const browser=await pw.launch({executablePath:process.env.CHROMIUM_PATH,headless:true});
try {
 const page=await browser.newPage({viewport:{width:1260,height:940}});
 page.setDefaultTimeout(17000);
 const errors=[];
 page.on("pageerror",e=>errors.push(e.name));
 await page.route("**/*",r=>r.request().url().startsWith(base)?r.continue():r.abort());
 await page.goto(base,{waitUntil:"networkidle"});
 await page.getByText('비회원으로 시작하기',{exact:true}).click();
 await page.locator('#context-text').waitFor();
 for (const [i,id] of ['C01','C02','C05'].entries()) {
 await page.getByLabel('P53 편집문 선택').selectOption(String(i));
 await page.getByText('예시 넣기',{exact:true}).click();
 const content=await page.locator('#context-text').inputValue();
 assert.ok(content.includes('535개') && content.includes([7,1,3][i]+'일 후'));
 assert.equal(await page.locator('input[type=checkbox]:checked').count(),0);
 if (X && !i) await page.screenshot({path:X+'/input.png'});
 const resp=page.waitForResponse(r=>r.url().endsWith('/api/analyze'),{timeout:150000});
 await page.getByRole('button',{name:'위험 신호 탐색'}).click();
 const res=await resp; console.log('analyze HTTP',res.status());
 assert.equal(res.status(),200);
 const d=await res.json();
 assert.equal(d.text,content);
 assert.equal(d.relation_status,'not_implemented');
 assert.equal(d.external.stance,'not_assessed');
 assert.deepEqual(d.external.queries,[]);
 assert.equal(d.phases.length,5);
 assert.equal(d.external.status,'not_requested');
 assert.equal(d.gate.claude_status,'not_requested');
 assert.equal(d.relations.length,0);
 for (const e of [...d.entities, ...d.targets]) {
   if (e.start !== null) assert.equal(Array.from(content).slice(e.start,e.end).join(''),e.text);
 }
 await page.locator('#context-result').waitFor();
 if (i===2) await page.getByText('비회원으로 결과 보기',{exact:true}).click();
 await page.getByText(/응답 JSON 보기/).click();
 const download=page.waitForEvent('download');
 await page.getByText('JSON 다운로드',{exact:true}).click();
 const dl=await download;
 const raw=JSON.parse(await fs.readFile(await dl.path(),'utf8'));
 assert.deepEqual(raw,d);
 if (X) await fs.writeFile(X+'/'+id+'.json',JSON.stringify(d,null,2)+'\n');
 console.log('download exact',d.modules,d.gate, d.entities.map(x=>[x.label,x.start,x.end]),'signals',d.signals.length);
 await page.setViewportSize({width:390,height:840});
 await page.waitForTimeout(350);
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
 await page.getByText(/응답 JSON 보기/).click();
 if (X && !i) await page.screenshot({path:X+'/result.png',fullPage:true});
 }
 await page.goto(base+'?view=legacy',{waitUntil:'networkidle'});
 assert.equal(await page.locator('#context-text').count(),0);
 console.log('legacy',await page.locator('h1').first().innerText(),'page errors',errors);
 assert.deepEqual(errors,[]);
} finally { await browser.close(); }
