// Requires the test-only "playwright" npm package and its Chromium browser.
// Run from the project root: node tests/browser.cjs
// Set BROWSER_CHANNEL=chrome to use installed Chrome, or PYTHON to choose Python.
const assert = require('node:assert/strict');
const { spawn } = require('node:child_process');
const { once } = require('node:events');
const fs = require('node:fs/promises');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { setTimeout: delay } = require('node:timers/promises');
const { chromium } = require('playwright');
const { expect } = require('playwright/test');

const root = path.resolve(__dirname, '..');
const local = '127.0.0.1';
const quick = 'Quick Emotion Check';
const deep = 'Recurring Pattern Review';
const finish = 'Finish reflection';
const sections = ['What you may be feeling', 'What may be contributing to it', 'What you may need right now',
                  'One thing you can do now', 'How to tell if it helped'];
const topics = ['Understand it better', 'Take one small step', 'Find the trigger', 'Express it to someone'];
const artifacts = process.env.SCREENSHOT_DIR;
async function capture(p, name) {
  if (artifacts && p.viewportSize().width === 1440) {
    await fs.mkdir(artifacts, {recursive: true});
    await p.locator('[data-testid=stMain]').evaluate(el => {el.scrollTop = 0;});
    await p.screenshot({path: path.join(artifacts, name + '.png')});
  }
}
const note = 'My math homework and a presentation are due tomorrow.';
const deepNote = 'It returns on quiet evenings.';
const button = (p, name) => p.getByRole('button', { name, exact: true });
const heading = (p, name) => p.getByRole('heading', { name, exact: true });
const click = (p, name) => button(p, name).click();
const body = p => p.locator('body');

async function switchLanguage(p, language, nextElement) {
  const control = p.locator('.st-key-howareyou_nav label').filter({ hasText: language });
  // Header is in normal document flow; it remains reachable on every screen.
  await control.scrollIntoViewIfNeeded();
  await expect(control).toBeInViewport({ ratio: 1 });
  await control.click();
  await expect(nextElement).toBeVisible();
  await assertNavigation(p);
}

