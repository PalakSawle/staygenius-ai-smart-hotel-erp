/**
 * StayGenius AI - Floating Hotel AI Concierge Chatbot Widget
 * Connects live to Flask + Scikit-Learn TF-IDF + MySQL (`faq_knowledge_base`, `rooms`, `chatbot_logs`):
 *  - POST /chatbot
 */

(function () {
  if (window.__stayGeniusChatbotInitialized) return;
  window.__stayGeniusChatbotInitialized = true;

  const SESSION_ID = 'sg-' + Math.random().toString(36).slice(2, 10);

  const QUICK_CHIPS = [
    'What is the Wi-Fi password?',
    'Restaurant & breakfast timings',
    'Check-out rules',
    'Room service menu',
    'Available rooms & prices'
  ];

  function injectChatbotStyles() {
    if (document.getElementById('sg-chatbot-styles')) return;
    const style = document.createElement('style');
    style.id = 'sg-chatbot-styles';
    style.textContent = `
      .sg-chat-launcher {
        position: fixed;
        bottom: 20px;
        right: 20px;
        z-index: 1030;
        width: 56px;
        height: 56px;
        border-radius: 50%;
        border: 2px solid #D6A85F;
        background: linear-gradient(135deg, #142D4E 0%, #1E3F6E 100%);
        color: #FFFFFF;
        box-shadow: 0 10px 28px rgba(20, 45, 78, 0.35);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.45rem;
        cursor: pointer;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
      }
      .sg-chat-launcher:hover {
        transform: translateY(-3px) scale(1.04);
        box-shadow: 0 14px 34px rgba(20, 45, 78, 0.45);
      }
      .sg-chat-launcher .sg-pulse-dot {
        position: absolute;
        top: 2px;
        right: 2px;
        width: 13px;
        height: 13px;
        border-radius: 50%;
        background: #10B981;
        border: 2px solid #FFFFFF;
      }
      .sg-chat-window {
        position: fixed;
        bottom: 84px;
        right: 20px;
        z-index: 1050;
        width: 375px;
        max-width: calc(100vw - 28px);
        height: 510px;
        max-height: calc(100vh - 120px);
        background: #FFFFFF;
        border-radius: 18px;
        box-shadow: 0 22px 55px rgba(15, 23, 42, 0.28);
        border: 1px solid rgba(20, 45, 78, 0.12);
        display: none;
        flex-direction: column;
        overflow: hidden;
        font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
      }
      .sg-chat-window.open {
        display: flex;
        animation: sgChatPop 0.22s ease-out;
      }
      @keyframes sgChatPop {
        from { opacity: 0; transform: translateY(14px) scale(0.97); }
        to { opacity: 1; transform: translateY(0) scale(1); }
      }
      .sg-chat-header {
        background: linear-gradient(135deg, #142D4E 0%, #1B3B66 100%);
        color: #FFFFFF;
        padding: 14px 16px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        border-bottom: 2px solid #D6A85F;
      }
      .sg-chat-header-left {
        display: flex;
        align-items: center;
        gap: 10px;
      }
      .sg-chat-avatar {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        background: rgba(214, 168, 95, 0.2);
        border: 1.5px solid #D6A85F;
        color: #D6A85F;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.05rem;
      }
      .sg-chat-title {
        font-weight: 700;
        font-size: 0.94rem;
        line-height: 1.2;
      }
      .sg-chat-sub {
        font-size: 0.72rem;
        color: rgba(255, 255, 255, 0.78);
        display: flex;
        align-items: center;
        gap: 5px;
      }
      .sg-chat-sub-dot {
        width: 7px;
        height: 7px;
        border-radius: 50%;
        background: #34D399;
        display: inline-block;
      }
      .sg-chat-close {
        background: rgba(255, 255, 255, 0.12);
        color: #FFFFFF;
        border: none;
        width: 30px;
        height: 30px;
        border-radius: 50%;
        cursor: pointer;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 0.9rem;
      }
      .sg-chat-close:hover { background: rgba(255, 255, 255, 0.24); }
      .sg-chat-messages {
        flex: 1;
        padding: 14px;
        overflow-y: auto;
        background: #F8FAFC;
        display: flex;
        flex-direction: column;
        gap: 10px;
      }
      .sg-msg {
        max-width: 86%;
        padding: 10px 13px;
        border-radius: 14px;
        font-size: 0.83rem;
        line-height: 1.48;
        word-break: break-word;
      }
      .sg-msg.bot {
        align-self: flex-start;
        background: #FFFFFF;
        color: #1E293B;
        border: 1px solid #E2E8F0;
        border-bottom-left-radius: 4px;
        box-shadow: 0 2px 6px rgba(15, 23, 42, 0.04);
      }
      .sg-msg.user {
        align-self: flex-end;
        background: #142D4E;
        color: #FFFFFF;
        border-bottom-right-radius: 4px;
      }
      .sg-msg-meta {
        font-size: 0.67rem;
        margin-top: 4px;
        opacity: 0.72;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 8px;
      }
      .sg-cat-tag {
        background: rgba(214, 168, 95, 0.22);
        color: #9A6B1E;
        padding: 1px 6px;
        border-radius: 4px;
        font-weight: 700;
      }
      .sg-chat-chips {
        display: flex;
        flex-wrap: wrap;
        gap: 6px;
        padding: 8px 12px;
        background: #FFFFFF;
        border-top: 1px solid #E2E8F0;
      }
      .sg-chip-btn {
        background: #F1F5F9;
        color: #142D4E;
        border: 1px solid #CBD5E1;
        border-radius: 999px;
        padding: 4px 10px;
        font-size: 0.72rem;
        font-weight: 600;
        cursor: pointer;
        transition: all 0.18s ease;
      }
      .sg-chip-btn:hover {
        background: #142D4E;
        color: #FFFFFF;
        border-color: #142D4E;
      }
      .sg-chat-input-bar {
        display: flex;
        align-items: center;
        gap: 8px;
        padding: 10px 12px;
        background: #FFFFFF;
        border-top: 1px solid #E2E8F0;
      }
      .sg-chat-input {
        flex: 1;
        border: 1.5px solid #CBD5E1;
        border-radius: 999px;
        padding: 8px 14px;
        font-size: 0.84rem;
        outline: none;
        color: #1E293B;
      }
      .sg-chat-input:focus {
        border-color: #2563EB;
      }
      .sg-chat-send {
        width: 38px;
        height: 38px;
        border-radius: 50%;
        border: none;
        background: #D6A85F;
        color: #142D4E;
        display: flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        font-size: 0.92rem;
        flex-shrink: 0;
        transition: background 0.18s ease;
      }
      .sg-chat-send:hover { background: #C49347; }
      .sg-chat-send:disabled { opacity: 0.55; cursor: not-allowed; }

      @media (max-width: 480px) {
        .sg-chat-launcher {
          bottom: 16px;
          right: 16px;
          width: 52px;
          height: 52px;
          font-size: 1.25rem;
        }
        .sg-chat-window {
          bottom: 78px;
          right: 12px;
          left: 12px;
          width: auto;
          max-width: none;
          height: calc(100vh - 96px);
        }
      }
    `;
    document.head.appendChild(style);
  }

  function escapeHtml(text) {
    const d = document.createElement('div');
    d.textContent = String(text || '');
    return d.innerHTML;
  }

  function buildChatbotUI() {
    injectChatbotStyles();

    // Floating Launcher Button
    const launcher = document.createElement('button');
    launcher.id = 'sg-chat-launcher';
    launcher.className = 'sg-chat-launcher';
    launcher.setAttribute('aria-label', 'Open StayGenius AI Hotel Chatbot');
    launcher.setAttribute('title', 'Chat with StayGenius AI Concierge');
    launcher.innerHTML = `<i class="fa-solid fa-robot"></i><span class="sg-pulse-dot"></span>`;

    // Floating Chat Window
    const chatWin = document.createElement('div');
    chatWin.id = 'sg-chat-window';
    chatWin.className = 'sg-chat-window';
    chatWin.innerHTML = `
      <div class="sg-chat-header">
        <div class="sg-chat-header-left">
          <div class="sg-chat-avatar"><i class="fa-solid fa-wand-magic-sparkles"></i></div>
          <div>
            <div class="sg-chat-title">StayGenius AI Concierge</div>
            <div class="sg-chat-sub"><span class="sg-chat-sub-dot"></span> Online &bull; Live MySQL FAQ &amp; Rates</div>
          </div>
        </div>
        <button type="button" class="sg-chat-close" id="sg-chat-close-btn" aria-label="Close chat">
          <i class="fa-solid fa-xmark"></i>
        </button>
      </div>
      <div class="sg-chat-messages" id="sg-chat-messages">
        <div class="sg-msg bot">
          Hello! Welcome to <strong>StayGenius AI</strong>. Ask me about our <strong>Wi-Fi password</strong>, <strong>restaurant timings</strong>, <strong>check-out rules</strong>, <strong>room service menu</strong>, or <strong>live available rooms &amp; prices</strong>!
          <div class="sg-msg-meta">
            <span class="sg-cat-tag">AI Concierge</span>
            <span>Just now</span>
          </div>
        </div>
      </div>
      <div class="sg-chat-chips" id="sg-chat-chips">
        ${QUICK_CHIPS.map(q => `<button type="button" class="sg-chip-btn">${escapeHtml(q)}</button>`).join('')}
      </div>
      <form class="sg-chat-input-bar" id="sg-chat-form">
        <input type="text" class="sg-chat-input" id="sg-chat-input" placeholder="Ask about Wi-Fi, rooms, dining..." autocomplete="off" required>
        <button type="submit" class="sg-chat-send" id="sg-chat-send-btn" aria-label="Send message">
          <i class="fa-solid fa-paper-plane"></i>
        </button>
      </form>
    `;

    document.body.appendChild(launcher);
    document.body.appendChild(chatWin);

    const messagesEl = document.getElementById('sg-chat-messages');
    const closeBtn = document.getElementById('sg-chat-close-btn');
    const form = document.getElementById('sg-chat-form');
    const input = document.getElementById('sg-chat-input');
    const sendBtn = document.getElementById('sg-chat-send-btn');

    function toggleChat() {
      chatWin.classList.toggle('open');
      if (chatWin.classList.contains('open')) {
        setTimeout(() => input && input.focus(), 120);
      }
    }

    launcher.addEventListener('click', toggleChat);
    closeBtn.addEventListener('click', () => chatWin.classList.remove('open'));

    function appendMessage(text, sender, category, timestamp) {
      const div = document.createElement('div');
      div.className = `sg-msg ${sender}`;
      const timeStr = timestamp || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      if (sender === 'bot') {
        div.innerHTML = `
          ${escapeHtml(text)}
          <div class="sg-msg-meta">
            <span class="sg-cat-tag">${escapeHtml(category || 'Concierge')}</span>
            <span>${escapeHtml(timeStr)}</span>
          </div>
        `;
      } else {
        div.innerHTML = `
          ${escapeHtml(text)}
          <div class="sg-msg-meta"><span></span><span>${escapeHtml(timeStr)}</span></div>
        `;
      }
      messagesEl.appendChild(div);
      messagesEl.scrollTop = messagesEl.scrollHeight;
    }

    async function sendQuery(text) {
      const trimmed = String(text || '').trim();
      if (!trimmed) return;

      appendMessage(trimmed, 'user');
      input.value = '';
      sendBtn.disabled = true;

      // Typing indicator
      const typingDiv = document.createElement('div');
      typingDiv.className = 'sg-msg bot';
      typingDiv.innerHTML = '<i class="fa-solid fa-ellipsis fa-fade"></i> Checking hotel knowledge base...';
      messagesEl.appendChild(typingDiv);
      messagesEl.scrollTop = messagesEl.scrollHeight;

      try {
        const res = await fetch('/chatbot', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ message: trimmed, session_id: SESSION_ID })
        });
        const data = await res.json();
        typingDiv.remove();

        if (!res.ok || data.status !== 'success') {
          appendMessage(data.message || 'Sorry, I could not reach the concierge server.', 'bot', 'System');
        } else {
          appendMessage(data.reply, 'bot', data.category, data.timestamp);
        }
      } catch (err) {
        typingDiv.remove();
        appendMessage('Connection error while contacting StayGenius AI Concierge. Please try again.', 'bot', 'Offline');
      } finally {
        sendBtn.disabled = false;
        input.focus();
      }
    }

    form.addEventListener('submit', (e) => {
      e.preventDefault();
      sendQuery(input.value);
    });

    chatWin.querySelectorAll('.sg-chip-btn').forEach(btn => {
      btn.addEventListener('click', () => sendQuery(btn.textContent));
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', buildChatbotUI);
  } else {
    buildChatbotUI();
  }
})();
