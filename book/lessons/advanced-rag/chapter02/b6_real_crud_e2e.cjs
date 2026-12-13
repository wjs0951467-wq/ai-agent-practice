// B6 real Supabase(PostgreSQL) CRUD through the real UI -> vite preview -> guarded FastAPI -> personal crud_test table.
// Needs explicit approval for test-data writes. Prerequisites (see b6_ui_regression.cjs for the servers):
//   B6_MARKER=B6-CRUD-<unique> python b6_guarded_crud_server.py   (port 8000, SQL guard)
//   npx vite preview --outDir <tmp>/dist --port 4173
//   B6_MARKER=... PY=<venv python> node b6_real_crud_e2e.cjs      (run where playwright-core is installed)
// The CRUD token is read from the Starter Kit .env inside this process and is never printed.
const { chromium } = require('playwright-core');
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const BASE = 'http://127.0.0.1:4173';
const MARKER = process.env.B6_MARKER;
const PY = process.env.PY;
const HERE = __dirname;
const KIT = path.resolve(HERE, '..', '..', '..', '..', 'practice', 'advanced-rag', 'instructor-starter-kit');
if (!MARKER || !MARKER.startsWith('B6-CRUD-') || !PY) { console.error('HOLD: B6_MARKER and PY are required'); process.exit(2); }

const token = (fs.readFileSync(path.join(KIT, '.env'), 'utf8').match(/^CRUD_API_TOKEN=(.*)$/m) || [])[1]?.trim().replace(/^["']|["']$/g, '');
if (!token) { console.error('HOLD: CRUD_API_TOKEN missing'); process.exit(2); }

const log = [];
const step = (id, ok, detail = '') => { log.push({ id, ok, detail }); console.log(`${ok ? 'PASS' : 'FAIL'}  ${id}  ${detail}`); if (!ok) throw new Error(`${id} failed`); };
const verify = () => JSON.parse(execFileSync(PY, [path.join(HERE, 'b6_crud_verify.py'), MARKER], { encoding: 'utf8' }).trim().split('\n').pop());

(async () => {
  const external = [];
  const browser = await chromium.launch({ executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', headless: true });
  const ctx = await browser.newContext({ locale: 'ko-KR' });
  const page = await ctx.newPage();
  await page.route('**/*', (route) => {
    const u = new URL(route.request().url());
    if (u.hostname !== '127.0.0.1' && u.hostname !== 'localhost') { external.push(u.hostname); return route.abort(); }
    return route.continue();
  });
  let testId = null;
  const createdText = `${MARKER} 생성`;
  const updatedText = `${MARKER} 수정`;
  try {
    // 0) before
    const before = verify();
    step('C0 사전 확인(독립 조회)', before.test_rows.length === 0, `test rows=0, other rows=${before.others.count}`);

    await page.goto(BASE, { waitUntil: 'networkidle' });
    const sec = page.locator('section', { has: page.getByRole('heading', { name: 'Supabase CRUD Test' }) });

    // 1) wrong token must be rejected by the real API (401)
    await sec.getByPlaceholder('CRUD API 인증 토큰').fill('definitely-wrong-token');
    await sec.getByRole('button', { name: '인증', exact: true }).click();
    await sec.getByRole('alert').filter({ hasText: 'HTTP 401' }).waitFor({ timeout: 10000 });
    step('C1 잘못된 토큰 거부(HTTP 401)', true);
    await sec.getByRole('button', { name: '인증 해제' }).click();

    // 2) real auth + DB health + list
    await sec.getByPlaceholder('CRUD API 인증 토큰').fill(token);
    await sec.getByRole('button', { name: '인증', exact: true }).click();
    await sec.getByText('인증 완료 · DB 연결 성공').waitFor({ timeout: 15000 });
    step('C2 인증 및 DB 연결(health) + 목록 조회(READ)', true, '실제 DB 연결 성공');

    // 3) CREATE
    await sec.getByPlaceholder('등록할 내용을 입력하세요.').fill(createdText);
    await sec.getByRole('button', { name: '등록', exact: true }).click();
    const msg = await sec.getByText(/등록 성공: ID \d+/).innerText({ timeout: 15000 });
    testId = Number(msg.match(/ID (\d+)/)[1]);
    let v = verify();
    step('C3 CREATE(INSERT) 1건', v.test_rows.length === 1 && v.test_rows[0].id === testId && v.test_rows[0].content === createdText,
      `id=${testId}, DB 독립 조회로 내용 일치 확인`);
    step('C3b 기존 데이터 불변', v.others.count === before.others.count && v.others.md5 === before.others.md5, `other rows=${v.others.count}`);

    // 4) READ (UI list shows the row)
    await sec.getByRole('button', { name: '목록 조회 / 새로고침' }).click();
    await sec.getByText('데이터 조회 성공').waitFor({ timeout: 15000 });
    await sec.getByText(createdText).waitFor({ timeout: 5000 });
    step('C4 READ(SELECT) 화면 목록에 테스트 행 표시', true, `id=${testId}`);

    // 5) UPDATE
    const card = () => sec.locator('div', { has: page.getByText(`ID: ${testId}`, { exact: true }) }).last();
    await card().getByRole('button', { name: '수정' }).click();
    await card().locator('input').fill(updatedText);
    await card().getByRole('button', { name: '저장' }).click();
    await sec.getByText(`수정 성공: ID ${testId}`).waitFor({ timeout: 15000 });
    v = verify();
    step('C5 UPDATE 1건', v.test_rows.length === 1 && v.test_rows[0].id === testId && v.test_rows[0].content === updatedText,
      `id=${testId}, DB 독립 조회로 변경 내용 일치 확인`);
    await sec.getByText(updatedText).waitFor({ timeout: 5000 });

    // 6) DELETE
    page.once('dialog', (d) => d.accept());
    await card().getByRole('button', { name: '삭제' }).click();
    await sec.getByText(`삭제 성공: ID ${testId}`).waitFor({ timeout: 15000 });
    v = verify();
    step('C6 DELETE 1건 후 삭제 확인(SELECT)', v.test_rows.length === 0, `id=${testId} 행 없음`);
    step('C6b 기존 데이터 불변(개수·해시)', v.others.count === before.others.count && v.others.md5 === before.others.md5, `other rows=${v.others.count}`);
    if (await sec.getByText(updatedText).count()) throw new Error('deleted row still visible in UI');

    // 7) logout
    await sec.getByRole('button', { name: '인증 해제' }).click();
    await sec.getByText('인증이 필요합니다.').waitFor();
    step('C7 인증 해제', true);
    step('C8 외부 호스트 요청 0건', external.length === 0, `external=${external.length}`);
  } catch (e) {
    console.log('ERROR', String(e.message).split('\n')[0]);
    // cleanup: only the row this run created (guard server refuses any other id or statement)
    try {
      const v = verify();
      if (v.test_rows.length && testId !== null) {
        const r = await ctx.request.delete(`http://127.0.0.1:8000/api/crud/${testId}`, { headers: { Authorization: `Bearer ${token}` } });
        console.log('CLEANUP delete of own test row, HTTP', r.status(), 'remaining:', verify().test_rows.length);
      } else if (v.test_rows.length) {
        console.log('CLEANUP NEEDED: test row exists but its id was not captured; ids:', v.test_rows.map((x) => x.id));
      }
    } catch (c) { console.log('CLEANUP failed', String(c.message).split('\n')[0]); }
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
  const pass = log.filter((l) => l.ok).length;
  console.log(`\nSUMMARY ${pass}/${log.length} PASS; test id=${testId}`);
})();
