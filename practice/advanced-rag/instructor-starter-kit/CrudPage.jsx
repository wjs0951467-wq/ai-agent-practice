import React, { useState } from 'react';

export default function CrudPage() {
  const [token, setToken] = useState('');
  const [authenticated, setAuthenticated] = useState(false);
  const [items, setItems] = useState([]);
  const [content, setContent] = useState('');
  const [editingId, setEditingId] = useState(null);
  const [editContent, setEditContent] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [loaded, setLoaded] = useState(false);

  // 공통 API 요청 및 인증 토큰 전달
  async function request(
    method = 'GET',
    id = null,
    data = null,
    health = false
  ) {
    const url = health
      ? '/api/crud/health'
      : id === null
        ? '/api/crud'
        : `/api/crud/${id}`;

    const response = await fetch(url, {
      method,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      ...(data !== null
        ? { body: JSON.stringify(data) }
        : {})
    });

    const result = await response.json();

    if (!response.ok) {
      if (response.status === 401) {
        setAuthenticated(false);
        setItems([]);
        setLoaded(false);
      }

      throw new Error(
        `HTTP ${response.status}: ${
          typeof result.detail === 'string'
            ? result.detail
            : JSON.stringify(result.detail)
        }`
      );
    }

    return result;
  }

  // 공통 실행 및 오류 처리
  async function run(action) {
    setBusy(true);
    setError('');
    setMessage('');

    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  // 인증 및 실제 DB 연결 확인
  async function authenticate(e) {
    e.preventDefault();

    await run(async () => {
      const result = await request(
        'GET', null, null, true
      );

      if (!result.database_connected) {
        throw new Error('DB 연결에 실패했습니다.');
      }

      setAuthenticated(true);
      setMessage('인증 및 DB 연결 성공');
      await loadItems();
    });
  }

  // 인증 해제
  function logout() {
    setToken('');
    setAuthenticated(false);
    setItems([]);
    setContent('');
    setEditingId(null);
    setEditContent('');
    setLoaded(false);
    setMessage('');
    setError('');
  }

  // READ: 데이터 조회
  async function loadItems() {
    const result = await request();
    setItems(result);
    setLoaded(true);
  }

  // CREATE: 데이터 등록
  async function createItem(e) {
    e.preventDefault();

    if (!content.trim()) return;

    await run(async () => {
      const result = await request(
        'POST',
        null,
        { content: content.trim() }
      );

      setContent('');
      setMessage(`등록 성공: ID ${result.id}`);
      await loadItems();
    });
  }

  // UPDATE: 데이터 수정
  async function updateItem(id) {
    if (!editContent.trim()) return;

    await run(async () => {
      await request(
        'PUT',
        id,
        { content: editContent.trim() }
      );

      setEditingId(null);
      setEditContent('');
      setMessage(`수정 성공: ID ${id}`);
      await loadItems();
    });
  }

  // DELETE: 데이터 삭제
  async function deleteItem(id) {
    if (!window.confirm('데이터를 삭제하시겠습니까?')) {
      return;
    }

    await run(async () => {
      await request('DELETE', id);

      if (editingId === id) {
        setEditingId(null);
        setEditContent('');
      }

      setMessage(`삭제 성공: ID ${id}`);
      await loadItems();
    });
  }

  return (
    <section
      style={{
        marginTop: 32,
        borderTop: '1px solid #ddd',
        paddingTop: 24
      }}
    >
      <h2>Supabase CRUD Test</h2>

      <p>개인 Schema 기반 데이터베이스 통합 연동 테스트</p>

      <p style={{ fontSize: 13, color: '#666' }}>
        교육용 테스트 데이터만 입력하세요.
      </p>

      {/* 인증 토큰 입력 */}
      <form
        onSubmit={authenticate}
        style={{ display: 'flex', gap: 8 }}
      >
        <input
          type="password"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          placeholder="CRUD API 인증 토큰"
          autoComplete="off"
          required
          disabled={busy || authenticated}
          style={{ flex: 1, padding: 10 }}
        />

        <button
          disabled={busy || authenticated || !token.trim()}
        >
          인증
        </button>

        <button
          type="button"
          onClick={logout}
          disabled={busy}
        >
          인증 해제
        </button>
      </form>

      {/* 인증 상태 */}
      <p style={{
        color: authenticated ? '#15803d' : '#666'
      }}>
        {authenticated
          ? '인증 완료 · DB 연결 성공'
          : '인증이 필요합니다.'}
      </p>

      {/* 성공 메시지 */}
      {message && (
        <p role="status" style={{ color: '#15803d' }}>
          {message}
        </p>
      )}

      {/* 오류 메시지 */}
      {error && (
        <p role="alert" style={{ color: '#dc2626' }}>
          {error}
        </p>
      )}

      {/* 인증된 사용자만 CRUD 화면 표시 */}
      {authenticated && (
        <>
          <form
            onSubmit={createItem}
            style={{ display: 'flex', gap: 8 }}
          >
            <input
              value={content}
              onChange={(e) => setContent(e.target.value)}
              placeholder="등록할 내용을 입력하세요."
              maxLength={1000}
              required
              disabled={busy}
              style={{ flex: 1, padding: 10 }}
            />

            <button disabled={busy || !content.trim()}>
              등록
            </button>
          </form>

          <div style={{ marginTop: 24 }}>
            <button
              disabled={busy}
              onClick={() => run(async () => {
                await loadItems();
                setMessage('데이터 조회 성공');
              })}
            >
              {busy ? '처리 중...' : '목록 조회 / 새로고침'}
            </button>
          </div>

          <h3>등록된 데이터 ({items.length}건)</h3>

          {!loaded && <p>목록을 조회해 주세요.</p>}

          {loaded && items.length === 0 && (
            <p>등록된 데이터가 없습니다.</p>
          )}

          {items.map((item) => (
            <div
              key={item.id}
              style={{
                border: '1px solid #ddd',
                borderRadius: 8,
                padding: 16,
                marginBottom: 12
              }}
            >
              <strong>ID: {item.id}</strong>

              {editingId === item.id ? (
                <div style={{ marginTop: 12 }}>
                  <input
                    value={editContent}
                    onChange={(e) =>
                      setEditContent(e.target.value)
                    }
                    maxLength={1000}
                    disabled={busy}
                    style={{ width: '100%', padding: 8 }}
                  />

                  <div style={{ marginTop: 8 }}>
                    <button
                      disabled={busy || !editContent.trim()}
                      onClick={() => updateItem(item.id)}
                    >
                      저장
                    </button>{' '}

                    <button
                      disabled={busy}
                      onClick={() => setEditingId(null)}
                    >
                      취소
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <p style={{ overflowWrap: 'anywhere' }}>
                    {item.content}
                  </p>

                  <button
                    disabled={busy}
                    onClick={() => {
                      setEditingId(item.id);
                      setEditContent(item.content);
                    }}
                  >
                    수정
                  </button>{' '}

                  <button
                    disabled={busy}
                    onClick={() => deleteItem(item.id)}
                    style={{ color: '#dc2626' }}
                  >
                    삭제
                  </button>
                </>
              )}

              <p style={{ fontSize: 12, color: '#666' }}>
                생성 시간: {item.created_at}
              </p>
            </div>
          ))}
        </>
      )}
    </section>
  );
}