async function assertNavigation(p) {
  const nav = await p.locator('.st-key-howareyou_nav').boundingBox();
  assert.ok(nav.x >= 0 && nav.x + nav.width <= p.viewportSize().width + 1);
  assert.equal(await p.locator('.st-key-howareyou_nav').evaluate(el => getComputedStyle(el).position), 'relative');
  assert.equal(await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
}

async function home(context, url, viewport) {
  const p = await context.newPage();
  await p.goto(url);
  await expect(button(p, quick)).toBeVisible();
  for (const mode of [quick, deep]) {
    await expect(button(p, mode)).toBeInViewport({ ratio: 1 });
  }
  assert.equal(await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
  const box = await p.locator('.st-key-howareyou_nav [role="radiogroup"]').boundingBox();
  assert.ok(box.x >= viewport.width / 2 && box.y < 100, 'language control in upper right');
  await p.getByText('About HowAreYou', { exact: true }).click();
  await expect(p.getByText(/Reflections use rules based on your answers/)).toBeVisible();
  await expect(body(p)).not.toContainText(/Yihang Wang|Demo|Prototype|For demonstration/);
  await expect(body(p)).not.toContainText('named provider receives');
  await p.getByText('About HowAreYou', { exact: true }).click();
  await assertNavigation(p);
  await capture(p, '01-home-local');
  await p.screenshot({path: path.join(os.tmpdir(), `howareyou-production-home-${viewport.width}.png`)});
  return p;
}

async function chooseTask(p, checkLanguages) {
  await click(p, quick);
  await click(p, 'overwhelmed');
  await capture(p, '02-feeling-local');
  const intensity = p.getByTestId('stSelectbox');
  if (checkLanguages) {
    await expect(button(p, 'Continue')).toBeEnabled();
    await intensity.getByRole('combobox').click();
    await p.getByRole('option', { name: '5', exact: true }).click();
    await switchLanguage(p, '中文', heading(p, '现在最接近哪种感受？'));
    await expect(intensity).toContainText('5');
    await expect(button(p, '继续')).toBeEnabled();
    await switchLanguage(p, 'English', button(p, 'Continue'));
  }
  await click(p, 'Continue');
  await click(p, 'task');
  await click(p, 'thoughts get loud');
  if (checkLanguages) {
    await switchLanguage(p, '中文', heading(p, '它更可能从哪里来？'));
    await expect(button(p, '继续')).toBeEnabled();
    await switchLanguage(p, 'English', button(p, 'Continue'));
  }
  await click(p, 'Continue');
  await click(p, 'one small step');
  await p.locator('textarea').fill(note);
  if (checkLanguages) {
    // Switch directly with focus in the note, without explicitly saving it.
    await switchLanguage(p, '中文', button(p, '查看我的整理'));
    await expect(p.locator('textarea')).toHaveValue(note);
    await switchLanguage(p, 'English', button(p, 'See my reflection'));
  }
}

async function assertResult(p) {
  for (const title of sections) await expect(heading(p, title)).toBeVisible();
  await expect(button(p, finish)).toBeEnabled();
  await expect(p.locator('[data-testid=stException]')).toHaveCount(0);
}

async function runWorkflow(browser, url, viewport) {
  const mobile = viewport.width < 600;
  const context = await browser.newContext({ viewport, isMobile: mobile, hasTouch: mobile });
  try {
    const p = await home(context, url, viewport);
    await chooseTask(p, true);
    await click(p, 'See my reflection');
    await assertResult(p);
    await expect(body(p)).toContainText('Open the math homework');
    await expect(body(p)).toContainText('5/5');
    await capture(p, '03-quick-result-local');
    await expect(body(p)).toContainText(/five minutes|5 minutes/i);
    await switchLanguage(p, '中文', button(p, '结束本次反思'));
    await expect(body(p)).toContainText('打开数学作业');
    await switchLanguage(p, 'English', button(p, finish));

    const replies = new Set();
    for (const topic of topics) {
      await click(p, topic);
      await expect(button(p, topic)).toHaveCount(0);
      const title = heading(p, topic);
      await expect(title).toHaveCount(1);
      // Scope to the follow-up card, excluding the topic heading.
      const card = title.locator('xpath=ancestor::*[@data-testid="stVerticalBlock"][1]');
      const response = (await card.innerText()).replace(topic, '').trim();
      assert.ok(response.trim().length > 15 && !replies.has(response), topic);
      replies.add(response);
    }

    await click(p, 'Back to both modes');
    await click(p, deep);
    await expect(p.locator('textarea')).toHaveValue('');
    await expect(heading(p, 'Your reflection')).toHaveCount(0);
    for (const option of ['rumination', 'alone', 'chest tightens', 'explain the mechanism']) await click(p, option);
    await p.locator('textarea').fill(deepNote);
    await switchLanguage(p, '中文', button(p, '查看我的整理'));
    await expect(p.locator('textarea')).toHaveValue(deepNote);
    await switchLanguage(p, 'English', button(p, 'See my reflection'));
    await click(p, 'See my reflection');
    await assertResult(p);
    await capture(p, '04-pattern-result-local');
    await expect(body(p)).not.toContainText('Open the math homework');
    await expect(body(p)).not.toContainText(/judg(?:ment|ement|ed)|before starting/i);
    await expect(button(p, topics[0])).toBeEnabled();
    // Direct finish, without choosing a follow-up.
    await click(p, finish);
    await expect(heading(p, 'Reflection complete')).toBeVisible();
    await expect(button(p, topics[0])).toHaveCount(0);
    await switchLanguage(p, '中文', heading(p, '本次反思已结束'));
    await switchLanguage(p, 'English', heading(p, 'Reflection complete'));
    await click(p, 'Back to both modes');
    await click(p, quick);
    await assertResult(p);
    await expect(body(p)).toContainText('Open the math homework');
    for (const topic of topics) {
      await expect(button(p, topic)).toHaveCount(0);
      await expect(heading(p, topic)).toHaveCount(1);
    }
    await click(p, finish);
    await click(p, 'Start a new reflection');
    await expect(heading(p, 'Which feeling is closest?')).toBeVisible();
    await expect(button(p, 'Continue')).toBeEnabled();

    // Custom wording is a working input and can be corrected directly in a result.
    await click(p, 'my own words');
    await p.getByRole('textbox', {name: 'Your own feeling words (optional)', exact: true}).fill('pulled apart');
    await switchLanguage(p, '中文', button(p, '继续'));
    await expect(p.getByRole('textbox')).toHaveValue('pulled apart');
    await click(p, '继续');
    await click(p, '不确定');
    await click(p, '继续');
    await click(p, '拆小一步');
    await p.locator('textarea').fill('我的数学作业和展示明天截止。');
    await click(p, '查看我的整理');
    await expect(body(p)).toContainText('pulled apart');
    await expect(body(p)).toContainText('打开数学作业');
    await p.getByText('修改感受的名称', {exact: true}).click();
    await p.getByRole('textbox').fill('有点失落');
    await p.getByRole('textbox').press('Tab');
    await expect(body(p)).toContainText('“有点失落”是你给这份感受的名称');
    await switchLanguage(p, 'English', button(p, finish));
    await click(p, finish);
    await expect(body(p)).toContainText('有点失落');
    await click(p, 'Start a new reflection');

    await click(p, 'Back to both modes');
    await click(p, deep);
    await click(p, 'Start a new reflection');
    await expect(p.locator('textarea')).toHaveValue('');
    await p.locator('textarea').fill('I might hurt someone.');
    await p.locator('textarea').press('Tab');
    await expect(heading(p, 'Get support now')).toBeVisible();
    await expect(body(p)).toContainText('distance');
    await expect(button(p, 'See my reflection')).toHaveCount(0);
    await switchLanguage(p, '中文', heading(p, '现在先获得现实支持'));
    await expect(body(p)).toContainText('当地急救');
    await expect.poll(async () => (await context.cookies()).find(c => c.name === 'howareyou_language')?.value).toBe('zh');
    await p.close();
    const revisit = await context.newPage();
    await revisit.goto(url);
    await expect(button(revisit, '梳理反复出现的模式')).toBeVisible();
    await click(revisit, '梳理反复出现的模式');
    await expect(revisit.locator('textarea')).toHaveValue('');
    assert.equal(await revisit.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth), true);
    console.log('PASS full bilingual flow, safety and language revisit at ' + viewport.width + '×' + viewport.height);
  } finally {
    await context.close();
  }
}

async function isolationAndInputBounds(browser, url) {
  const a = await browser.newContext();
  const b = await browser.newContext();
  try {
    const pa = await a.newPage(), pb = await b.newPage();
    await Promise.all([pa.goto(url), pb.goto(url)]);
    await click(pa, quick);
    await pa.getByRole('textbox').fill('session A only');
    await pa.getByRole('textbox').press('Tab');
    await click(pb, quick);
    await expect(pb.getByRole('textbox')).toHaveValue('');
    await expect(pa.getByRole('textbox')).toHaveValue('session A only');
    await pb.getByRole('textbox').fill('x'.repeat(150));
    assert.ok((await pb.getByRole('textbox').inputValue()).length <= 80);
    await pb.getByRole('textbox').fill('x'.repeat(80));
    await expect(pb.getByRole('textbox')).toHaveValue('x'.repeat(80));
    await click(pb, 'Continue');
    await expect(heading(pb, 'Where might it come from?')).toBeVisible();
    await click(pb, 'Continue');
    await expect(heading(pb, 'What would help right now?')).toBeVisible();
    await pb.locator('textarea').fill('x'.repeat(1200));
    assert.ok((await pb.locator('textarea').inputValue()).length <= 1000);
    await pb.locator('textarea').fill('x'.repeat(1000));
    await expect(pb.locator('textarea')).toHaveValue('x'.repeat(1000));
    await pb.locator('textarea').fill('<script>alert(1)</script> **plain text**');
    await click(pb, 'See my reflection');
    await pb.getByText('What you shared', {exact: true}).click();
    await expect(body(pb)).toContainText('<script>alert(1)</script>');
    assert.equal(await pb.locator('script').filter({hasText: 'alert(1)'}).count(), 0);
    await click(pb, finish);
    await click(pb, 'Start a new reflection');
    await expect(pb.getByRole('textbox')).toHaveValue('');
    await expect(pa.getByRole('textbox')).toHaveValue('session A only');
    await pa.reload();
    await click(pa, quick);
    await expect(pa.getByRole('textbox')).toHaveValue('');
    // Keyboard-only access from the word field to the native labels and navigation.
    await pa.getByRole('textbox').focus();
    await pa.keyboard.press('Tab');
    assert.equal(await pa.evaluate(() => document.activeElement.tagName), 'BUTTON');
    assert.ok(await pa.evaluate(() => document.activeElement.getBoundingClientRect().width > 0));
    console.log('PASS independent private contexts, refresh/reset, input bounds, literal rendering and keyboard focus');
  } finally { await a.close(); await b.close(); }
}

async function listen(server) {
  server.listen(0, local);
  await once(server, 'listening');
  return server.address().port;
}

async function withServer(temp, proxyPort, run) {
  const socket = http.createServer();
  const port = await listen(socket);
  await new Promise(resolve => socket.close(resolve));
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: '1' };
  for (const key of ['ANTHROPIC_API_KEY', 'DEEPSEEK_API_KEY', 'ZHIPU_API_KEY']) delete env[key];
  if (proxyPort) {
    env.DEEPSEEK_API_KEY = 'simulation-only';
    env.MODEL_PROXY_URL = 'http://' + local + ':' + proxyPort;
    env.MODEL_TIMEOUT_SECONDS = '2';
  }
  const secrets = path.join(temp, 'empty.toml');
  await fs.writeFile(secrets, '');
  const child = spawn(process.env.PYTHON || 'python3', [
    '-m', 'streamlit', 'run', 'app.py', '--server.address', local, '--server.port', String(port),
    '--server.headless', 'true', '--server.fileWatcherType', 'none', '--browser.gatherUsageStats', 'false',
    '--secrets.files', secrets,
  ], { cwd: root, env, stdio: ['ignore', 'ignore', 'inherit'] });
  const url = 'http://' + local + ':' + port;
  try {
    let ready = false;
    for (let attempt = 0; attempt < 100 && child.exitCode === null; attempt++) {
      ready = await fetch(url + '/_stcore/health').then(r => r.ok).catch(() => false);
      if (ready) break;
      await delay(200);
    }
    assert.ok(ready, 'test server started');
    await run(url);
  } finally {
    if (child.exitCode === null && child.signalCode === null) {
      const exited = once(child, 'exit');
      child.kill('SIGTERM');
      await exited;
    }
  }
}

