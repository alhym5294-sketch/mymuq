window.MessagingSystem = (function(){
  const STORAGE_KEY = 'messages';
  const MAX_MESSAGES = 1000;
  
  const getMessages = () => {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  };
  
  const saveMessages = (messages) => {
    const limited = messages.slice(-MAX_MESSAGES);
    localStorage.setItem(STORAGE_KEY, JSON.stringify(limited));
  };
  
  const sendMessage = (message) => {
    const messages = getMessages();
    const newMessage = {
      id: Date.now() + Math.random().toString(36).slice(2, 9),
      fromId: message.fromId,
      toId: message.toId,
      fromType: message.fromType || 'patient',
      toType: message.toType || 'staff',
      content: message.content || '',
      timestamp: Date.now(),
      read: false,
      requestId: message.requestId || null,
      attachments: message.attachments || []
    };
    messages.push(newMessage);
    saveMessages(messages);
    
    window.NotificationSystem.add({
      type: 'message',
      title: '💬 رسالة جديدة',
      message: newMessage.content.slice(0, 50) + '...',
      userId: message.toId,
      priority: 'normal',
      link: null
    });
    
    return newMessage;
  };
  
  const getConversation = (userId1, userId2) => {
    const messages = getMessages();
    return messages.filter(m => 
      (m.fromId === userId1 && m.toId === userId2) ||
      (m.fromId === userId2 && m.toId === userId1)
    ).sort((a, b) => a.timestamp - b.timestamp);
  };
  
  const getUserConversations = (userId) => {
    const messages = getMessages();
    const conversations = {};
    
    messages.forEach(m => {
      if (m.fromId === userId || m.toId === userId) {
        const otherId = m.fromId === userId ? m.toId : m.fromId;
        if (!conversations[otherId]) {
          conversations[otherId] = {
            otherId,
            otherType: m.fromId === userId ? m.toType : m.fromType,
            lastMessage: m,
            unreadCount: 0
          };
        }
        conversations[otherId].lastMessage = m;
        if (m.toId === userId && !m.read) {
          conversations[otherId].unreadCount++;
        }
      }
    });
    
    return Object.values(conversations).sort((a, b) => 
      b.lastMessage.timestamp - a.lastMessage.timestamp
    );
  };
  
  const markAsRead = (messageId) => {
    const messages = getMessages();
    const index = messages.findIndex(m => m.id === messageId);
    if (index !== -1) {
      messages[index].read = true;
      saveMessages(messages);
    }
  };
  
  const markConversationAsRead = (userId1, userId2) => {
    const messages = getMessages();
    messages.forEach(m => {
      if (m.fromId === userId2 && m.toId === userId1) {
        m.read = true;
      }
    });
    saveMessages(messages);
  };
  
  const deleteMessage = (messageId) => {
    const messages = getMessages();
    const filtered = messages.filter(m => m.id !== messageId);
    saveMessages(filtered);
  };
  
  const deleteConversation = (userId1, userId2) => {
    const messages = getMessages();
    const filtered = messages.filter(m => 
      !((m.fromId === userId1 && m.toId === userId2) ||
        (m.fromId === userId2 && m.toId === userId1))
    );
    saveMessages(filtered);
  };
  
  const renderConversationList = (container, currentUserId) => {
    container.innerHTML = '';
    const conversations = getUserConversations(currentUserId);
    
    if (conversations.length === 0) {
      container.innerHTML = '<div class="no-conversations">لا توجد محادثات</div>';
      return;
    }
    
    conversations.forEach(conv => {
      const item = document.createElement('div');
      item.className = 'conversation-item';
      item.dataset.otherId = conv.otherId;
      
      const lastTime = new Date(conv.lastMessage.timestamp);
      const timeStr = lastTime.toLocaleDateString('ar-IQ', { 
        month: 'short', 
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
      });
      
      item.innerHTML = `
        <div class="conv-avatar">
          ${conv.otherType === 'patient' ? '👤' : '🩺'}
        </div>
        <div class="conv-content">
          <div class="conv-header">
            <div class="conv-name">${conv.otherId}</div>
            <div class="conv-time">${timeStr}</div>
          </div>
          <div class="conv-message">${conv.lastMessage.content.slice(0, 40)}...</div>
        </div>
        ${conv.unreadCount > 0 ? `<div class="conv-badge">${conv.unreadCount}</div>` : ''}
      `;
      
      item.onclick = () => {
        window.MessagingSystem.openConversation(conv.otherId, currentUserId);
      };
      
      container.appendChild(item);
    });
  };
  
  const renderChatWindow = (container, otherUserId, currentUserId) => {
    container.innerHTML = '';
    
    const chatWindow = document.createElement('div');
    chatWindow.className = 'chat-window';
    
    const header = document.createElement('div');
    header.className = 'chat-header';
    header.innerHTML = `
      <button class="back-btn" onclick="window.MessagingSystem.closeChat()">← رجوع</button>
      <div class="chat-title">${otherUserId}</div>
    `;
    
    const messagesContainer = document.createElement('div');
    messagesContainer.className = 'chat-messages';
    
    const messages = getConversation(currentUserId, otherUserId);
    messages.forEach(m => {
      const msgDiv = document.createElement('div');
      msgDiv.className = `chat-message ${m.fromId === currentUserId ? 'sent' : 'received'}`;
      msgDiv.innerHTML = `
        <div class="message-content">${m.content}</div>
        <div class="message-time">${new Date(m.timestamp).toLocaleTimeString('ar-IQ', { hour: '2-digit', minute: '2-digit' })}</div>
      `;
      messagesContainer.appendChild(msgDiv);
    });
    
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
    
    const inputArea = document.createElement('div');
    inputArea.className = 'chat-input-area';
    inputArea.innerHTML = `
      <input type="text" class="chat-input" placeholder="اكتب رسالتك..." />
      <button class="send-btn">إرسال</button>
    `;
    
    const input = inputArea.querySelector('.chat-input');
    const sendBtn = inputArea.querySelector('.send-btn');
    
    const send = () => {
      const content = input.value.trim();
      if (!content) return;
      
      sendMessage({
        fromId: currentUserId,
        toId: otherUserId,
        content: content
      });
      
      input.value = '';
      renderChatWindow(container, otherUserId, currentUserId);
    };
    
    sendBtn.onclick = send;
    input.onkeypress = (e) => {
      if (e.key === 'Enter') send();
    };
    
    chatWindow.appendChild(header);
    chatWindow.appendChild(messagesContainer);
    chatWindow.appendChild(inputArea);
    container.appendChild(chatWindow);
    
    markConversationAsRead(currentUserId, otherUserId);
  };
  
  const openConversation = (otherUserId, currentUserId) => {
    const container = document.querySelector('.chat-container');
    if (container) {
      renderChatWindow(container, otherUserId, currentUserId);
    }
  };
  
  const closeChat = () => {
    const container = document.querySelector('.chat-container');
    if (container) {
      container.innerHTML = '';
      renderConversationList(container, window.MessagingSystem.currentUserId);
    }
  };
  
  const getUnreadCount = (userId) => {
    const messages = getMessages();
    return messages.filter(m => m.toId === userId && !m.read).length;
  };
  
  return {
    send: sendMessage,
    getConversation,
    getUserConversations,
    markAsRead,
    markConversationAsRead,
    delete: deleteMessage,
    deleteConversation,
    renderList: renderConversationList,
    renderChat: renderChatWindow,
    openConversation,
    closeChat,
    getUnreadCount,
    currentUserId: null
  };
})();
