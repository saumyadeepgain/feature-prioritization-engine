const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const web = path.resolve(__dirname, '../web');
const read = file => fs.readFileSync(path.join(web, file), 'utf8');

test('the project index points to published files and counts each listed project', () => {
  const html = read('index.html');
  const links = Array.from(html.matchAll(/href="([^"]+)"/g), m => m[1]);
  const count = (html.match(/<article>/g) || []).length;
  assert.ok(html.includes('All ' + count + ' projects'));
  for (const href of links) {
    const file = href.split('#')[0];
    if (file && file !== './' && !file.startsWith('https://')) {
      assert.ok(read(file).length > 0, 'Missing ' + href);
    }
  }
  for (const target of ['studio.html', 'offerlab.html', 'studio.html#site',
                        'studio.html#delivery', 'studio.html#split', 'studio.html#rag']) {
    assert.ok(links.includes(target), target);
  }
});

test('the published build includes aggregate-only Studio and a working OfferLab entry point', () => {
  const studio = read('studio.html');
  const payload = JSON.parse(studio.split('const DB=')[1].split(';\n')[0]);
  assert.equal(payload.queue.length, 100);
  assert.equal(payload.queue[9].hits, 134);
  assert.equal(Object.hasOwn(payload, 'hold'), false);
  assert.equal(Object.hasOwn(payload.model, 'trees'), false);
  const offer = read('offerlab.html');
  for (const element of ['margin','cost','audience','save','reset']) {
    assert.ok(offer.includes('id="' + element + '"'));
  }
  assert.ok(offer.includes('OfferLab_decision.txt'));
});