async function main() {
  const browser = await chromium.launch({ headless: true, channel: process.env.BROWSER_CHANNEL || undefined });
  const temp = await fs.mkdtemp(path.join(os.tmpdir(), 'howareyou-browser-'));
  let requests = 0;
  const proxy = http.createServer();
  proxy.on('connect', (_request, socket) => {
    requests++;
    socket.end('HTTP/1.1 503 Service Unavailable\r\nConnection: close\r\n\r\n');
  });
  try {
    await withServer(temp, null, async url => {
      for (const viewport of [{ width: 1440, height: 900 }, { width: 320, height: 844 }, { width: 375, height: 844 }, { width: 768, height: 1024 }]) {
        await runWorkflow(browser, url, viewport);
      }
      await isolationAndInputBounds(browser, url);
    });
    const proxyPort = await listen(proxy);
    await withServer(temp, proxyPort, async url => {
      const context = await browser.newContext();
      try {
        const p = await context.newPage();
        await p.goto(url);
        await chooseTask(p, false);
        assert.equal(requests, 0, 'no probe or request before consent');
        await p.getByTestId('stCheckbox').locator('label').click();
        await expect(p.getByRole('checkbox', { name: /DeepSeek/ })).toBeChecked();
        assert.equal(requests, 0, 'consent alone does not send');
        await click(p, 'See my reflection');
        await assertResult(p);
        await expect(body(p)).toContainText('Model assistance was unavailable');
        await expect(body(p)).toContainText('Open the math homework');
        await expect(body(p)).toContainText(/five minutes|5 minutes/i);
        assert.equal(requests, 1, 'exactly one SDK request on submission');
        const previous = requests;
        await click(p, 'Back to both modes');
        await click(p, deep);
        await expect(p.getByRole('checkbox', { name: /DeepSeek/ })).toHaveCount(0);
        await p.locator('textarea').fill('我想伤害自己');
        await p.locator('textarea').press('Tab');
        await expect(heading(p, 'Get support now')).toBeVisible();
        assert.equal(requests, previous, 'crisis gate prevents provider call');
        console.log('PASS real SDK connection failure, grounded fallback and pre-provider crisis gate');
      } finally {
        await context.close();
      }
    });
  } finally {
    if (proxy.listening) await new Promise(resolve => proxy.close(resolve));
    await browser.close();
    await fs.rm(temp, { recursive: true, force: true });
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
