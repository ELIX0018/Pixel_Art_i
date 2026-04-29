<template>
  <div class="room-list-container">
    <header class="header">
      <h1>像素艺术创作</h1>
      <div class="user-info">
        <template v-if="user">
          <Notifications />
          <span>欢迎, {{ user.username }}</span>
          <button @click="logout" class="logout-btn">退出登录</button>
        </template>
        <template v-else>
          <span>访客模式</span>
          <button @click="goToLogin" class="login-btn">登录/注册</button>
        </template>
      </div>
    </header>

    <main class="main-content">
      <div class="actions">
        <button v-if="user" @click="createRoom" class="create-btn">创建房间</button>
        <button @click="goToPortfolios" class="portfolios-btn">
          <span class="icon">📁</span>
          作品集
        </button>
        <button @click="goToShare" class="share-gallery-btn">
          <span class="icon">🎨</span>
          作品分享
        </button>
        <button @click="refreshRooms" class="refresh-btn">刷新</button>
      </div>

      <div class="rooms-grid">
        <div 
          v-for="room in rooms" 
          :key="room.id" 
          class="room-card"
          @click="tryJoinRoom(room)"
        >
          <h3>{{ room.name }}</h3>
          <p>尺寸: {{ room.width }} x {{ room.height }}</p>
          <p>色块大小: {{ room.pixelSize }}px</p>
          <p>人数: {{ room.players.length }} / 5</p>
          <div class="room-status">
            <span class="status" :class="room.status">
              {{ room.status === 'waiting' ? '等待中' : '进行中' }}
            </span>
            <span v-if="room.isPrivate" class="badge private">私密</span>
            <span v-if="room.isDownloadRestricted" class="badge restricted">下载限制</span>
          </div>
        </div>

        <div v-if="rooms.length === 0" class="empty-state">
          <p>暂无房间，{{ user ? '点击创建房间' : '登录后创建房间' }}开始创作吧！</p>
        </div>
      </div>
    </main>

    <div v-if="showJoinDialog" class="modal-overlay" @click.self="closeJoinDialog">
      <div class="modal-content">
        <h3>加入房间</h3>
        <p class="room-name">房间: {{ selectedRoom?.name }}</p>
        
        <div class="form-group">
          <label>显示名称</label>
          <input 
            type="text" 
            v-model="displayName" 
            placeholder="请输入您的显示名称"
            @keyup.enter="confirmJoin"
          />
          <p v-if="user" class="hint">当前登录用户: {{ user.username }} (可修改)</p>
          <p v-else class="hint">访客模式，请输入您的昵称</p>
        </div>

        <div class="modal-actions">
          <button @click="closeJoinDialog" class="cancel-btn">取消</button>
          <button @click="confirmJoin" class="confirm-btn" :disabled="!displayName.trim()">加入</button>
        </div>
      </div>
    </div>

    <div v-if="showAppealDialog" class="modal-overlay" @click.self="closeAppealDialog">
      <div class="modal-content appeal-modal">
        <h3>提交申诉</h3>
        <p class="appeal-desc">您已被房主封禁，无法加入此房间。您可以提交申诉给房主。</p>
        
        <div class="form-group">
          <label>申诉理由</label>
          <textarea 
            v-model="appealReason" 
            placeholder="请描述您的申诉理由..."
            rows="4"
          ></textarea>
        </div>

        <div class="modal-actions">
          <button @click="closeAppealDialog" class="cancel-btn">取消</button>
          <button @click="submitAppeal" class="confirm-btn" :disabled="!appealReason.trim()">提交申诉</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import Notifications from '../components/Notifications.vue'

