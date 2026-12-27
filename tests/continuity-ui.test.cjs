const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../web/index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function page() {
  const elements = new Map();
  const paint = () => {};
  const canvasContext = {
    scale: paint, clearRect: paint, beginPath: paint, moveTo: paint,
    lineTo: paint, stroke: paint, fillText: paint,
  };
  function getElementById(id) {
    if (!elements.has(id)) elements.set(id, {
      clientWidth: 800, clientHeight: 250, style: {}, textContent: '',
      getContext: () => canvasContext, addEventListener: paint,
    });
    return elements.get(id);
  }
  let requests = 0;
  const context = vm.createContext({
    document: { getElementById }, window: { addEventListener: paint },
    devicePixelRatio: 1, Date, Number, Math, JSON, console,
    AbortController, setTimeout, clearTimeout,
    fetch: async () => {
      ++requests;
      return { ok: true, status: 200, text: async () => JSON.stringify({
        result: '未提示房颤', quality_label: '良好', af_model_score: 0.01,
        quality_scores: [0, 0, 1], sampling_hz: 25, ir_range: 200,
      }) };
    },
  });
  vm.runInContext(script, context);
  return {
    send: row => vm.runInContext(`show(${JSON.stringify(row)})`, context),
    element: getElementById,
    requests: () => requests,
  };
}

function sample(i, protocol = 3, overflow = 0, softwareOverrun = 0) {
  return {
    sensor_ok: true, finger: true, sample_id: i, uptime_ms: i * 40,
    ir: 100000 + i % 200, red: 80000 + i % 200,
    spo2_valid: false, heart_rate_valid: false,
    continuity_protocol: protocol, fifo_overflow_total: overflow,
    software_overrun_total: softwareOverrun,
  };
}

async function main() {
  const stable = page();
  for (let i = 1; i <= 751; ++i) stable.send(sample(i));
  await new Promise(setImmediate);
  assert.equal(stable.requests(), 1);
  assert.equal(stable.element('modelResult').textContent, '未提示房颤');

  const old = page();
  for (let i = 1; i <= 751; ++i) old.send(sample(i, null, i));
  await new Promise(setImmediate);
  assert.equal(old.requests(), 1);
  assert.match(old.element('modelHint').textContent, /FIFO 连续性未验证/);

  const oldCounter = page();
  for (let i = 1; i <= 751; ++i) oldCounter.send(sample(i, 2, i));
  await new Promise(setImmediate);
  assert.equal(oldCounter.requests(), 1);

  const dropped = page();
  for (let i = 1; i <= 751; ++i) dropped.send(sample(i, 3, 0, i >= 400 ? 1 : 0));
  await new Promise(setImmediate);
  assert.equal(dropped.requests(), 0);
  assert.match(dropped.element('continuityDetails').textContent, /库内样本覆盖/);
  console.log('continuity UI checks passed');
}

main().catch(error => { console.error(error); process.exitCode = 1; });
