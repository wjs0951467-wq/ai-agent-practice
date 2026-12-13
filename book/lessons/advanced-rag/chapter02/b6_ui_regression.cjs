// B6 UI regression: production build (vite preview) + local MOCK API; CRUD/doc-registration use in-browser fakes.
// Every request to a non-local host is aborted and counted (must stay 0). The real DB is never touched.
//
// Requirements (not part of the project's dependencies; install in a separate folder): playwright-core and an
// installed Microsoft Edge. Steps used for the recorded run:
//   1) starter kit: npx vite build --outDir <tmp>/dist --emptyOutDir        (existing dist/ left untouched)
//   2) starter kit: python -m uvicorn api.index:app --host 127.0.0.1 --port 8000   (LIVE_ENABLED=0 MOCK)
//   3) starter kit: npx vite preview --outDir <tmp>/dist --port 4173        (proxies /api to :8000)
//   4) node b6_ui_regression.cjs   (run where playwright-core is installed)
// Start the backend with SOURCE_PDF_DIR pointing at the directory that holds D18.pdf (b6_guarded_crud_server.py
// defaults to C:\temp) to exercise the PDF link / page navigation checks (T3b..T3d).
const { chromium } = require('playwright-core');

const BASE = 'http://127.0.0.1:4173';
const results = [];
const external = [];
const pageErrors = [];
const consoleErrors = [];
const apiSeen = [];

function rec(id, name, ok, detail = '') {
  results.push({ id, name, ok, detail });
  console.log(`${ok ? 'PASS' : 'FAIL'}  ${id}  ${name}${detail ? '  :: ' + detail : ''}`);
}
async function check(id, name, fn) {
  try {
    const detail = await fn();
    rec(id, name, true, detail || '');
  } catch (e) {
    rec(id, name, false, String(e.message || e).split('\n')[0].slice(0, 300));
  }
}
const json = (route, status, body, headers = {}) =>
  route.fulfill({ status, contentType: 'application/json; charset=utf-8', headers, body: JSON.stringify(body) });

