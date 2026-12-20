// بيانات الاجتماعات
(function() {
  'use strict';

  const MeetingsData = {
    // الحصول على جميع الاجتماعات
    getAll: function() {
      const data = localStorage.getItem('meetings_data');
      return data ? JSON.parse(data) : [];
    },

    // حفظ الاجتماعات
    save: function(meetings) {
      localStorage.setItem('meetings_data', JSON.stringify(meetings));
    },

    // إضافة اجتماع
    add: function(meeting) {
      const meetings = this.getAll();
      meetings.push(meeting);
      this.save(meetings);
      return meeting;
    },

    // تحديث اجتماع
    update: function(id, updates) {
      const meetings = this.getAll();
      const index = meetings.findIndex(m => m.id === id);
      if (index !== -1) {
        meetings[index] = { ...meetings[index], ...updates };
        this.save(meetings);
        return meetings[index];
      }
      return null;
    },

    // حذف اجتماع
    delete: function(id) {
      const meetings = this.getAll();
      const filtered = meetings.filter(m => m.id !== id);
      this.save(filtered);
      return filtered.length < meetings.length;
    },

    // البحث عن اجتماع
    find: function(id) {
      const meetings = this.getAll();
      return meetings.find(m => m.id === id);
    },

    // فلترة الاجتماعات
    filter: function(criteria) {
      const meetings = this.getAll();
      return meetings.filter(meeting => {
        let match = true;
        if (criteria.type && meeting.type !== criteria.type) match = false;
        if (criteria.status && meeting.status !== criteria.status) match = false;
        if (criteria.date && meeting.date !== criteria.date) match = false;
        return match;
      });
    }
  };

  window.MeetingsData = MeetingsData;
})();
