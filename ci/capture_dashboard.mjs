// Real Chromium/CDP screenshots of the existing local Streamlit application.
// No browser automation dependency or model/data download is introduced here.
import fs from 'node:fs/promises';
import path from 'node:path';
import {spawn, spawnSync} from 'node:child_process';

const root = process.cwd();
const output = path.join(root, 'reports/numerical-ci');
const screenshots = path.join(output, 'share/screenshots');
await fs.mkdir(screenshots, {recursive: true});
const record = {status: 'started', source: 'Real local Streamlit UI in headless Chromium',
  evidence_mode: 'Original-cell verified numerical reproduction; byte identity reported separately',
  views: [], interactions: [], external_requests_blocked: []};
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
let browser;
let browserSocket;

async function until(predicate, label, milliseconds = 45000) {
  const end = Date.now() + milliseconds;
  while (Date.now() < end) {
    if (await predicate()) return;
    await sleep(250);
  }
  throw new Error('Timed out: ' + label);
}

try {
  await until(async () => {
    try {return (await fetch('http://127.0.0.1:8501/_stcore/health')).ok;} catch {return false;}
  }, 'Streamlit health');
  const chrome = ['google-chrome', 'google-chrome-stable', 'chromium', 'chromium-browser']
    .find(name => spawnSync('which', [name]).status === 0);
  if (!chrome) throw new Error('No installed Chromium browser on this runner. No screenshot substituted.');
  record.node = process.version;
  record.browser = spawnSync(chrome, ['--version'], {encoding: 'utf8'}).stdout.trim();
  // This isolated hosted-runner browser exposes CDP only on loopback, with a
  // disposable profile and no external page requests. No host policy is changed.
  browser = spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
    '--disable-background-networking', '--no-first-run', '--disable-extensions',
    '--remote-debugging-address=127.0.0.1', '--remote-debugging-port=9222',
    '--user-data-dir=' + path.join(process.env.RUNNER_TEMP, 'eth-ci-browser-profile'), 'about:blank'], {stdio: 'ignore'});
  await until(async () => {
    try {return (await fetch('http://127.0.0.1:9222/json/version')).ok;} catch {return false;}
  }, 'Chromium CDP');
  const target = await (await fetch('http://127.0.0.1:9222/json/new?about:blank', {method: 'PUT'})).json();
  const ws = new WebSocket(target.webSocketDebuggerUrl);
  browserSocket = ws;
  await new Promise((resolve, reject) => {ws.addEventListener('open', resolve, {once: true}); ws.addEventListener('error', reject, {once: true});});
  let nextId = 0;
  const pending = new Map();
  function send(method, params = {}) {
    const id = ++nextId;
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {pending.delete(id); reject(new Error('CDP timeout: ' + method));}, 15000);
      pending.set(id, {resolve, reject, timer});
      ws.send(JSON.stringify({id, method, params}));
    });
  }
  ws.addEventListener('message', event => {
    const data = JSON.parse(event.data);
    if (data.id) {
      const request = pending.get(data.id);
      if (!request) return;
      clearTimeout(request.timer); pending.delete(data.id);
      data.error ? request.reject(new Error(data.error.message)) : request.resolve(data.result);
    } else if (data.method === 'Fetch.requestPaused') {
      const {requestId, request} = data.params;
      const local = request.url.startsWith('http://127.0.0.1:8501/') || request.url.startsWith('data:');
      if (!local) record.external_requests_blocked.push(request.url.split('?')[0]);
      send(local ? 'Fetch.continueRequest' : 'Fetch.failRequest', local ? {requestId} : {requestId, errorReason: 'BlockedByClient'}).catch(() => {});
    }
  });
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Fetch.enable', {patterns: [{urlPattern: '*', requestStage: 'Request'}]});
  await send('Emulation.setDeviceMetricsOverride', {width: 1560, height: 1400, deviceScaleFactor: 1, mobile: false});
  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true});
    if (result.exceptionDetails) throw new Error('Browser expression failed: ' +
      (result.exceptionDetails.exception?.description || result.exceptionDetails.text));
    return result.result.value;
  }
  const text = async () => {
    try {return await evaluate('document.body?.innerText || ""');}
    catch (error) {
      if (/context.*(destroyed|not found)|Cannot find context/i.test(error.message)) return '';
      throw error;
    }
  };
  async function view(key, ready, name) {
    await send('Page.navigate', {url: 'http://127.0.0.1:8501/?view=' + key});
    await until(async () => {
      const content = await text();
      return content.includes(ready) || content.includes('differs from the accepted numerical evidence');
    }, key + ' content');
    if ((await text()).includes('differs from the accepted numerical evidence')) {
      await screenshot(name);
      record.views.push({view: key, page_loaded: true, chart_rendered: false,
        status: 'blocked_by_unchanged_evidence_guard', screenshot: 'screenshots/' + name});
      return false;
    }
    await until(async () => await evaluate("document.querySelectorAll('[data-testid*=VegaLite] canvas, [data-testid*=VegaLite] svg').length > 0"), key + ' rendered chart');
    await sleep(500);
    record.views.push({view: key, page_loaded: true, chart_rendered: true, screenshot: 'screenshots/' + name});
    return true;
  }
  async function screenshot(name) {
    const result = await send('Page.captureScreenshot', {format: 'png', captureBeyondViewport: false});
    await fs.writeFile(path.join(screenshots, name), Buffer.from(result.data, 'base64'));
  }

  if (await view('final', 'HAR versus persistence', 'final-evaluation.png')) {
  const finalText = await text();
  if (!finalText.includes('Original-versus-reconstructed cells verified')) throw new Error('Required numerical verification disclosure is absent.');
  for (const required of ['365', '-0.125484', '0.975247', '1.056913']) {
    if (!finalText.includes(required)) throw new Error('Final displayed metric is missing: ' + required);
  }
  await screenshot('final-evaluation.png');
  }

  if (await view('explorer', 'Forecast explorer', 'forecast-explorer.png')) {
  const clicked = await evaluate("(() => { const label = Array.from(document.querySelectorAll('label')).find(el => el.textContent.includes('Q3')); if (!label) return false; label.click(); return true; })()");
  if (!clicked) throw new Error('Q3 control is unavailable.');
  await until(async () => (await text()).includes('Saved Q3 diagnostic'), 'Q3 selection updates');
  const q3 = await text();
  if (!q3.includes('92 paired dates') || !q3.includes('0.735429') || !q3.includes('0.720074')) throw new Error('Saved Q3 diagnostic does not match the displayed data.');
  record.interactions.push({view: 'explorer', action: 'Selected Q3; date window, paired count and saved metrics updated', passed: true});
  await sleep(500);
  await screenshot('forecast-explorer.png');
  }

  await view('correlations', 'How much do HAR inputs overlap?', 'correlations.png');
  const correlations = await text();
  if (!correlations.includes('740') || !correlations.includes('356')) throw new Error('Training sample counts do not match.');
  const expanded = await evaluate("(() => {const item = Array.from(document.querySelectorAll('summary')).find(el => el.textContent.includes('Excluded dates and artifact provenance')); if (!item) return false; item.click(); return true;})()");
  if (!expanded) throw new Error('Correlation provenance control is unavailable.');
  await until(async () => (await text()).includes('numerical-ci-training-reconstruction'), 'correlation provenance');
  record.interactions.push({view: 'correlations', action: 'Opened excluded-date/provenance panel', passed: true});
  await screenshot('correlations.png');
  record.status = record.views.every(view => view.chart_rendered) ? 'passed' : 'partial_evidence_guard_block';
  if (record.status !== 'passed') process.exitCode = 1;
  ws.close();
} catch (error) {
  record.status = 'failed';
  record.error = error.message;
  process.exitCode = 1;
} finally {
  if (browserSocket) browserSocket.close();
  if (browser) browser.kill('SIGTERM');
  await fs.writeFile(path.join(output, 'capture.json'), JSON.stringify(record, null, 2) + '\n');
  console.log('BROWSER_RESULT_JSON=' + JSON.stringify(record));
}