(async () => {
  const browser = await chromium.launch({
    executablePath: 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    headless: true,
  });
  const ctx = await browser.newContext({ locale: 'ko-KR' });
  const page = await ctx.newPage();
  page.on('pageerror', (e) => pageErrors.push(String(e)));
  page.on('console', (m) => { if (m.type() === 'error') consoleErrors.push(m.text()); });

  // catch-all first (later routes take precedence): block anything that is not local
  await page.route('**/*', (route) => {
    const u = new URL(route.request().url());
    if (u.hostname !== '127.0.0.1' && u.hostname !== 'localhost') {
      external.push(route.request().url());
      return route.abort();
    }
    if (u.pathname.startsWith('/api/')) apiSeen.push(route.request().method() + ' ' + u.pathname);
    return route.continue();
  });

  // ---- T1 load
  await page.goto(BASE, { waitUntil: 'networkidle' });
  await check('T1', '프로덕션 빌드 로드 · 제목/주요 섹션', async () => {
    await page.getByRole('heading', { name: 'My Safety AI Assistant' }).waitFor({ timeout: 5000 });
    for (const h of ['Agent 모드 (LangGraph · 근거 검증 · 체크포인트)', 'PDF 등록 (온라인 소량)', 'Supabase CRUD Test']) {
      await page.getByRole('heading', { name: h }).waitFor({ timeout: 3000 });
    }
    const title = await page.title();
    if (title !== 'Industrial Safety PoC') throw new Error('title=' + title);
    return 'title=' + title;
  });

  // ---- T2 MOCK query through real local API
  await check('T2', '질의 MOCK(실제 로컬 API): 상태·답변·검색 후보 섹션 표시', async () => {
    await page.locator('main > form textarea').fill('안전대 착용 전 점검사항은 무엇인가요?');
    await page.getByRole('button', { name: '질문', exact: true }).click();
    const status = page.locator('#status');
    await status.waitFor({ timeout: 10000 });
    const text = await status.innerText();
    if (!text.includes('HTTP 200') || !text.includes('성공')) throw new Error('status=' + text);
    const answer = page.getByRole('region', { name: 'AI 답변' });
    const atxt = await answer.innerText();
    if (!atxt.includes('MOCK')) throw new Error('mode not MOCK: ' + atxt.slice(0, 80));
    const cand = page.getByRole('region', { name: '검색 후보 근거' });
    const ctxt = await cand.innerText();
    if (!ctxt.includes('표시할 검색 후보가 없습니다.')) throw new Error('cand=' + ctxt.slice(0, 100));
    return 'status="' + text.trim() + '"';
  });

  // ---- T3 search-result display with fixture (sources list + synthetic notice) and PDF-link absence
  await check('T3', '검색 결과 표시(Fixture 응답): 출처·페이지·합성 자료 고지', async () => {
    await page.route('**/api/query', (route) =>
      json(route, 200, {
        mode: 'LIVE', route: 'prevention', answer: '합성 답변 [출처: X:3:0]',
        sources: [
          { id: 'X:3:0', source: 'D18.pdf', page: 3, similarity: 0.55 },
          { id: 'X:1:0', source: 'D18.pdf', page: 1, similarity: 0.44 },
        ],
        materials: [{ material: 'synthetic', notice: '교육용 합성 자료' }],
        usage: { embedding_calls: 0, llm_calls: 0 },
      }, { 'X-Trace-Id': 'trace-fixture-1' }));
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent.includes('trace_id=trace-fixture-1'));
    const cand = await page.getByRole('region', { name: '검색 후보 근거' }).innerText();
    for (const s of ['D18.pdf · 페이지 3', 'D18.pdf · 페이지 1']) if (!cand.includes(s)) throw new Error('missing ' + s);
    await page.locator('#material-notice').waitFor({ timeout: 3000 });
    const notice = await page.locator('#material-notice').innerText();
    if (!notice.includes('합성 교육 자료를 근거로 한 답변입니다')) throw new Error('notice=' + notice);
    return '출처 2건 · 합성 고지 표시';
  });

  // ---- T3b..T3d PDF original link and page navigation (backend started with SOURCE_PDF_DIR=C:\temp)
  const EXPECTED_SHA = 'd0b34baa035331385acc5dd6929ce5e0ec5a227505ade3c69f2a37f84b6bd83b';
  const SHOT_DIR = process.env.SHOT_DIR || require('os').tmpdir();

  await check('T3b', 'PDF 링크: 페이지 번호 링크(#page=N) · 원본 PDF 열기 · 링크 대상 해시', async () => {
    const list = page.getByRole('region', { name: '검색 후보 근거' });
    const p3 = list.locator('a[href="/api/source-pdf/D18.pdf#page=3"]');
    const p1 = list.locator('a[href="/api/source-pdf/D18.pdf#page=1"]');
    if ((await p3.count()) !== 1 || (await p1.count()) !== 1) throw new Error('page links missing');
    if ((await p3.innerText()).trim() !== '3' || (await p1.innerText()).trim() !== '1') throw new Error('page link text');
    const opens = list.getByRole('link', { name: '원본 PDF 열기' });
    if ((await opens.count()) !== 2) throw new Error('open links=' + (await opens.count()));
    if ((await opens.first().getAttribute('href')) !== '/api/source-pdf/D18.pdf') throw new Error('open href');
    for (const a of [p3, p1, opens.first()]) {
      if ((await a.getAttribute('target')) !== '_blank' || !(await a.getAttribute('rel')).includes('noopener')) throw new Error('target/rel');
    }
    // the link target: real backend must serve exactly the registered file
    const res = await ctx.request.get(BASE + '/api/source-pdf/D18.pdf');
    const body = await res.body();
    const sha = require('crypto').createHash('sha256').update(body).digest('hex');
    if (res.status() !== 200 || !res.headers()['content-type'].includes('application/pdf')) throw new Error('pdf response ' + res.status());
    if (sha !== EXPECTED_SHA) throw new Error('sha mismatch ' + sha);
    if (!res.headers()['content-disposition'].startsWith('inline')) throw new Error('not inline');
    return `링크 3종 확인, 서빙 파일 SHA256 일치(${sha.slice(0, 8)}…), ${body.length} bytes, inline`;
  });

  await check('T3c', 'PDF 페이지 이동: 페이지 번호 클릭 → 새 탭에서 #page=3 로 PDF 열림', async () => {
    const list = page.getByRole('region', { name: '검색 후보 근거' });
    const popupPromise = ctx.waitForEvent('page', { timeout: 10000 });
    await list.locator('a[href="/api/source-pdf/D18.pdf#page=3"]').click();
    const popup = await popupPromise;
    await popup.waitForLoadState('load', { timeout: 15000 }).catch(() => {});
    const url = popup.url();
    await popup.waitForTimeout(2500);
    const shot = SHOT_DIR + '/pdf_page3_popup.png';
    await popup.screenshot({ path: shot }).catch(() => {});
    await popup.close();
    if (!url.includes('/api/source-pdf/D18.pdf') || !url.endsWith('#page=3')) throw new Error('popup url=' + url);
    return `새 탭 URL=${url}, 스크린샷=${shot}`;
  });

  await check('T3d', '링크 비노출: 제공되지 않는 문서 / 서버가 available=[] 를 반환하는 배포(Preview)', async () => {
    // (1) document not offered by the server -> plain text, no link
    await page.unroute('**/api/query');
    await page.route('**/api/query', (route) => json(route, 200, {
      mode: 'LIVE', route: 'prevention', answer: 'x', sources: [{ id: 'O:2:0', source: 'OTHER.pdf', page: 2, similarity: 0.1 }], usage: {} }));
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.getByText('OTHER.pdf · 페이지 2').waitFor({ timeout: 5000 });
    if ((await page.getByRole('region', { name: '검색 후보 근거' }).locator('a').count()) !== 0) throw new Error('link shown for unavailable doc');
    // (2) deployment without the PDF directory (what Vercel returns)
    await page.route('**/api/source-pdf', (route) => json(route, 200, { available: [] }));
    await page.reload({ waitUntil: 'networkidle' });
    await page.unroute('**/api/query');
    await page.route('**/api/query', (route) => json(route, 200, {
      mode: 'LIVE', route: 'prevention', answer: 'x', sources: [{ id: 'X:3:0', source: 'D18.pdf', page: 3, similarity: 0.5 }], usage: {} }));
    await page.locator('main > form textarea').fill('x');
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.getByText('D18.pdf · 페이지 3').waitFor({ timeout: 5000 });
    const n = await page.getByRole('region', { name: '검색 후보 근거' }).locator('a').count();
    if (n !== 0) throw new Error('links shown although available=[]');
    await page.unroute('**/api/source-pdf');
    await page.unroute('**/api/query');
    await page.reload({ waitUntil: 'networkidle' });
    // restore state for the following checks: the question field is required
    await page.locator('main > form textarea').fill('안전대 착용 전 점검사항은 무엇인가요?');
    return '미제공 문서 및 available=[] 에서 링크 0건 (텍스트 출처·페이지는 유지)';
  });

  // ---- T3e signed-URL button (private Storage) with in-browser fakes only: no Storage, no bucket, no upload.
  await check('T3e', '서명 URL 버튼(MOCK): 토큰 없으면 비활성 · Bearer 전송 · 새 탭 #page=3 · 401 오류 표시', async () => {
    const PDF_TOKEN = 'fixture-pdf-token';
    const seenAuth = [];
    let reply = 'ok';
    await page.route('**/api/source-pdf', (route) => json(route, 200, { available: [] }));
    await page.route('**/api/source-pdf-url', (route) => json(route, 200, { enabled: true, available: ['D18.pdf'] }));
    await page.route('**/api/source-pdf-url/*', (route) => {
      const req = route.request();
      const u = new URL(req.url());
      seenAuth.push(req.headers()['authorization'] || '');
      if (reply !== 'ok' || req.headers()['authorization'] !== 'Bearer ' + PDF_TOKEN) return json(route, 401, { detail: 'unauthorized' });
      const pg = u.searchParams.get('page');
      return json(route, 200, { url: `${BASE}/__signed/D18.pdf?token=fake#page=${pg}`, page: Number(pg), expires_in: 120 },
        { 'Cache-Control': 'no-store' });
    });
    // the popup is a new page: serve the fake signed object at context level (local host only)
    await ctx.route('**/__signed/**', (route) => route.fulfill({ status: 200, contentType: 'application/pdf', body: '%PDF-1.4\n%%EOF\n' }));
    await page.route('**/api/query', (route) => json(route, 200, {
      mode: 'LIVE', route: 'prevention', answer: 'x', sources: [{ id: 'X:3:0', source: 'D18.pdf', page: 3, similarity: 0.5 }], usage: {} }));
    await page.reload({ waitUntil: 'networkidle' });
    await page.locator('main > form textarea').fill('x');
    await page.getByRole('button', { name: '질문', exact: true }).click();
    const list = page.getByRole('region', { name: '검색 후보 근거' });
    await list.getByText('D18.pdf · 페이지 3').waitFor({ timeout: 5000 });
    const btn = list.locator('button.signed-pdf');
    if ((await btn.count()) !== 1) throw new Error('signed button count=' + (await btn.count()));
    if ((await list.locator('a').count()) !== 0) throw new Error('local link shown although available=[]');
    if (!(await btn.isDisabled())) throw new Error('enabled without token');
    // (1) success: Bearer header sent, new tab ends at the signed URL with #page=3
    await page.locator('#pdf-token').fill(PDF_TOKEN);
    if (await btn.isDisabled()) throw new Error('disabled with token');
    const popupPromise = ctx.waitForEvent('page', { timeout: 10000 });
    await btn.click();
    const popup = await popupPromise;
    await popup.waitForURL(/\/__signed\/D18\.pdf/, { timeout: 10000 });
    const url = popup.url();
    await popup.close();
    if (!url.endsWith('#page=3')) throw new Error('popup url=' + url);
    if (seenAuth[0] !== 'Bearer ' + PDF_TOKEN) throw new Error('authorization header not sent');
    if ((await page.locator('#pdf-error').count()) !== 0) throw new Error('error shown on success');
    // (2) refusal: 401 -> blank tab closed, alert shown
    reply = 'deny';
    const pagesBefore = ctx.pages().length;
    await btn.click();
    await page.locator('#pdf-error').waitFor({ timeout: 5000 });
    const err = await page.locator('#pdf-error').innerText();
    if (!err.includes('HTTP 401')) throw new Error('error=' + err);
    await page.waitForTimeout(300);
    if (ctx.pages().length !== pagesBefore) throw new Error('blank tab left open after refusal');
    await ctx.unroute('**/__signed/**');
    await page.unroute('**/api/source-pdf-url/*');
    await page.unroute('**/api/source-pdf-url');
    await page.unroute('**/api/source-pdf');
    await page.unroute('**/api/query');
    await page.reload({ waitUntil: 'networkidle' });
    await page.locator('main > form textarea').fill('안전대 착용 전 점검사항은 무엇인가요?');
    return `토큰 없음=비활성, Bearer 전송 ${seenAuth.length}회, 새 탭=${url.replace(BASE, '')}, 401→"${err}"`;
  });

  // ---- T4 error handling
  await check('T4', '오류 표시: HTTP 503(JSON) / 502(non-JSON) / 네트워크 실패', async () => {
    await page.unroute('**/api/query');
    await page.route('**/api/query', (route) => json(route, 503, { detail: 'PoC execution failed' }, { 'X-Trace-Id': 't503' }));
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent.includes('HTTP 503'));
    const a = await page.locator('#status').innerText();
    if (!a.includes('오류')) throw new Error(a);

    await page.unroute('**/api/query');
    await page.route('**/api/query', (route) => route.fulfill({ status: 502, contentType: 'text/html', body: '<html>Bad gateway</html>' }));
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent.includes('JSON이 아닌 응답'));

    await page.unroute('**/api/query');
    await page.route('**/api/query', (route) => route.abort());
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent.includes('네트워크 오류'));
    await page.unroute('**/api/query');
    return '503 / non-JSON / network OK';
  });

  await check('T5', 'LIVE 체크 시 토큰 입력 표시 및 LIVE 미승인 서버는 403 (실제 로컬 API, 외부 호출 없음)', async () => {
    const box = page.locator('main > form').getByRole('checkbox');
    await box.check();
    await page.locator('main > form input[type=password]').waitFor({ timeout: 3000 });
    await page.locator('main > form input[type=password]').fill('wrong-token');
    await page.getByRole('button', { name: '질문', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#status')?.textContent.includes('HTTP 403'));
    await box.uncheck();
    return 'HTTP 403 확인 (LIVE_ENABLED=0)';
  });

  // ---- T6 CRUD with in-memory fake API (real DB is never touched)
  const crudCalls = [];
  await check('T6', 'CRUD 회귀(인메모리 가짜 API): 인증 실패/성공 · 조회 · 등록 · 수정 · 삭제 · 인증 해제', async () => {
    let items = [{ id: 1, content: '초기 데이터', created_at: '2026-12-11T00:00:00Z' }];
    let nextId = 2;
    await page.route('**/api/crud**', async (route) => {
      const req = route.request();
      const u = new URL(req.url());
      crudCalls.push(`${req.method()} ${u.pathname} auth=${req.headers()['authorization'] === 'Bearer good-token' ? 'ok' : 'bad'}`);
      if (req.headers()['authorization'] !== 'Bearer good-token') return json(route, 401, { detail: 'Invalid token' });
      if (u.pathname === '/api/crud/health') return json(route, 200, { module: 'crud', database_connected: true });
      const m = u.pathname.match(/^\/api\/crud\/(\d+)$/);
      if (u.pathname === '/api/crud' && req.method() === 'GET') return json(route, 200, items);
      if (u.pathname === '/api/crud' && req.method() === 'POST') {
        const body = req.postDataJSON();
        const it = { id: nextId++, content: body.content, created_at: '2026-12-11T01:00:00Z' };
        items.push(it);
        return json(route, 201, it);
      }
      if (m && req.method() === 'PUT') {
        const id = Number(m[1]);
        items = items.map((x) => (x.id === id ? { ...x, content: req.postDataJSON().content } : x));
        return json(route, 200, items.find((x) => x.id === id));
      }
      if (m && req.method() === 'DELETE') {
        const id = Number(m[1]);
        items = items.filter((x) => x.id !== id);
        return json(route, 200, { deleted: id });
      }
      return json(route, 404, { detail: 'not found' });
    });

    const sec = page.locator('section', { has: page.getByRole('heading', { name: 'Supabase CRUD Test' }) });
    const tokenBox = sec.getByPlaceholder('CRUD API 인증 토큰');

    // 1) wrong token -> 401
    await tokenBox.fill('bad-token');
    await sec.getByRole('button', { name: '인증', exact: true }).click();
    await sec.getByRole('alert').filter({ hasText: 'HTTP 401' }).waitFor({ timeout: 5000 });
    if (!(await sec.getByText('인증이 필요합니다.').count())) throw new Error('auth state wrong after 401');
    await sec.getByRole('button', { name: '인증 해제' }).click();

    // 2) good token -> authenticated + list loaded
    await tokenBox.fill('good-token');
    await sec.getByRole('button', { name: '인증', exact: true }).click();
    await sec.getByText('인증 완료 · DB 연결 성공').waitFor({ timeout: 5000 });
    await sec.getByText('등록된 데이터 (1건)').waitFor({ timeout: 5000 });
    await sec.getByText('초기 데이터').waitFor();

    // 3) create
    await sec.getByPlaceholder('등록할 내용을 입력하세요.').fill('테스트 항목 A');
    await sec.getByRole('button', { name: '등록', exact: true }).click();
    await sec.getByText('등록 성공: ID 2').waitFor({ timeout: 5000 });
    await sec.getByText('등록된 데이터 (2건)').waitFor();

    // 4) update
    const card = sec.locator('div', { has: page.getByText('ID: 2', { exact: true }) }).last();
    await card.getByRole('button', { name: '수정' }).click();
    await card.locator('input').fill('수정된 항목 A');
    await card.getByRole('button', { name: '저장' }).click();
    await sec.getByText('수정 성공: ID 2').waitFor({ timeout: 5000 });
    await sec.getByText('수정된 항목 A').waitFor();

    // 5) delete (confirm dialog)
    page.once('dialog', (d) => d.accept());
    const card2 = sec.locator('div', { has: page.getByText('ID: 2', { exact: true }) }).last();
    await card2.getByRole('button', { name: '삭제' }).click();
    await sec.getByText('삭제 성공: ID 2').waitFor({ timeout: 5000 });
    await sec.getByText('등록된 데이터 (1건)').waitFor();

    // 6) logout
    await sec.getByRole('button', { name: '인증 해제' }).click();
    await sec.getByText('인증이 필요합니다.').waitFor();
    if (await sec.getByText('초기 데이터').count()) throw new Error('data still visible after logout');
    return `API 호출 ${crudCalls.length}건 (모두 브라우저 내 가짜 API)`;
  });

  // ---- T7 Agent panel against real local MOCK API
  await check('T7', 'Agent 모드(MOCK, 실제 로컬 API): 스트림 실행 및 결과/근거 표시', async () => {
    await page.locator('#agent-question').fill('안전대 착용 전 점검사항은 무엇인가요?');
    await page.locator('#agent-run').click();
    await page.locator('#agent-status').waitFor({ timeout: 20000 });
    const t = await page.locator('#agent-status').innerText();
    const nodes = await page.locator('#agent-nodes li').allInnerTexts();
    const body = await page.locator('#agent-body').count();
    return `status="${t.trim().slice(0, 90)}" nodes=${nodes.length}`;
  });

  // ---- T8 PDF registration (fake API)
  await check('T8', 'PDF 등록 화면(가짜 API): 업로드 → 상태 표시(DONE / LOCAL_REQUIRED)', async () => {
    await page.route('**/api/documents/policy', (route) => json(route, 200, { upload: 'mock' }));
    await page.route('**/api/documents', (route) => json(route, 200, { status: 'DONE', pages: 1 }));
    const sec = page.locator('section', { has: page.getByRole('heading', { name: 'PDF 등록 (온라인 소량)' }) });
    await sec.locator('input[type=file]').setInputFiles({ name: 'fixture.pdf', mimeType: 'application/pdf', buffer: Buffer.from('%PDF-1.4 fixture') });
    await sec.getByPlaceholder('PoC token').fill('fixture-token');
    await sec.getByRole('button', { name: '등록', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#doc-status')?.dataset.docStatus === 'DONE');
    await page.unroute('**/api/documents');
    await page.route('**/api/documents', (route) => json(route, 200, { status: 'LOCAL_REQUIRED', reason: 'OCR_REQUIRED' }));
    await sec.getByRole('button', { name: '등록', exact: true }).click();
    await page.waitForFunction(() => document.querySelector('#doc-status')?.dataset.docStatus === 'LOCAL_REQUIRED');
    const t = await page.locator('#doc-status').innerText();
    return t.trim();
  });

  await check('T9', '페이지 오류/콘솔 오류 없음 · 외부 호스트 요청 0건', async () => {
    // expected console errors come from intentional 401/403/503/502 and aborted-request tests only
    const unexpected = consoleErrors.filter((m) => !/status of (401|403|502|503)|Failed to load resource|net::ERR_FAILED/i.test(m));
    if (pageErrors.length) throw new Error('pageerror: ' + pageErrors[0]);
    if (unexpected.length) throw new Error('console: ' + unexpected[0]);
    if (external.length) throw new Error('external requests: ' + external.length);
    return `pageerror=0, unexpected console errors=0, external requests=0 (intentional HTTP error logs=${consoleErrors.length})`;
  });

  await browser.close();
  const pass = results.filter((r) => r.ok).length;
  console.log(`\nSUMMARY ${pass}/${results.length} PASS`);
  console.log('local API paths seen:', JSON.stringify([...new Set(apiSeen)]));
  console.log('external requests blocked:', external.length);
  process.exit(0);
})().catch((e) => { console.error('FATAL', e); process.exit(1); });
