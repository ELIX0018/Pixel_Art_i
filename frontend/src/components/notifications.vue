<template>
  <div class="notifications-component">
    <div class="notification-icon" @click="togglePanel">
      <span class="icon">🔔</span>
      <span v-if="unreadCount > 0" class="badge">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
    </div>

    <div v-if="showPanel" class="notification-panel">
      <div class="panel-header">
        <h3>消息通知</h3>
        <button 
          v-if="unreadCount > 0"
          @click="markAllAsRead" 
          class="mark-all-btn"
        >
          全部已读
        </button>
      </div>

      <div class="panel-content">
        <div v-if="loading" class="loading">加载中...</div>
        <div v-else-if="notifications.length === 0" class="empty-state">
          <div class="empty-icon">📭</div>
          <p>暂无消息通知</p>
        </div>
        <div v-else class="notifications-list">
          <div 
            v-for="notification in notifications" 
            :key="notification.id" 
            class="notification-item"
            :class="{ unread: !notification.isRead }"
            @click="handleNotificationClick(notification)"
          >
            <div class="notification-type-icon">
              <span v-if="notification.type === 'portfolio_update'">📢</span>
              <span v-else-if="notification.type === 'join_request_notification'">📋</span>
              <span v-else-if="notification.type === 'request_result'">✅</span>
              <span v-else>📬</span>
            </div>
            <div class="notification-content">
              <div class="notification-title">{{ notification.title }}</div>
              <div class="notification-message">{{ notification.content }}</div>
              <div class="notification-time">{{ formatTime(notification.createdAt) }}</div>
            </div>
            <div v-if="!notification.isRead" class="unread-dot"></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'Notifications',
  data() {
    return {
      user: null,
      showPanel: false,
      notifications: [],
      unreadCount: 0,
      loading: false,
      pollInterval: null
    }
  },
  async mounted() {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      this.user = JSON.parse(userStr)
      await this.loadUnreadCount()
      await this.loadNotifications()
      
      this.pollInterval = setInterval(() => {
        if (this.user) {
          this.loadUnreadCount()
        }
      }, 30000)
    }
  },
  beforeUnmount() {
    if (this.pollInterval) {
      clearInterval(this.pollInterval)
    }
  },
  methods: {
    async loadUnreadCount() {
      if (!this.user) return
      
      try {
        const response = await axios.get('/api/notifications/unread-count', {
          params: { userId: this.user.id }
        })
        
        if (response.data.success) {
          this.unreadCount = response.data.count
        }
      } catch (err) {
        console.error('加载未读数量失败:', err)
      }
    },
    async loadNotifications() {
      if (!this.user) return
      
      this.loading = true
      try {
        const response = await axios.get('/api/notifications', {
          params: { userId: this.user.id }
        })
        
        if (response.data.success) {
          this.notifications = response.data.notifications
        }
      } catch (err) {
        console.error('加载通知失败:', err)
      } finally {
        this.loading = false
      }
    },
    togglePanel() {
      this.showPanel = !this.showPanel
      if (this.showPanel) {
        this.loadNotifications()
      }
    },
    async markAllAsRead() {
      if (!this.user) return
      
      try {
        const response = await axios.post('/api/notifications/read-all', {
          userId: this.user.id
        })
        
        if (response.data.success) {
          this.unreadCount = 0
          this.notifications.forEach(n => n.isRead = true)
        }
      } catch (err) {
        console.error('标记全部已读失败:', err)
      }
    },
    async handleNotificationClick(notification) {
      if (!notification.isRead && this.user) {
        try {
          await axios.post(`/api/notifications/${notification.id}/read`)
          notification.isRead = true
          if (this.unreadCount > 0) {
            this.unreadCount--
          }
        } catch (err) {
          console.error('标记已读失败:', err)
        }
      }
      
      if (notification.portfolioId) {
        this.$router.push(`/portfolio/${notification.portfolioId}`)
        this.showPanel = false
      }
    },
    formatTime(isoString) {
      if (!isoString) return ''
      
      const date = new Date(isoString)
      const now = new Date()
      const diff = now - date
      
      if (diff < 60000) {
        return '刚刚'
      } else if (diff < 3600000) {
        return `${Math.floor(diff / 60000)} 分钟前`
      } else if (diff < 86400000) {
        return `${Math.floor(diff / 3600000)} 小时前`
      } else if (diff < 604800000) {
        return `${Math.floor(diff / 86400000)} 天前`
      } else {
        return date.toLocaleDateString('zh-CN', {
          year: 'numeric',
          month: '2-digit',
          day: '2-digit'
        })
      }
    }
  }
}
</script>

<style scoped>
.notifications-component {
  position: relative;
}

.notification-icon {
  position: relative;
  cursor: pointer;
  padding: 8px;
  border-radius: 6px;
  transition: background 0.3s;
  display: flex;
  align-items: center;
}

.notification-icon:hover {
  background: rgba(255, 255, 255, 0.2);
}

.notification-icon .icon {
  font-size: 20px;
}

.notification-icon .badge {
  position: absolute;
  top: 2px;
  right: 2px;
  background: #f5576c;
  color: white;
  font-size: 11px;
  font-weight: bold;
  padding: 2px 6px;
  border-radius: 10px;
  min-width: 18px;
  text-align: center;
  line-height: 1;
}

.notification-panel {
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 10px;
  width: 380px;
  max-height: 500px;
  background: white;
  border-radius: 12px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
  z-index: 1001;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px 20px;
  border-bottom: 1px solid #e0e0e0;
  flex-shrink: 0;
}

.panel-header h3 {
  margin: 0;
  color: #333;
  font-size: 16px;
}

.mark-all-btn {
  background: none;
  border: none;
  color: #667eea;
  font-size: 13px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: 4px;
  transition: background 0.3s;
}

.mark-all-btn:hover {
  background: #f0f4ff;
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  max-height: 400px;
}

.loading, .empty-state {
  text-align: center;
  padding: 40px 20px;
  color: #666;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 10px;
}

.empty-state p {
  margin: 0;
  font-size: 14px;
}

.notifications-list {
  padding: 0;
}

.notification-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 15px 20px;
  cursor: pointer;
  transition: background 0.3s;
  border-bottom: 1px solid #f0f0f0;
  position: relative;
}

.notification-item:last-child {
  border-bottom: none;
}

.notification-item:hover {
  background: #f9f9f9;
}

.notification-item.unread {
  background: #f0f4ff;
}

.notification-item.unread:hover {
  background: #e8eeff;
}

.notification-type-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.notification-content {
  flex: 1;
  min-width: 0;
}

.notification-title {
  font-weight: 600;
  color: #333;
  font-size: 14px;
  margin-bottom: 4px;
}

.notification-message {
  color: #666;
  font-size: 13px;
  margin-bottom: 4px;
  line-height: 1.4;
}

.notification-time {
  color: #999;
  font-size: 12px;
}

.unread-dot {
  width: 8px;
  height: 8px;
  background: #667eea;
  border-radius: 50%;
  flex-shrink: 0;
  margin-top: 8px;
}
</style>
