/**
 * ORVAN AI Customer Support Employee Platform - Embeddable Chat Widget
 * High performance, zero-dependency embeddable script (<35KB gzipped)
 * 
 * Embed syntax:
 * <script 
 *   src="https://your-domain.com/widget.js" 
 *   data-tenant-id="ten_xxxx" 
 *   data-employee-id="emp_xxxx"
 *   data-api-base="http://localhost:8000"
 *   async>
 * </script>
 */

(function () {
  'use strict';

  // Find script element to extract config
  const scriptTag = document.currentScript || document.querySelector('script[data-tenant-id]');
  if (!scriptTag) {
    console.warn('[ORVAN Widget] Configuration missing: data-tenant-id script tag required.');
    return;
  }

  const config = {
    tenantId: scriptTag.getAttribute('data-tenant-id') || '',
    employeeId: scriptTag.getAttribute('data-employee-id') || '',
    apiBase: (scriptTag.getAttribute('data-api-base') || 'http://localhost:8000').replace(/\/+$/, ''),
    primaryColor: scriptTag.getAttribute('data-primary-color') || '#4F46E5',
    title: scriptTag.getAttribute('data-title') || 'Support Specialist'
  };

  if (!config.tenantId) {
    console.warn('[ORVAN Widget] Missing required data-tenant-id attribute.');
    return;
  }

  // Create isolated container
  const container = document.createElement('div');
  container.id = 'orvan-chat-widget-root';
  document.body.appendChild(container);

  // Inject styles
  const style = document.createElement('style');
  style.textContent = `
    #orvan-chat-widget-root {
      position: fixed;
      bottom: 24px;
      right: 24px;
      z-index: 999999;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }
    .orvan-launcher-btn {
      width: 58px;
      height: 58px;
      border-radius: 50%;
      background: ${config.primaryColor};
      color: #ffffff;
      border: none;
      box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      transition: transform 0.2s cubic-bezier(0.34, 1.56, 0.64, 1);
    }
    .orvan-launcher-btn:hover {
      transform: scale(1.08);
    }
    .orvan-chat-panel {
      display: none;
      position: absolute;
      bottom: 74px;
      right: 0;
      width: 380px;
      height: 540px;
      background: #0f172a;
      border: 1px solid #334155;
      border-top: 3px solid ${config.primaryColor};
      border-radius: 16px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.4);
      flex-direction: column;
      overflow: hidden;
    }
    .orvan-chat-panel.open {
      display: flex;
    }
    .orvan-chat-header {
      padding: 16px;
      background: #1e293b;
      border-bottom: 1px solid #334155;
      color: #f8fafc;
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .orvan-chat-title {
      font-size: 15px;
      font-weight: 600;
    }
    .orvan-chat-badge {
      font-size: 11px;
      background: rgba(79, 70, 229, 0.2);
      color: #818cf8;
      padding: 2px 8px;
      border-radius: 12px;
      border: 1px solid rgba(129, 140, 248, 0.3);
    }
    .orvan-chat-body {
      flex: 1;
      padding: 16px;
      overflow-y: auto;
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .orvan-msg {
      max-width: 80%;
      padding: 10px 14px;
      border-radius: 12px;
      font-size: 13.5px;
      line-height: 1.45;
    }
    .orvan-msg-ai {
      background: #1e293b;
      color: #f1f5f9;
      align-self: flex-start;
      border: 1px solid #334155;
    }
    .orvan-msg-user {
      background: ${config.primaryColor};
      color: #ffffff;
      align-self: flex-end;
    }
    .orvan-chat-footer {
      padding: 12px;
      background: #1e293b;
      border-top: 1px solid #334155;
      display: flex;
      gap: 8px;
    }
    .orvan-chat-input {
      flex: 1;
      background: #0f172a;
      border: 1px solid #334155;
      color: #f8fafc;
      padding: 8px 12px;
      border-radius: 8px;
      font-size: 13px;
      outline: none;
    }
    .orvan-chat-input:focus {
      border-color: ${config.primaryColor};
    }
    .orvan-chat-send {
      background: ${config.primaryColor};
      color: white;
      border: none;
      padding: 8px 14px;
      border-radius: 8px;
      cursor: pointer;
      font-size: 13px;
      font-weight: 500;
    }
  `;
  document.head.appendChild(style);

  // Inject HTML markup
  container.innerHTML = `
    <div class="orvan-chat-panel" id="orvan-panel">
      <div class="orvan-chat-header">
        <div>
          <div class="orvan-chat-title">${config.title}</div>
          <span class="orvan-chat-badge">Verified Grounded AI</span>
        </div>
        <button id="orvan-close-btn" style="background:none;border:none;color:#94a3b8;cursor:pointer;font-size:18px;">&times;</button>
      </div>
      <div class="orvan-chat-body" id="orvan-messages">
        <div class="orvan-msg orvan-msg-ai">
          Hello! How can I assist you today?
        </div>
      </div>
      <form class="orvan-chat-footer" id="orvan-form">
        <input type="text" class="orvan-chat-input" id="orvan-input" placeholder="Type your inquiry..." autocomplete="off" />
        <button type="submit" class="orvan-chat-send">Send</button>
      </form>
    </div>
    <button class="orvan-launcher-btn" id="orvan-launcher" aria-label="Open chat">
      <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
      </svg>
    </button>
  `;

  const launcher = document.getElementById('orvan-launcher');
  const panel = document.getElementById('orvan-panel');
  const closeBtn = document.getElementById('orvan-close-btn');
  const form = document.getElementById('orvan-form');
  const input = document.getElementById('orvan-input');
  const messages = document.getElementById('orvan-messages');

  let isOpen = false;

  function toggleChat() {
    isOpen = !isOpen;
    panel.classList.toggle('open', isOpen);
    if (isOpen) input.focus();
  }

  launcher.addEventListener('click', toggleChat);
  closeBtn.addEventListener('click', toggleChat);

  let conversationId = null;

  form.addEventListener('submit', async function (e) {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;

    // Append customer message
    const userMsg = document.createElement('div');
    userMsg.className = 'orvan-msg orvan-msg-user';
    userMsg.textContent = text;
    messages.appendChild(userMsg);
    input.value = '';
    messages.scrollTop = messages.scrollHeight;

    // AI placeholder
    const aiMsg = document.createElement('div');
    aiMsg.className = 'orvan-msg orvan-msg-ai';
    aiMsg.textContent = 'Thinking...';
    messages.appendChild(aiMsg);
    messages.scrollTop = messages.scrollHeight;

    try {
      const resp = await fetch(`${config.apiBase}/api/v1/chat/message`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Tenant-ID': config.tenantId
        },
        body: JSON.stringify({
          message: text,
          conversation_id: conversationId,
          customer_identifier: 'widget_visitor'
        })
      });

      if (!resp.ok) {
        throw new Error(`HTTP ${resp.status}`);
      }

      const data = await resp.json();
      conversationId = data.conversation_id;
      aiMsg.textContent = data.reply_text;

      if (data.escalated) {
        const note = document.createElement('div');
        note.style.fontSize = '11px';
        note.style.color = '#f59e0b';
        note.style.marginTop = '4px';
        note.textContent = '⚠️ Transferred to human support queue.';
        aiMsg.appendChild(note);
      }
    } catch (err) {
      aiMsg.textContent = 'Unable to reach support servers. Please try again.';
      aiMsg.style.borderColor = '#ef4444';
    } finally {
      messages.scrollTop = messages.scrollHeight;
    }
  });

  console.log('[ORVAN Widget] Initialized successfully for tenant:', config.tenantId);

  // Dynamic Theme & Branding Hydration
  function getContrastColor(hexColor) {
    if (!hexColor || !hexColor.startsWith('#') || hexColor.length !== 7) return '#ffffff';
    const r = parseInt(hexColor.substring(1, 3), 16);
    const g = parseInt(hexColor.substring(3, 5), 16);
    const b = parseInt(hexColor.substring(5, 7), 16);
    const yiq = (r * 299 + g * 587 + b * 114) / 1000;
    return yiq >= 150 ? '#0f172a' : '#ffffff';
  }

  function applyTheme(color, title, role, greeting) {
    if (color) {
      config.primaryColor = color;
      const contrast = getContrastColor(color);
      launcher.style.background = color;
      launcher.style.color = contrast;
      const svg = launcher.querySelector('svg');
      if (svg) svg.style.stroke = contrast;

      const themeStyle = document.getElementById('orvan-dynamic-theme') || document.createElement('style');
      themeStyle.id = 'orvan-dynamic-theme';
      themeStyle.textContent = `
        .orvan-launcher-btn { background: ${color} !important; color: ${contrast} !important; }
        .orvan-msg-user { background: ${color} !important; color: ${contrast} !important; }
        .orvan-chat-send { background: ${color} !important; color: ${contrast} !important; }
        .orvan-chat-input:focus { border-color: ${color} !important; }
        .orvan-chat-panel { border-top: 3px solid ${color} !important; }
      `;
      document.head.appendChild(themeStyle);
    }
    if (title) {
      const titleEl = document.querySelector('.orvan-chat-title');
      if (titleEl) titleEl.textContent = title;
    }
    if (greeting) {
      const firstMsg = document.querySelector('.orvan-msg-ai');
      if (firstMsg && !conversationId) {
        firstMsg.textContent = greeting;
      }
    }
  }

  // Fetch live AI Employee persona & color customization from backend
  fetch(`${config.apiBase}/api/v1/chat/config?tenant_id=${config.tenantId}`)
    .then(function (res) { return res.json(); })
    .then(function (data) {
      if (data && data.widget_color_hex) {
        applyTheme(data.widget_color_hex, data.name, data.role_title, data.greeting_message);
      }
    })
    .catch(function (err) {
      console.warn('[ORVAN Widget] Using default styling:', err);
    });
})();
