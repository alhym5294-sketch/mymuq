/* صفحة المراسلات الداخلية */

const MessagesPage = {
  currentConversation: null,

  GROUP_TYPE_LABELS: {
    individual: 'فردي',
    group: 'مجموعة',
    department: 'قسم',
    grade: 'صف دراسي',
    school: 'المدرسة',
    custom: 'مخصص'
  },

  getGroupTypeLabel(type) {
    return this.GROUP_TYPE_LABELS[type] || type;
  },

  init() {
    this.bindEvents();
    this.loadStats();
    this.loadInbox();
    this.initTabs();
    this.loadConversations();
  },

  bindEvents() {
    document.getElementById('btn-new-message')?.addEventListener('click', () => this.showNewMessageModal());
    document.getElementById('btn-create-group')?.addEventListener('click', () => this.showCreateGroupModal());

    document.getElementById('inbox-search')?.addEventListener('input', (e) => {
      this.loadInbox(e.target.value);
    });

    document.getElementById('filter-message-type')?.addEventListener('change', () => {
      this.loadInbox();
    });

    document.getElementById('filter-read-status')?.addEventListener('change', () => {
      this.loadInbox();
    });

    document.getElementById('sent-search')?.addEventListener('input', (e) => {
      this.loadSent(e.target.value);
    });

    document.getElementById('btn-send-chat')?.addEventListener('click', () => this.sendChatMessage());
    document.getElementById('chat-input')?.addEventListener('keypress', (e) => {
      if (e.key === 'Enter') {
        this.sendChatMessage();
      }
    });

    document.getElementById('btn-attach-file')?.addEventListener('click', () => {
      Toast.show('قريباً: ميزة إرفاق الملفات', 'info');
    });
  },

  initTabs() {
    const tabs = document.querySelectorAll('.tab__button');
    tabs.forEach(tab => {
      tab.addEventListener('click', () => {
        document.querySelectorAll('.tab__button').forEach(t => t.classList.remove('tab__button--active'));
        document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('tab-content--active'));

        tab.classList.add('tab__button--active');
        const tabId = tab.dataset.tab;
        document.getElementById(tabId)?.classList.add('tab-content--active');

        if (tabId === 'sent') {
          this.loadSent();
        } else if (tabId === 'groups') {
          this.loadGroups();
        } else if (tabId === 'chat') {
          this.loadConversations();
        }
      });
    });
  },

  loadStats() {
    const stats = MessagesData.getStats();
    document.getElementById('stat-total').textContent = stats.total;
    document.getElementById('stat-unread').textContent = stats.unread;
    document.getElementById('stat-sent').textContent = stats.sent;
    document.getElementById('stat-groups').textContent = stats.groups;
  },

  loadInbox(search = '') {
    let messages = MessagesData.getInbox();

    const typeFilter = document.getElementById('filter-message-type')?.value;
    const readFilter = document.getElementById('filter-read-status')?.value;

    if (typeFilter) {
      messages = messages.filter(m => m.type === typeFilter);
    }
    if (readFilter === 'unread') {
      messages = messages.filter(m => !m.read);
    } else if (readFilter === 'read') {
      messages = messages.filter(m => m.read);
    }
    if (search) {
      messages = messages.filter(m =>
        m.subject.toLowerCase().includes(search.toLowerCase()) ||
        m.from.toLowerCase().includes(search.toLowerCase()) ||
        m.message.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderInbox(messages);
  },

  renderInbox(messages) {
    const tbody = document.getElementById('inbox-tbody');
    const emptyState = document.getElementById('inbox-empty');

    if (messages.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = messages.map(msg => `
      <tr class="${!msg.read ? 'table-row--unread' : ''}">
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(msg.from)}</div>
        </td>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(msg.subject)}</div>
        </td>
        <td class="text-muted">${Utils.escapeHtml(msg.preview)}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(msg.date))}</td>
        <td>${msg.attachments.length > 0 ? `
          <span class="badge badge--info">
            <svg class="icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
            ${msg.attachments.length}
          </span>
        ` : '-'}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.viewMessage(${msg.id}, 'inbox')" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.deleteMessage(${msg.id}, 'inbox')" title="${I18n.t('common.delete')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadSent(search = '') {
    let messages = MessagesData.getSent();

    if (search) {
      messages = messages.filter(m =>
        m.subject.toLowerCase().includes(search.toLowerCase()) ||
        m.to.toLowerCase().includes(search.toLowerCase()) ||
        m.message.toLowerCase().includes(search.toLowerCase())
      );
    }

    this.renderSent(messages);
  },

  renderSent(messages) {
    const tbody = document.getElementById('sent-tbody');
    const emptyState = document.getElementById('sent-empty');

    if (messages.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = messages.map(msg => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(msg.to)}</div>
        </td>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(msg.subject)}</div>
        </td>
        <td class="text-muted">${Utils.escapeHtml(msg.preview)}</td>
        <td>${Utils.escapeHtml(Utils.formatDate(msg.date))}</td>
        <td>${msg.attachments.length > 0 ? `
          <span class="badge badge--info">
            <svg class="icon-xs" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
            ${msg.attachments.length}
          </span>
        ` : '-'}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.viewMessage(${msg.id}, 'sent')" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.deleteMessage(${msg.id}, 'sent')" title="${I18n.t('common.delete')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><polyline points="3 6 5 6 21 6"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadGroups() {
    const groups = MessagesData.getGroups();
    const tbody = document.getElementById('groups-tbody');
    const emptyState = document.getElementById('groups-empty');

    if (groups.length === 0) {
      tbody.innerHTML = '';
      emptyState.hidden = false;
      return;
    }

    emptyState.hidden = true;
    tbody.innerHTML = groups.map(group => `
      <tr>
        <td>
          <div class="table-cell-primary">${Utils.escapeHtml(group.name)}</div>
        </td>
        <td>${group.memberCount} عضواً</td>
        <td><span class="badge badge--info">${Utils.escapeHtml(this.getGroupTypeLabel(group.type))}</span></td>
        <td>${Utils.escapeHtml(Utils.formatDate(group.createdDate))}</td>
        <td>
          <div class="table-actions">
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.viewGroup(${group.id})" title="${I18n.t('common.view')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>
            </button>
            <button class="btn btn--icon btn--sm" onclick="MessagesPage.editGroup(${group.id})" title="${I18n.t('common.edit')}">
              <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
            </button>
          </div>
        </td>
      </tr>
    `).join('');
  },

  loadConversations() {
    const conversations = MessagesData.getConversations();
    const container = document.getElementById('chat-conversations');

    container.innerHTML = conversations.map(conv => `
      <div class="chat-conversation ${this.currentConversation === conv.id ? 'chat-conversation--active' : ''}"
           onclick="MessagesPage.selectConversation(${conv.id})">
        <div class="chat-conversation__avatar">
          ${conv.type === 'group' ? `
            <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
          ` : Utils.escapeHtml(conv.name.charAt(0))}
        </div>
        <div class="chat-conversation__info">
          <div class="chat-conversation__name">${Utils.escapeHtml(conv.name)}</div>
          <div class="chat-conversation__message">${Utils.escapeHtml(conv.lastMessage)}</div>
        </div>
        <div class="chat-conversation__meta">
          <div class="chat-conversation__time">${Utils.escapeHtml(Utils.formatTime(conv.lastMessageTime))}</div>
          ${conv.unread > 0 ? `<div class="chat-conversation__badge">${conv.unread}</div>` : ''}
        </div>
      </div>
    `).join('');
  },

  selectConversation(conversationId) {
    this.currentConversation = conversationId;
    const conversation = MessagesData.getConversations().find(c => c.id === conversationId);

    if (conversation) {
      document.getElementById('chat-header').innerHTML = `
        <div class="chat-header__info">
          <h3>${Utils.escapeHtml(conversation.name)}</h3>
          <span class="text-muted">${Utils.escapeHtml(this.getGroupTypeLabel(conversation.type))}</span>
        </div>
      `;

      document.getElementById('chat-input-area').hidden = false;
      this.loadChatMessages(conversationId);
      this.loadConversations();
    }
  },

  loadChatMessages(conversationId) {
    const messages = MessagesData.getChatMessages(conversationId);
    const container = document.getElementById('chat-messages');

    container.innerHTML = messages.map(msg => `
      <div class="chat-message ${msg.isMe ? 'chat-message--sent' : 'chat-message--received'}">
        <div class="chat-message__sender">${Utils.escapeHtml(msg.senderName)}</div>
        <div class="chat-message__bubble">${Utils.escapeHtml(msg.message)}</div>
        <div class="chat-message__time">${Utils.escapeHtml(Utils.formatTime(msg.timestamp))}</div>
      </div>
    `).join('');

    container.scrollTop = container.scrollHeight;
  },

  sendChatMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();

    if (!message || !this.currentConversation) return;

    MessagesData.sendMessage(this.currentConversation, message);
    input.value = '';
    this.loadChatMessages(this.currentConversation);
    this.loadConversations();
  },

  showNewMessageModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${I18n.t('messages.newMessage')}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="new-message-form">
          <div class="form-group">
            <label class="form-label">${I18n.t('messages.to')}</label>
            <select name="to" class="form-select" required>
              <option value="">اختر المستلم</option>
              <option value="1">سارة محمد</option>
              <option value="2">علي حسن</option>
              <option value="3">فاطمة الزهراء</option>
              <option value="group-1">قسم العلوم</option>
              <option value="group-2">جميع المعلمين</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('messages.subject')}</label>
            <input type="text" name="subject" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('messages.message')}</label>
            <textarea name="message" class="form-textarea" rows="5" required></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">المرفقات</label>
            <input type="file" name="attachments" class="form-input" multiple />
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="MessagesPage.submitNewMessage()">${I18n.t('messages.send')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitNewMessage() {
    const form = document.getElementById('new-message-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    Toast.show(I18n.t('messages.sent'), 'success');
    Modal.close();
    this.loadStats();
    this.loadSent();
  },

  showCreateGroupModal() {
    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">إنشاء مجموعة</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <form id="create-group-form">
          <div class="form-group">
            <label class="form-label">اسم المجموعة</label>
            <input type="text" name="name" class="form-input" required />
          </div>
          <div class="form-group">
            <label class="form-label">${I18n.t('meetings.type')}</label>
            <select name="type" class="form-select" required>
              <option value="department">قسم</option>
              <option value="grade">صف دراسي</option>
              <option value="school">المدرسة</option>
              <option value="custom">مخصص</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">الأعضاء</label>
            <div class="form-checkbox-group">
              <label class="form-checkbox">
                <input type="checkbox" name="members" value="1" />
                <span>سارة محمد</span>
              </label>
              <label class="form-checkbox">
                <input type="checkbox" name="members" value="2" />
                <span>علي حسن</span>
              </label>
              <label class="form-checkbox">
                <input type="checkbox" name="members" value="3" />
                <span>فاطمة الزهراء</span>
              </label>
              <label class="form-checkbox">
                <input type="checkbox" name="members" value="4" />
                <span>عمر خالد</span>
              </label>
            </div>
          </div>
        </form>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.cancel')}</button>
        <button class="btn btn--primary" onclick="MessagesPage.submitCreateGroup()">${I18n.t('common.create')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  submitCreateGroup() {
    const form = document.getElementById('create-group-form');
    if (!form.checkValidity()) {
      form.reportValidity();
      return;
    }

    const formData = new FormData(form);
    const members = [];
    form.querySelectorAll('input[name="members"]:checked').forEach(cb => {
      members.push(parseInt(cb.value));
    });

    if (members.length === 0) {
      Toast.show('يرجى اختيار عضو واحد على الأقل', 'warning');
      return;
    }

    const groupData = {
      name: formData.get('name'),
      type: formData.get('type'),
      members: members
    };

    MessagesData.createGroup(groupData);
    Toast.show('تم إنشاء المجموعة بنجاح', 'success');
    Modal.close();
    this.loadStats();
    this.loadGroups();
  },

  viewMessage(id, type) {
    if (type === 'inbox') {
      MessagesData.markAsRead(id);
      this.loadInbox();
      this.loadStats();
    }

    const message = type === 'inbox'
      ? MessagesData.getInbox().find(m => m.id === id)
      : MessagesData.getSent().find(m => m.id === id);

    if (!message) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(message.subject)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="message-detail">
          <div class="message-detail__meta">
            <div class="message-detail__field">
              <span class="message-detail__label">${type === 'inbox' ? 'من:' : I18n.t('messages.to') + ':'}</span>
              <span class="message-detail__value">${Utils.escapeHtml(type === 'inbox' ? message.from : message.to)}</span>
            </div>
            <div class="message-detail__field">
              <span class="message-detail__label">التاريخ:</span>
              <span class="message-detail__value">${Utils.escapeHtml(Utils.formatDate(message.date))}</span>
            </div>
          </div>
          <div class="message-detail__body">
            ${Utils.escapeHtml(message.message)}
          </div>
          ${message.attachments.length > 0 ? `
            <div class="message-detail__attachments">
              <h4>المرفقات:</h4>
              ${message.attachments.map(att => `
                <div class="attachment-item">
                  <svg class="icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>
                  ${Utils.escapeHtml(att)}
                </div>
              `).join('')}
            </div>
          ` : ''}
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
        <button class="btn btn--primary" onclick="MessagesPage.replyToMessage(${id})">${I18n.t('messages.reply')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  replyToMessage(id) {
    Modal.close();
    this.showNewMessageModal();
  },

  deleteMessage(id, type) {
    Toast.show('تم حذف الرسالة', 'success');
    if (type === 'inbox') {
      this.loadInbox();
    } else {
      this.loadSent();
    }
    this.loadStats();
  },

  viewGroup(id) {
    const group = MessagesData.getGroups().find(g => g.id === id);
    if (!group) return;

    const modalHtml = `
      <div class="modal__header">
        <h3 class="modal__title">${Utils.escapeHtml(group.name)}</h3>
        <button class="btn btn--icon" data-modal-close>
          <svg class="icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
        </button>
      </div>
      <div class="modal__body">
        <div class="detail-row">
          <span class="detail-label">${I18n.t('meetings.type')}:</span>
          <span class="detail-value">${Utils.escapeHtml(this.getGroupTypeLabel(group.type))}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">الأعضاء:</span>
          <span class="detail-value">${group.memberCount}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">تم الإنشاء بواسطة:</span>
          <span class="detail-value">${Utils.escapeHtml(group.createdBy)}</span>
        </div>
        <div class="detail-row">
          <span class="detail-label">تاريخ الإنشاء:</span>
          <span class="detail-value">${Utils.escapeHtml(Utils.formatDate(group.createdDate))}</span>
        </div>
      </div>
      <div class="modal__footer">
        <button class="btn btn--secondary" data-modal-close>${I18n.t('common.close')}</button>
      </div>
    `;

    Modal.show(modalHtml);
  },

  editGroup(id) {
    Toast.show('قريباً: ميزة تعديل المجموعة', 'info');
  }
};

document.addEventListener('DOMContentLoaded', async () => {
  if (document.getElementById('app-shell')) {
    await I18n.init();
    MessagesPage.init();
    I18n.apply();
  }
});
