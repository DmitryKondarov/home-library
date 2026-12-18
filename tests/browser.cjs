// Запуск из корня проекта. Используется временный профиль браузера.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
(async () => {
  const browser = await chromium.launch({channel:process.env.BROWSER || 'chrome'});
  try {
    const p = await browser.newPage({viewport:{width:1190,height:840}});
    const onPages = process.argv.includes('--pages');
    p.setDefaultTimeout(onPages ? 20000 : 4000);
    const errors = [];
    p.on('pageerror', e => errors.push(e.message));
    const key = 'home-library.v1';
    const raw = () => p.evaluate(k => localStorage.getItem(k), key);
    const list = async () => JSON.parse(await raw());
    const rows = p.locator('article');
    const click = s => p.locator(s).first().click();
    const input = (name, value) => p.fill('[name='+name+']', value);
    const submit = () => click('form button:not(.cancel)');
    async function add(t,a,g,y){
      await click('#add');
      for (const [k,v] of Object.entries({title:t,author:a,genre:g,year:y})) await input(k,v);
      await submit();
    }
    const url = onPages ? 'https://dmitrykondarov.github.io/home-library/' :
      pathToFileURL(path.resolve('index.html')).href;
    await p.goto(url);
    console.log(await p.title(),browser.version(),process.platform,onPages ? p.url() : 'file:');
    assert(await p.isVisible('#empty')); assert.equal(await raw(),null);
    console.log('T01 OK — пустой каталог');
    await add(' Обломов ','Иван Гончаров','Роман','1859');
    await add('Детство','Лев Толстой','Повесть','1852');
    await add('Метель','Александр Пушкин','Повесть','1831');
    await add('Вишнёвый сад','Антон Чехов','Пьеса','1904');
    const original = await list();
    assert.equal(new Set(original.map(b=>b.id)).size,4);
    assert.equal(original[3].title,'Обломов');
    assert.equal(await rows.count(),4);
    for (const [index,book] of original.entries()) {
      assert.match(book.id,/^[0-9a-f]{32}$/);
      const visible = await rows.nth(index).innerText();
      for (const field of ['title','author','genre','year']) assert(visible.includes(String(book[field])));
    }
    console.log('T02 OK — добавление, обрезка пробелов, разные ID');
    const shot = async name => { if(process.env.SHOTS) await p.screenshot({path:path.join(process.env.SHOTS,name+'.png'),fullPage:true}); };
    await shot('shelf');
    await p.reload();
    assert.deepEqual(await list(),original);
    assert.equal(await rows.count(),4);
    assert.match(await rows.last().innerText(),/1859/);
    console.log('T03 OK — перезагрузка');
    for(const [q,n] of [['  МЕТе ',1],['толст',1],['неизвестно',0],['',4]]) {
      await p.fill('#query',q); assert.equal(await rows.count(),n);
      if(q==='толст') await shot('search');
    }
    assert.deepEqual(await list(),original);
    console.log('T04 OK — название, автор, нет совпадений, сброс');
    await click('.edit'); await input('year','2020'); await shot('edit'); await submit();
    await p.reload();
    assert.deepEqual((await list())[0],{...original[0],year:2020});
    assert.deepEqual((await list()).slice(1),original.slice(1));
    console.log('T05 OK — редактирование с сохранением ID');
    const before = await raw();
    await click('.remove'); await click('#deletion .cancel'); assert.equal(await raw(),before);
    await click('.remove'); await click('#confirm'); await p.reload();
    assert.deepEqual(await list(),original.slice(1));
    console.log('T06 OK — отмена и подтверждение удаления');
    const saved = await raw();
    await add('   ','Автор','Роман','2020');
    assert(await p.isVisible('#editor .error'));
    await input('title','Тест');
    for (const name of ['author','genre']) {
      await input(name,'  '); await submit();
      assert(await p.isVisible('#editor .error')); assert.equal(await raw(),saved);
      await input(name,'Тест');
    }
    for(const val of ['','0','-1','1.2','2e3','abc','12345',String(new Date().getFullYear()+1)]) {
      await input('year',val);await submit();
      assert(await p.isVisible('#editor .error'));assert.equal(await raw(),saved);
    }
    await click('#editor .cancel');
    console.log('T07 OK — пустые обязательные поля и 8 ошибочных значений года');
    await p.setViewportSize({width:360,height:740});
    await add('<b>Заголовок</b>','Автор','Жанр','1');
    assert.equal(await p.locator('article b').count(),0);
    assert.equal(await p.locator('article h2').first().textContent(),'<b>Заголовок</b>');
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    console.log('T08 OK — текст без интерпретации HTML и ширина 360 px');
    const copy = await raw();
    await p.evaluate(()=>{Storage.prototype.setItem=()=>{throw Error('quota')}});
    await click('.remove');await click('#confirm');
    assert(await p.isVisible('#deletion .error')); assert.equal(await raw(),copy);
    assert.equal(await rows.count(),4);
    console.log('T09 OK — отказ записи');
    await p.reload(); await click('.edit');
    await p.evaluate(k=>localStorage.setItem(k,'[]'),key);await submit();
    assert.match(await p.innerText('#editor .error'),/вкладке/); assert.equal(await raw(),'[]');
    console.log('T10 OK — изменение снимка до записи');
    for(const data of ['{',JSON.stringify([original[0],original[0]]),'{}']){
      await p.evaluate(([k,v])=>localStorage.setItem(k,v),[key,data]);await p.reload();
      assert(await p.isDisabled('#add'));assert.equal(await raw(),data);
    }
    assert.deepEqual(errors,[]);
    console.log('T11 OK — повреждённый JSON, повтор ID, неверная структура. Ошибок JS нет');
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
