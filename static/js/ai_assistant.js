/**
 * UrbanPulse AI — Full AI Assistant Chat Interface (/ai-assistant)
 */
(function () {
  const messagesEl = document.getElementById('chat-messages');
  const formEl = document.getElementById('chat-form');
  const inputEl = document.getElementById('chat-input');
  const sendBtn = document.getElementById('chat-send-btn');
  const loadingEl = document.getElementById('chat-loading');
  const clearBtn = document.getElementById('clear-chat-btn');

  function appendBubble(role, text, metaText) {
    if (!messagesEl) return;
    const div = document.createElement('div');
    div.className = `chat-bubble ${role}`;
    div.textContent = text;
    if (metaText) {
      const meta = document.createElement('div');
      meta.className = 'chat-bubble-meta';
      meta.textContent = metaText;
      div.appendChild(meta);
    }
    messagesEl.appendChild(div);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function loadHistory() {
    fetch('/api/chat/history', { credentials: 'same-origin' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (!data || !data.messages || !data.messages.length) return;
        data.messages.forEach((m) => {
          appendBubble(m.role, m.message, `${m.data_source || 'UrbanPulse AI'} • ${m.created_at}`);
        });
      })
      .catch(() => {});
  }

  function sendQuestion(text) {
    const question = (text || '').trim();
    if (!question) return;

    appendBubble('user', question, 'You');
    inputEl.value = '';
    loadingEl.style.display = 'block';
    sendBtn.disabled = true;

    fetch('/api/assistant', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      body: JSON.stringify({ question }),
    })
      .then((res) => {
        if (res.status === 401) {
          window.location.href = '/login';
          return null;
        }
        return res.json();
      })
      .then((data) => {
        if (data && data.reply) {
          appendBubble('assistant', data.reply, `${data.source || 'UrbanPulse AI'} • ${data.timestamp || ''}`);
        }
      })
      .catch(() => {
        appendBubble('assistant', 'Unable to reach UrbanPulse AI right now.', 'Error');
      })
      .finally(() => {
        loadingEl.style.display = 'none';
        sendBtn.disabled = false;
      });
  }

  formEl?.addEventListener('submit', (e) => {
    e.preventDefault();
    sendQuestion(inputEl.value);
  });

  document.querySelectorAll('.suggested-btn').forEach((btn) => {
    btn.addEventListener('click', () => sendQuestion(btn.textContent));
  });

  clearBtn?.addEventListener('click', () => {
    fetch('/api/chat/clear', { method: 'POST', credentials: 'same-origin' })
      .then(() => {
        messagesEl.innerHTML =
          '<div class="chat-bubble assistant">Conversation cleared. Ask me anything about Nagpur!<div class="chat-bubble-meta">UrbanPulse AI</div></div>';
      })
      .catch(() => {});
  });

  loadHistory();
})();