export default {
  name: 'RoomList',
  components: {
    Notifications
  },
  data() {
    return {
      user: null,
      rooms: [],
      showJoinDialog: false,
      showAppealDialog: false,
      selectedRoom: null,
      displayName: '',
      appealReason: '',
      lastBannedRoom: null
    }
  },
  async mounted() {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      this.user = JSON.parse(userStr)
    }
    await this.loadRooms()
  },
  methods: {
    async loadRooms() {
      try {
        const params = {}
        if (this.user) {
          params.userId = this.user.id
        }
        const response = await axios.get('/api/rooms', { params })
        this.rooms = response.data
      } catch (err) {
        console.error('加载房间失败:', err)
      }
    },
    async refreshRooms() {
      await this.loadRooms()
    },
    createRoom() {
      this.$router.push('/create-room')
    },
    goToShare() {
      this.$router.push('/share')
    },
    goToPortfolios() {
      this.$router.push('/portfolios')
    },
    tryJoinRoom(room) {
      this.selectedRoom = room
      
      if (this.user) {
        this.displayName = this.user.username
      } else {
        this.displayName = ''
      }
      
      this.showJoinDialog = true
    },
    closeJoinDialog() {
      this.showJoinDialog = false
      this.selectedRoom = null
      this.displayName = ''
    },
    async confirmJoin() {
      if (!this.displayName.trim()) {
        return
      }
      
      try {
        const joinData = {
          displayName: this.displayName.trim()
        }
        
        if (this.user) {
          joinData.userId = this.user.id
        }
        
        const response = await axios.post(`/api/rooms/${this.selectedRoom.id}/join`, joinData)
        
        if (response.data.success) {
          if (response.data.player) {
            if (!this.user) {
              const tempUser = {
                id: response.data.player.id,
                username: response.data.player.username,
                isGuest: true
              }
              localStorage.setItem('guestUser', JSON.stringify(tempUser))
            }
          }
          
          this.$router.push(`/room/${this.selectedRoom.id}`)
        }
      } catch (err) {
        const message = err.response?.data?.message || '加入房间失败'
        const canAppeal = err.response?.data?.canAppeal
        
        if (canAppeal !== undefined) {
          this.lastBannedRoom = this.selectedRoom
          this.closeJoinDialog()
          
          if (canAppeal) {
            if (confirm(`${message}\n\n是否要提交申诉？`)) {
              this.showAppealDialog = true
            }
          } else {
            alert(message + '\n\n您今天已提交过申诉且被拒绝，无法再次申诉。')
          }
        } else {
          alert(message)
        }
      }
    },
    closeAppealDialog() {
      this.showAppealDialog = false
      this.appealReason = ''
    },
    async submitAppeal() {
      if (!this.appealReason.trim()) {
        return
      }
      
      try {
        const userId = this.user?.id || localStorage.getItem('guestUser') ? 
          JSON.parse(localStorage.getItem('guestUser'))?.id : null
        
        const displayName = this.user?.username || this.displayName || '访客'
        
        const response = await axios.post(`/api/rooms/${this.lastBannedRoom.id}/appeal`, {
          userId: userId,
          reason: this.appealReason.trim(),
          displayName: displayName
        })
        
        if (response.data.success) {
          alert('申诉已提交，等待房主处理。')
          this.closeAppealDialog()
        }
      } catch (err) {
        console.error('提交申诉失败:', err)
        alert('提交申诉失败: ' + (err.response?.data?.message || err.message))
      }
    },
    logout() {
      localStorage.removeItem('user')
      this.user = null
    },
    goToLogin() {
      this.$router.push('/')
    }
  }
}
</script>

<style scoped>
.room-list-container {
  min-height: 100vh;
  background: #f5f5f5;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 20px 40px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header h1 {
  margin: 0;
  font-size: 24px;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 15px;
}

.logout-btn, .login-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.3s;
}

.logout-btn:hover, .login-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.main-content {
  padding: 30px 40px;
}

.actions {
  display: flex;
  gap: 15px;
  margin-bottom: 30px;
}

.create-btn, .refresh-btn, .share-gallery-btn, .portfolios-btn {
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  align-items: center;
  gap: 8px;
}

.create-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.portfolios-btn {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

.share-gallery-btn {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.refresh-btn {
  background: #fff;
  color: #333;
  border: 2px solid #e0e0e0;
}

.create-btn:hover, .refresh-btn:hover, .share-gallery-btn:hover, .portfolios-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
}

.rooms-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.room-card {
  background: white;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.room-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.room-card h3 {
  margin: 0 0 15px 0;
  color: #333;
  font-size: 18px;
}

.room-card p {
  margin: 8px 0;
  color: #666;
  font-size: 14px;
}

.room-status {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 10px;
  flex-wrap: wrap;
}

.status {
  display: inline-block;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.status.waiting {
  background: #e8f5e9;
  color: #2e7d32;
}

.status.playing {
  background: #e3f2fd;
  color: #1565c0;
}

.badge {
  display: inline-block;
  padding: 4px 10px;
  border-radius: 20px;
  font-size: 11px;
  font-weight: 500;
}

.badge.private {
  background: #fff3e0;
  color: #e65100;
}

.badge.restricted {
  background: #f3e5f5;
  color: #7b1fa2;
}

.empty-state {
  grid-column: 1 / -1;
  text-align: center;
  padding: 60px;
  color: #666;
}

.empty-state p {
  font-size: 16px;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
}

.modal-content {
  background: white;
  border-radius: 12px;
  padding: 30px;
  width: 100%;
  max-width: 400px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.modal-content h3 {
  margin: 0 0 10px 0;
  color: #333;
  font-size: 20px;
}

.room-name {
  color: #666;
  margin-bottom: 20px;
  font-size: 14px;
}

.form-group {
  margin-bottom: 20px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  color: #333;
  font-weight: 500;
}

.form-group input,
.form-group textarea {
  width: 100%;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  transition: border-color 0.3s;
  box-sizing: border-box;
  font-family: inherit;
}

.form-group input:focus,
.form-group textarea:focus {
  outline: none;
  border-color: #667eea;
}

.form-group textarea {
  resize: vertical;
  min-height: 100px;
}

.hint {
  margin-top: 8px;
  font-size: 12px;
  color: #999;
}

.modal-actions {
  display: flex;
  gap: 15px;
  justify-content: flex-end;
}

.cancel-btn, .confirm-btn {
  padding: 10px 24px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s;
}

.cancel-btn {
  background: #f0f0f0;
  color: #666;
}

.confirm-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.confirm-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.cancel-btn:hover, .confirm-btn:hover:not(:disabled) {
  transform: translateY(-1px);
}

.appeal-modal {
  max-width: 450px;
}

.appeal-desc {
  color: #666;
  margin: 0 0 20px 0;
  line-height: 1.6;
}
</style>
