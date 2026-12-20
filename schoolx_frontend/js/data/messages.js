/* بيانات المراسلات الداخلية — بيانات تجريبية */

const MessagesData = {
  inbox: [
    {
      id: 1,
      from: 'سارة محمد',
      fromId: 1,
      subject: 'اجتماع الغد',
      preview: 'هل يمكننا تحديد اجتماع غداً الساعة العاشرة صباحاً لمناقشة جدول الامتحانات؟',
      message: 'هل يمكننا تحديد اجتماع غداً الساعة العاشرة صباحاً لمناقشة جدول الامتحانات؟ لدي بعض الملاحظات حول التوقيت.',
      date: '2024-11-07T09:30:00',
      read: false,
      type: 'individual',
      attachments: []
    },
    {
      id: 2,
      from: 'قسم العلوم',
      fromId: 100,
      subject: 'طلب معدات مختبر',
      preview: 'نحتاج إلى طلب مجاهر جديدة لمختبر الأحياء...',
      message: 'نحتاج إلى طلب مجاهر جديدة لمختبر الأحياء. المجاهر الحالية قديمة وتؤثر في الحصص العملية.',
      date: '2024-11-06T14:15:00',
      read: true,
      type: 'group',
      attachments: ['budget.pdf']
    },
    {
      id: 3,
      from: 'علي حسن',
      fromId: 2,
      subject: 'تحصيل الطلاب',
      preview: 'أردت مناقشة تحصيل الطالب أحمد علي في مادة الرياضيات...',
      message: 'أردت مناقشة تحصيل الطالب أحمد علي في مادة الرياضيات. لقد أظهر تحسناً ملحوظاً هذا الشهر.',
      date: '2024-11-05T11:00:00',
      read: true,
      type: 'individual',
      attachments: ['grades.xlsx']
    },
    {
      id: 4,
      from: 'الإدارة',
      fromId: 200,
      subject: 'إعلان عطلة',
      preview: 'ستُغلق المدرسة الخميس القادم بمناسبة عطلة رسمية...',
      message: 'ستُغلق المدرسة الخميس القادم بمناسبة عطلة رسمية. يرجى تعديل الخطط الدراسية وفقاً لذلك.',
      date: '2024-11-04T08:00:00',
      read: false,
      type: 'group',
      attachments: []
    }
  ],

  sent: [
    {
      id: 1,
      to: 'سارة محمد',
      toId: 1,
      subject: 'رد: اجتماع الغد',
      preview: 'بالتأكيد، الساعة العاشرة صباحاً مناسبة لي. أراك في قاعة الاجتماعات.',
      message: 'بالتأكيد، الساعة العاشرة صباحاً مناسبة لي. أراك في قاعة الاجتماعات.',
      date: '2024-11-07T10:00:00',
      type: 'individual',
      attachments: []
    },
    {
      id: 2,
      to: 'جميع المعلمين',
      toId: 999,
      subject: 'موعد تسليم الدرجات',
      preview: 'يرجى تسليم جميع الدرجات قبل يوم الجمعة الساعة الخامسة مساءً...',
      message: 'يرجى تسليم جميع الدرجات قبل يوم الجمعة الساعة الخامسة مساءً. لن تُقبل التسليمات المتأخرة.',
      date: '2024-11-03T16:30:00',
      type: 'group',
      attachments: []
    }
  ],

  groups: [
    {
      id: 1,
      name: 'قسم العلوم',
      type: 'department',
      members: [1, 2, 3, 4],
      memberCount: 4,
      createdBy: 'أحمد حسن',
      createdDate: '2024-09-01'
    },
    {
      id: 2,
      name: 'جميع المعلمين',
      type: 'school',
      members: [1, 2, 3, 4, 5, 6, 7, 8],
      memberCount: 8,
      createdBy: 'أحمد حسن',
      createdDate: '2024-09-01'
    },
    {
      id: 3,
      name: 'معلمو الصف العاشر',
      type: 'grade',
      members: [1, 2, 5],
      memberCount: 3,
      createdBy: 'أحمد حسن',
      createdDate: '2024-09-15'
    },
    {
      id: 4,
      name: 'الإدارة',
      type: 'department',
      members: [200, 201, 202],
      memberCount: 3,
      createdBy: 'أحمد حسن',
      createdDate: '2024-09-01'
    }
  ],

  conversations: [
    {
      id: 1,
      name: 'سارة محمد',
      type: 'individual',
      userId: 1,
      lastMessage: 'بالتأكيد، الساعة العاشرة صباحاً مناسبة لي.',
      lastMessageTime: '2024-11-07T10:00:00',
      unread: 0
    },
    {
      id: 2,
      name: 'علي حسن',
      type: 'individual',
      userId: 2,
      lastMessage: 'أردت مناقشة تحصيل الطالب أحمد علي.',
      lastMessageTime: '2024-11-05T11:00:00',
      unread: 1
    },
    {
      id: 3,
      name: 'قسم العلوم',
      type: 'group',
      groupId: 1,
      lastMessage: 'نحتاج إلى طلب مجاهر جديدة.',
      lastMessageTime: '2024-11-06T14:15:00',
      unread: 2
    }
  ],

  chatMessages: {
    1: [
      {
        id: 1,
        senderId: 1,
        senderName: 'سارة محمد',
        message: 'هل يمكننا تحديد اجتماع غداً؟',
        timestamp: '2024-11-07T09:30:00',
        isMe: false
      },
      {
        id: 2,
        senderId: 0,
        senderName: 'أحمد حسن',
        message: 'بالتأكيد، أي وقت يناسبك؟',
        timestamp: '2024-11-07T09:45:00',
        isMe: true
      },
      {
        id: 3,
        senderId: 1,
        senderName: 'سارة محمد',
        message: 'الساعة العاشرة صباحاً مثالية.',
        timestamp: '2024-11-07T09:50:00',
        isMe: false
      },
      {
        id: 4,
        senderId: 0,
        senderName: 'أحمد حسن',
        message: 'بالتأكيد، الساعة العاشرة صباحاً مناسبة لي. أراك في قاعة الاجتماعات.',
        timestamp: '2024-11-07T10:00:00',
        isMe: true
      }
    ],
    2: [
      {
        id: 1,
        senderId: 2,
        senderName: 'علي حسن',
        message: 'أردت مناقشة تحصيل الطالب أحمد علي.',
        timestamp: '2024-11-05T11:00:00',
        isMe: false
      }
    ],
    3: [
      {
        id: 1,
        senderId: 1,
        senderName: 'سارة محمد',
        message: 'نحتاج إلى طلب مجاهر جديدة.',
        timestamp: '2024-11-06T14:15:00',
        isMe: false
      },
      {
        id: 2,
        senderId: 2,
        senderName: 'علي حسن',
        message: 'أوافق، فالمجاهر الحالية قديمة.',
        timestamp: '2024-11-06T14:20:00',
        isMe: false
      }
    ]
  },

  getInbox() {
    return this.inbox;
  },

  getSent() {
    return this.sent;
  },

  getGroups() {
    return this.groups;
  },

  getConversations() {
    return this.conversations;
  },

  getChatMessages(conversationId) {
    return this.chatMessages[conversationId] || [];
  },

  sendMessage(conversationId, message) {
    if (!this.chatMessages[conversationId]) {
      this.chatMessages[conversationId] = [];
    }

    const newMessage = {
      id: this.chatMessages[conversationId].length + 1,
      senderId: 0,
      senderName: 'أحمد حسن',
      message: message,
      timestamp: new Date().toISOString(),
      isMe: true
    };

    this.chatMessages[conversationId].push(newMessage);

    const conversation = this.conversations.find(c => c.id === conversationId);
    if (conversation) {
      conversation.lastMessage = message;
      conversation.lastMessageTime = new Date().toISOString();
    }

    return newMessage;
  },

  markAsRead(messageId) {
    const message = this.inbox.find(m => m.id === messageId);
    if (message) {
      message.read = true;
    }
  },

  createGroup(groupData) {
    const newGroup = {
      id: this.groups.length + 1,
      ...groupData,
      memberCount: groupData.members.length,
      createdBy: 'أحمد حسن',
      createdDate: new Date().toISOString().split('T')[0]
    };
    this.groups.push(newGroup);
    return newGroup;
  },

  getStats() {
    return {
      total: this.inbox.length + this.sent.length,
      unread: this.inbox.filter(m => !m.read).length,
      sent: this.sent.length,
      groups: this.groups.length
    };
  }
};
