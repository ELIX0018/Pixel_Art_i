<template>
  <div class="game-room-container">
    <header class="header">
      <div class="room-info">
        <h1>{{ room?.name }}</h1>
        <span class="room-size">{{ room?.width }} x {{ room?.height }}</span>
        <span v-if="isOwner" class="owner-badge">房主</span>
        <span v-if="room?.isPrivate" class="private-badge">私密</span>
        <span v-if="room?.isDownloadRestricted" class="restricted-badge">下载限制</span>
      </div>
      <div class="actions">
        <button @click="exportJSON" class="action-btn" :disabled="!canDownload">导出JSON</button>
        <button @click="triggerImport" class="action-btn" :disabled="!canDownload">导入JSON</button>
        <button @click="exportImage" class="action-btn" :disabled="!canDownload">导出图片</button>
        <button v-if="isOwner" @click="showShareDialog = true" class="action-btn share-btn">
          <span class="icon">🎨</span>
          分享到社区
        </button>
        <button v-if="isOwner" @click="showRoomSettings = true" class="action-btn settings-btn">房间设置</button>
        <button @click="leaveRoom" class="leave-btn">离开房间</button>
        <input 
          type="file" 
          ref="importFileInput" 
          accept=".json" 
          @change="importJSON" 
          style="display: none" 
        />
      </div>
    </header>

    <main class="main-content">
      <div class="canvas-wrapper" ref="canvasWrapper">
        <canvas 
          ref="canvas" 
          class="pixel-canvas"
          @click="handleCanvasClick"
          @mousemove="handleCanvasMove"
          @mousedown="isMouseDown = true"
          @mouseup="isMouseDown = false"
          @mouseleave="isMouseDown = false"
        ></canvas>
      </div>

      <div class="toolbar">
        <div class="tool-section">
          <div class="section-header">
            <h3>在线用户 ({{ room?.players?.length || 0 }}/5)</h3>
            <div v-if="isOwner" class="owner-actions">
              <button @click="loadPendingAppeals" class="appeals-btn" :title="'待处理申诉 (' + pendingAppeals.length + ')'">
                📋 <span v-if="pendingAppeals.length > 0" class="badge">{{ pendingAppeals.length }}</span>
              </button>
            </div>
          </div>
          <div class="user-list">
            <div 
              v-for="player in room?.players" 
              :key="player.id"
              class="user-item"
              :class="{ active: player.id === currentUser?.id }"
            >
              <div class="user-color" :style="{ backgroundColor: getPlayerColor(player.id) }"></div>
              <span class="username">{{ player.username }}</span>
              <span class="pixel-count" title="已修改色块数">{{ pixelCounts[String(player.id)] || 0 }}</span>
              <span v-if="player.id === currentUser?.id" class="you">(你)</span>
              <div v-if="isOwner && player.id !== currentUser?.id" class="user-actions">
                <button 
                  @click="kickUser(player)" 
                  class="action-icon" 
                  title="踢出"
                >👋</button>
                <button 
                  @click="banUser(player)" 
                  class="action-icon ban" 
                  title="封禁"
                >🚫</button>
              </div>
            </div>
          </div>
        </div>

        <div class="tool-section">
          <h3>颜色选择</h3>
          <div class="color-picker">
            <div 
              v-for="color in presetColors" 
              :key="color"
              class="color-swatch"
              :class="{ active: selectedColor === color }"
              :style="{ backgroundColor: color }"
              @click="selectedColor = color"
            ></div>
            <div class="custom-color">
              <label>自定义:</label>
              <input type="color" v-model="selectedColor" />
            </div>
          </div>
        </div>

        <div class="tool-section">
          <h3>像素形状</h3>
          <div class="shape-options">
            <button 
              :class="{ active: selectedShape === 'square' }"
              @click="selectedShape = 'square'"
            >
              <div class="shape-preview square"></div>
              <span>方形</span>
            </button>
            <button 
              :class="{ active: selectedShape === 'circle' }"
              @click="selectedShape = 'circle'"
            >
              <div class="shape-preview circle"></div>
              <span>圆形</span>
            </button>
            <button 
              :class="{ active: selectedShape === 'rounded' }"
              @click="selectedShape = 'rounded'"
            >
              <div class="shape-preview rounded"></div>
              <span>圆角</span>
            </button>
            <button 
              :class="{ active: selectedShape === 'diamond' }"
              @click="selectedShape = 'diamond'"
            >
              <div class="shape-preview diamond"></div>
              <span>菱形</span>
            </button>
          </div>
        </div>

        <div class="tool-section">
          <h3>当前工具</h3>
          <div class="current-tool">
            <div class="tool-preview" :style="toolPreviewStyle"></div>
            <span>形状: {{ shapeName }}</span>
          </div>
        </div>
      </div>
    </main>

    <div v-if="showRoomSettings" class="modal-overlay" @click.self="showRoomSettings = false">
      <div class="modal-content settings-modal">
        <div class="modal-header">
          <h3>房间设置</h3>
          <button @click="showRoomSettings = false" class="close-btn">×</button>
        </div>
        
        <div class="settings-section">
          <div class="setting-item">
            <div class="setting-info">
              <h4>私密房间</h4>
              <p class="setting-desc">开启后，只有房主可以进入房间</p>
            </div>
            <div class="setting-toggle">
              <button 
                @click="togglePrivate()" 
                :class="{ active: room?.isPrivate }"
                class="toggle-btn"
              >
                <span class="toggle-slider"></span>
              </button>
            </div>
          </div>
          
          <div class="setting-item">
            <div class="setting-info">
              <h4>限制下载</h4>
              <p class="setting-desc">开启后，除房主外其他人无法下载作品</p>
            </div>
            <div class="setting-toggle">
              <button 
                @click="toggleDownloadRestriction()" 
                :class="{ active: room?.isDownloadRestricted }"
                class="toggle-btn"
              >
                <span class="toggle-slider"></span>
              </button>
            </div>
          </div>
        </div>
        
        <div class="danger-zone">
          <h4>危险操作</h4>
          <button @click="confirmDissolve" class="danger-btn">解散房间</button>
          <p class="danger-desc">解散后无法再进行创作或加入房间，且房间记录删除</p>
        </div>
        
        <div class="modal-actions">
          <button @click="showRoomSettings = false" class="cancel-btn">关闭</button>
        </div>
      </div>
    </div>

    <div v-if="showAppealsPanel" class="modal-overlay" @click.self="showAppealsPanel = false">
      <div class="modal-content appeals-modal">
        <div class="modal-header">
          <h3>待处理申诉 ({{ pendingAppeals.length }})</h3>
          <button @click="showAppealsPanel = false" class="close-btn">×</button>
        </div>
        
        <div v-if="pendingAppeals.length === 0" class="empty-appeals">
          <p>暂无待处理申诉</p>
        </div>
        
        <div v-else class="appeals-list">
          <div v-for="appeal in pendingAppeals" :key="appeal.id" class="appeal-item">
            <div class="appeal-info">
              <div class="appeal-header">
                <span class="appeal-user">{{ appeal.displayName }}</span>
                <span class="appeal-time">{{ formatTime(appeal.createdAt) }}</span>
              </div>
              <p class="appeal-reason">{{ appeal.reason }}</p>
            </div>
            <div class="appeal-actions">
              <button @click="approveAppeal(appeal)" class="approve-btn">同意</button>
              <button @click="rejectAppeal(appeal)" class="reject-btn">拒绝</button>
            </div>
          </div>
        </div>
        
        <div class="modal-actions">
          <button @click="showAppealsPanel = false" class="cancel-btn">关闭</button>
        </div>
      </div>
    </div>

    <div v-if="showConfirmDissolve" class="modal-overlay" @click.self="showConfirmDissolve = false">
      <div class="modal-content confirm-modal">
        <h3>确认解散房间？</h3>
        <p>此操作不可逆。解散后所有用户将被踢出，房间记录将被删除。</p>
        <div class="modal-actions">
          <button @click="showConfirmDissolve = false" class="cancel-btn">取消</button>
          <button @click="dissolveRoom" class="danger-btn">确认解散</button>
        </div>
      </div>
    </div>

    <div v-if="showBanConfirm" class="modal-overlay" @click.self="showBanConfirm = false">
      <div class="modal-content confirm-modal">
        <h3>确认封禁 {{ banTarget?.username }}？</h3>
        <p>封禁后该用户将无法再加入此房间，除非您手动解禁。</p>
        <div class="form-group">
          <label>封禁原因（可选）</label>
          <input 
            type="text" 
            v-model="banReason" 
            placeholder="请输入封禁原因..."
          />
        </div>
        <div class="modal-actions">
          <button @click="showBanConfirm = false" class="cancel-btn">取消</button>
          <button @click="confirmBan" class="danger-btn">确认封禁</button>
        </div>
      </div>
    </div>

    <div v-if="showShareDialog" class="modal-overlay" @click.self="showShareDialog = false">
      <div class="modal-content share-modal">
        <div class="modal-header">
          <h3>分享作品到社区</h3>
          <button @click="showShareDialog = false" class="close-btn">×</button>
        </div>

        <div class="share-preview">
          <h4>作品预览</h4>
          <div class="preview-wrapper">
            <canvas ref="sharePreviewCanvas" class="share-preview-canvas"></canvas>
          </div>
        </div>

        <div class="share-info">
          <div class="info-item" :class="{ warning: room?.isPrivate }">
            <span class="label">私密模式:</span>
            <span class="value">
              <span v-if="room?.isPrivate" class="warning-text">已开启 (需要关闭才能分享)</span>
              <span v-else class="success-text">已关闭</span>
            </span>
          </div>
          <div class="info-item" v-if="isShared">
            <span class="label">分享状态:</span>
            <span class="value success-text">已分享到社区</span>
          </div>
        </div>

        <div v-if="sharingStatus" class="status-message" :class="sharingStatusType">
          {{ sharingStatus }}
        </div>

        <div class="modal-actions share-actions">
          <button v-if="room?.isPrivate" @click="togglePrivateFromShare" class="toggle-private-btn">
            关闭私密模式
          </button>
          <button 
            v-if="!isShared && !room?.isPrivate" 
            @click="shareToCommunity" 
            class="confirm-btn share-confirm-btn"
          >
            <span class="icon">🚀</span>
            分享到社区
          </button>
          <button v-if="isShared" @click="goToGallery" class="gallery-btn">
            <span class="icon">🎨</span>
            查看分享页面
          </button>
          <button @click="showShareDialog = false" class="cancel-btn">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'
import { io } from 'socket.io-client'

export default {
  name: 'GameRoom',
  data() {
    return {
      currentUser: null,
      room: null,
      pixels: [],
      selectedColor: '#333333',
      selectedShape: 'rounded',
      isMouseDown: false,
      canvas: null,
      ctx: null,
      gap: 2,
      borderRadius: 4,
      socket: null,
      syncInterval: null,
      lastPixelsHash: '',
      playerColors: {},
      pixelCounts: {},
      isOwner: false,
      canDownload: true,
      showRoomSettings: false,
      showAppealsPanel: false,
      showConfirmDissolve: false,
      showBanConfirm: false,
      pendingAppeals: [],
      banTarget: null,
      banReason: '',
      showShareDialog: false,
      isShared: false,
      artworkId: null,
      sharingStatus: ''
    }
  },
  computed: {
    presetColors() {
      return [
        '#000000', '#FFFFFF', '#FF0000', '#00FF00', '#0000FF',
        '#FFFF00', '#FF00FF', '#00FFFF', '#FFA500', '#800080',
        '#008000', '#FFC0CB', '#A52A2A', '#808080', '#000080'
      ]
    },
    shapeName() {
      const names = {
        square: '方形',
        circle: '圆形',
        rounded: '圆角',
        diamond: '菱形'
      }
      return names[this.selectedShape] || '圆角'
    },
    toolPreviewStyle() {
      return {
        backgroundColor: this.selectedColor
      }
    },
    sharingStatusType() {
      if (this.sharingStatus.includes('成功') || this.sharingStatus.includes('已')) {
        return 'success'
      } else if (this.sharingStatus.includes('失败') || this.sharingStatus.includes('错误')) {
        return 'error'
      }
      return 'info'
    }
  },
  watch: {
    showShareDialog(newVal) {
      if (newVal) {
        this.$nextTick(() => {
          this.loadShareStatus()
          this.renderSharePreview()
        })
      }
    }
  },
  async mounted() {
    const registeredUser = localStorage.getItem('user')
    const guestUser = localStorage.getItem('guestUser')
    
    if (registeredUser) {
      this.currentUser = JSON.parse(registeredUser)
    } else if (guestUser) {
      this.currentUser = JSON.parse(guestUser)
    }
    
    if (!this.currentUser) {
      alert('请先加入房间')
      this.$router.push('/rooms')
      return
    }
    
    await this.loadRoom()
    this.initPlayerColors()
    this.initCanvas()
    this.connectWebSocket()
    this.startSyncInterval()
  },
  beforeUnmount() {
    if (this.syncInterval) {
      clearInterval(this.syncInterval)
    }
    if (this.socket) {
      this.socket.emit('leave', {
        roomId: this.$route.params.id,
        userId: this.currentUser?.id
      })
      this.socket.disconnect()
    }
  },
  methods: {
    getPlayerColor(playerId) {
      return this.playerColors[playerId] || '#667eea'
    },
    initPlayerColors() {
      const colors = [
        '#667eea', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6'
      ]
      if (this.room?.players) {
        this.room.players.forEach((player, index) => {
          this.playerColors[player.id] = colors[index % colors.length]
        })
      }
    },
    async loadRoom() {
      try {
        const roomId = this.$route.params.id
        const response = await axios.get(`/api/rooms/${roomId}?userId=${this.currentUser.id}`)
        this.room = response.data
        
        this.isOwner = String(this.room.creatorId) === String(this.currentUser.id)
        this.canDownload = this.isOwner || !this.room.isDownloadRestricted
        
        if (this.isOwner) {
          await this.loadPendingAppeals()
        }
        
        const totalPixels = this.room.width * this.room.height
        if (!this.room.pixels || this.room.pixels.length < totalPixels) {
          this.pixels = []
          for (let i = 0; i < totalPixels; i++) {
            this.pixels.push({
              color: '#e8e8e8',
              shape: 'rounded',
              modifiedAt: 0,
              modifiedBy: null
            })
          }
        } else {
          this.pixels = this.room.pixels.map(pixel => ({
            color: pixel.color || '#e8e8e8',
            shape: pixel.shape || 'rounded',
            modifiedAt: pixel.modifiedAt || 0,
            modifiedBy: pixel.modifiedBy || null
          }))
        }
      } catch (err) {
        console.error('加载房间失败:', err)
        const message = err.response?.data?.message || '加载房间失败'
        alert(message)
        this.$router.push('/rooms')
      }
    },
    initCanvas() {
      this.$nextTick(() => {
        this.canvas = this.$refs.canvas
        if (!this.canvas || !this.room) return
        
        this.ctx = this.canvas.getContext('2d')
        
        const pixelSize = this.room.pixelSize
        const totalGap = (this.gap * 2)
        
        this.canvas.width = this.room.width * (pixelSize + this.gap) + totalGap
        this.canvas.height = this.room.height * (pixelSize + this.gap) + totalGap
        
        this.drawCanvas()
      })
    },
    drawCanvas() {
      if (!this.ctx || !this.room) return
      
      const pixelSize = this.room.pixelSize
      this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height)
      
      for (let y = 0; y < this.room.height; y++) {
        for (let x = 0; x < this.room.width; x++) {
          const index = y * this.room.width + x
          const pixel = this.pixels[index] || { color: '#e8e8e8', shape: 'rounded' }
          
          const px = this.gap + x * (pixelSize + this.gap)
          const py = this.gap + y * (pixelSize + this.gap)
          
          this.drawPixel(px, py, pixelSize, pixel.color, pixel.shape)
        }
      }
    },
    drawPixel(x, y, size, color, shape) {
      this.ctx.fillStyle = color
      this.ctx.strokeStyle = 'rgba(0, 0, 0, 0.1)'
      this.ctx.lineWidth = 1
      
      switch (shape) {
        case 'square':
          this.ctx.fillRect(x, y, size, size)
          this.ctx.strokeRect(x, y, size, size)
          break
          
        case 'circle':
          this.ctx.beginPath()
          this.ctx.arc(x + size / 2, y + size / 2, size / 2, 0, Math.PI * 2)
          this.ctx.fill()
          this.ctx.stroke()
          break
          
        case 'rounded':
          const radius = Math.min(this.borderRadius, size / 4)
          this.ctx.beginPath()
          this.ctx.moveTo(x + radius, y)
          this.ctx.lineTo(x + size - radius, y)
          this.ctx.quadraticCurveTo(x + size, y, x + size, y + radius)
          this.ctx.lineTo(x + size, y + size - radius)
          this.ctx.quadraticCurveTo(x + size, y + size, x + size - radius, y + size)
          this.ctx.lineTo(x + radius, y + size)
          this.ctx.quadraticCurveTo(x, y + size, x, y + size - radius)
          this.ctx.lineTo(x, y + radius)
          this.ctx.quadraticCurveTo(x, y, x + radius, y)
          this.ctx.closePath()
          this.ctx.fill()
          this.ctx.stroke()
          break
          
        case 'diamond':
          this.ctx.beginPath()
          this.ctx.moveTo(x + size / 2, y)
          this.ctx.lineTo(x + size, y + size / 2)
          this.ctx.lineTo(x + size / 2, y + size)
          this.ctx.lineTo(x, y + size / 2)
          this.ctx.closePath()
          this.ctx.fill()
          this.ctx.stroke()
          break
      }
    },
    getPixelAtEvent(event) {
      if (!this.canvas || !this.room) return null
      
      const rect = this.canvas.getBoundingClientRect()
      const scaleX = this.canvas.width / rect.width
      const scaleY = this.canvas.height / rect.height
      
      const clickX = (event.clientX - rect.left) * scaleX
      const clickY = (event.clientY - rect.top) * scaleY
      
      const pixelSize = this.room.pixelSize
      const totalSize = pixelSize + this.gap
      
      const x = Math.floor((clickX - this.gap) / totalSize)
      const y = Math.floor((clickY - this.gap) / totalSize)
      
      if (x >= 0 && x < this.room.width && y >= 0 && y < this.room.height) {
        return { x, y, index: y * this.room.width + x }
      }
      
      return null
    },
    handleCanvasClick(event) {
      this.paintPixel(event)
    },
    handleCanvasMove(event) {
      if (this.isMouseDown) {
        this.paintPixel(event)
      }
    },
    paintPixel(event) {
      const pixel = this.getPixelAtEvent(event)
      if (!pixel) return
      
      const oldColor = this.pixels[pixel.index]?.color
      const oldShape = this.pixels[pixel.index]?.shape
      
      const timestamp = Date.now()
      this.pixels[pixel.index] = {
        color: this.selectedColor,
        shape: this.selectedShape,
        modifiedAt: timestamp,
        modifiedBy: this.currentUser?.id
      }
      
      if (oldColor !== this.selectedColor || oldShape !== this.selectedShape) {
        this.sendPixelUpdate(pixel.index, timestamp)
        
        if (this.currentUser?.id) {
          const userId = String(this.currentUser.id)
          const currentCount = this.pixelCounts[userId] || 0
          this.pixelCounts = {
            ...this.pixelCounts,
            [userId]: currentCount + 1
          }
        }
      }
      
      this.drawCanvas()
    },
    connectWebSocket() {
      const protocol = window.location.protocol === 'https:' ? 'https' : 'http'
      const host = window.location.hostname
      const wsPort = '5000'
      const roomId = this.$route.params.id
      const userId = this.currentUser.id
      
      const socketUrl = `${protocol}://${host}:${wsPort}`
      
      this.socket = io(socketUrl, {
        transports: ['websocket', 'polling'],
        reconnection: true,
        reconnectionDelay: 1000,
        reconnectionDelayMax: 5000
      })
      
      this.socket.on('connect', () => {
        console.log('Socket.IO连接成功')
        this.socket.emit('join', {
          roomId: roomId,
          userId: userId
        })
      })
      
      this.socket.on('disconnect', () => {
        console.log('Socket.IO连接已断开')
      })
      
      this.socket.on('sync', (data) => {
        if (data.pixels) {
          this.pixels = [...data.pixels]
          this.drawCanvas()
        }
        if (data.players) {
          this.room.players = [...data.players]
          this.initPlayerColors()
        }
        if (data.pixelCounts) {
          this.pixelCounts = { ...data.pixelCounts }
        }
      })
      
      this.socket.on('pixel_update', (data) => {
        if (data.pixelIndex !== undefined && data.pixel) {
          const currentPixel = this.pixels[data.pixelIndex]
          const currentTimestamp = currentPixel?.modifiedAt || 0
          const newTimestamp = data.pixel?.modifiedAt || 0
          
          if (newTimestamp >= currentTimestamp) {
            this.pixels[data.pixelIndex] = { ...data.pixel }
            this.drawCanvas()
          }
        }
      })
      
      this.socket.on('pixel_count_update', (data) => {
        if (data.userId !== undefined && data.count !== undefined) {
          this.pixelCounts = {
            ...this.pixelCounts,
            [data.userId]: data.count
          }
        }
      })
      
      this.socket.on('user_joined', (data) => {
        if (data.player) {
          const exists = this.room.players.some(p => p.id === data.player.id)
          if (!exists) {
            this.room.players.push(data.player)
            this.initPlayerColors()
          }
        }
      })
      
      this.socket.on('user_left', (data) => {
        if (data.userId) {
          this.room.players = this.room.players.filter(p => p.id !== data.userId)
          this.initPlayerColors()
        }
      })
      
      this.socket.on('room_settings_update', (data) => {
        if (data.isDownloadRestricted !== undefined) {
          this.room.isDownloadRestricted = data.isDownloadRestricted
          this.canDownload = this.isOwner || !this.room.isDownloadRestricted
        }
        if (data.isPrivate !== undefined) {
          this.room.isPrivate = data.isPrivate
        }
      })
      
      this.socket.on('room_dissolved', (data) => {
        alert('房间已被房主解散')
        this.$router.push('/rooms')
      })
      
      this.socket.on('user_kicked', (data) => {
        if (data.userId === String(this.currentUser.id)) {
          let message = '您已被房主踢出房间'
          if (data.reason) {
            message += `\n原因: ${data.reason}`
          }
          alert(message)
          this.leaveRoom()
        }
      })
      
      this.socket.on('connect_error', (error) => {
        console.error('Socket.IO连接错误:', error)
      })
    },
    sendPixelUpdate(pixelIndex, timestamp) {
      if (this.socket && this.socket.connected) {
        this.socket.emit('pixel_update', {
          roomId: this.$route.params.id,
          pixelIndex: pixelIndex,
          pixel: this.pixels[pixelIndex],
          timestamp: timestamp,
          userId: this.currentUser?.id
        })
      }
    },
    startSyncInterval() {
      this.syncInterval = setInterval(() => {
        this.syncWithServer()
      }, 1000)
    },
    async syncWithServer() {
      try {
        const roomId = this.$route.params.id
        
        const response = await axios.get(`/api/rooms/${roomId}/state`)
        const serverState = response.data
        
        if (serverState.pixels && serverState.pixels.length === this.pixels.length) {
          let hasChanges = false
          
          for (let i = 0; i < this.pixels.length; i++) {
            const localPixel = this.pixels[i]
            const serverPixel = serverState.pixels[i]
            
            const localTimestamp = localPixel?.modifiedAt || 0
            const serverTimestamp = serverPixel?.modifiedAt || 0
            
            if (serverTimestamp > localTimestamp) {
              this.pixels[i] = { ...serverPixel }
              hasChanges = true
            }
          }
          
          if (hasChanges) {
            this.drawCanvas()
          }
        }
        
        if (serverState.pixelCounts) {
          this.pixelCounts = { ...serverState.pixelCounts }
        }
        
        if (serverState.players) {
          this.room.players = [...serverState.players]
          this.initPlayerColors()
        }
        
        let hasLocalUpdates = false
        for (let i = 0; i < this.pixels.length; i++) {
          const localPixel = this.pixels[i]
          const serverPixel = serverState.pixels?.[i]
          
          const localTimestamp = localPixel?.modifiedAt || 0
          const serverTimestamp = serverPixel?.modifiedAt || 0
          
          if (localTimestamp > serverTimestamp) {
            hasLocalUpdates = true
            break
          }
        }
        
        if (hasLocalUpdates) {
          console.log(`[Sync] Pushing local updates to server via HTTP`)
          const syncResponse = await axios.put(`/api/rooms/${roomId}/sync`, {
            pixels: this.pixels,
            userId: this.currentUser?.id
          })
          
          if (syncResponse.data && syncResponse.data.updatedCount > 0) {
            console.log(`[Sync] Server updated ${syncResponse.data.updatedCount} pixels`)
          }
        }
        
        this.lastPixelsHash = JSON.stringify(this.pixels)
        
      } catch (err) {
        console.error('同步失败:', err)
      }
    },
    async leaveRoom() {
      try {
        const roomId = this.$route.params.id
        await axios.post(`/api/rooms/${roomId}/leave`, {
          userId: this.currentUser.id
        })
      } catch (err) {
        console.error('离开房间失败:', err)
      }
      
      if (this.syncInterval) {
        clearInterval(this.syncInterval)
      }
      if (this.socket) {
        this.socket.emit('leave', {
          roomId: this.$route.params.id,
          userId: this.currentUser?.id
        })
        this.socket.disconnect()
      }
      
      this.$router.push('/rooms')
    },
    async exportJSON() {
      try {
        const roomId = this.$route.params.id
        const response = await axios.get(`/api/rooms/${roomId}/export/json`)
        
        const exportData = response.data
        const blob = new Blob([JSON.stringify(exportData, null, 2)], { type: 'application/json' })
        const url = URL.createObjectURL(blob)
        
        const link = document.createElement('a')
        link.href = url
        link.download = `${this.room?.name || 'pixel-art'}_${Date.now()}.json`
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        URL.revokeObjectURL(url)
        
        console.log('JSON导出成功')
      } catch (err) {
        console.error('JSON导出失败:', err)
        alert('导出失败: ' + (err.response?.data?.message || err.message))
      }
    },
    triggerImport() {
      this.$refs.importFileInput.click()
    },
    async importJSON(event) {
      const file = event.target.files[0]
      if (!file) return
      
      try {
        const text = await file.text()
        const data = JSON.parse(text)
        
        if (!data.pixels || !Array.isArray(data.pixels)) {
          throw new Error('无效的JSON格式: 缺少pixels数组')
        }
        
        const roomId = this.$route.params.id
        const response = await axios.post(`/api/rooms/${roomId}/import/json`, {
          ...data,
          userId: this.currentUser?.id
        })
        
        this.pixels = data.pixels.map(pixel => ({
          color: pixel.color,
          shape: pixel.shape,
          modifiedAt: Date.now(),
          modifiedBy: this.currentUser?.id
        }))
        
        this.lastPixelsHash = JSON.stringify(this.pixels)
        this.drawCanvas()
        
        alert(`导入成功! 共导入 ${response.data.importedCount} 个像素`)
        console.log('JSON导入成功:', response.data)
      } catch (err) {
        console.error('JSON导入失败:', err)
        alert('导入失败: ' + (err.response?.data?.message || err.message))
      } finally {
        event.target.value = ''
      }
    },
    exportImage() {
      if (!this.canvas || !this.room) return
      
      const exportCanvas = document.createElement('canvas')
      const ctx = exportCanvas.getContext('2d')
      
      const pixelSize = this.room.pixelSize
      const gap = this.gap
      const totalGap = gap * 2
      
      exportCanvas.width = this.room.width * (pixelSize + gap) + totalGap
      exportCanvas.height = this.room.height * (pixelSize + gap) + totalGap
      
      ctx.clearRect(0, 0, exportCanvas.width, exportCanvas.height)
      
      for (let y = 0; y < this.room.height; y++) {
        for (let x = 0; x < this.room.width; x++) {
          const index = y * this.room.width + x
          const pixel = this.pixels[index] || { color: '#e8e8e8', shape: 'rounded' }
          
          const px = gap + x * (pixelSize + gap)
          const py = gap + y * (pixelSize + gap)
          
          this.drawPixelToContext(ctx, px, py, pixelSize, pixel.color, pixel.shape)
        }
      }
      
      exportCanvas.toBlob((blob) => {
        const url = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = url
        link.download = `${this.room?.name || 'pixel-art'}_${Date.now()}.png`
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        URL.revokeObjectURL(url)
        
        console.log('图片导出成功')
      }, 'image/png')
    },
    drawPixelToContext(ctx, x, y, size, color, shape) {
      ctx.fillStyle = color
      ctx.strokeStyle = 'rgba(0, 0, 0, 0.1)'
      ctx.lineWidth = 1
      
      const borderRadius = this.borderRadius
      
      switch (shape) {
        case 'square':
          ctx.fillRect(x, y, size, size)
          ctx.strokeRect(x, y, size, size)
          break
          
        case 'circle':
          ctx.beginPath()
          ctx.arc(x + size / 2, y + size / 2, size / 2, 0, Math.PI * 2)
          ctx.fill()
          ctx.stroke()
          break
          
        case 'rounded':
          const radius = Math.min(borderRadius, size / 4)
          ctx.beginPath()
          ctx.moveTo(x + radius, y)
          ctx.lineTo(x + size - radius, y)
          ctx.quadraticCurveTo(x + size, y, x + size, y + radius)
          ctx.lineTo(x + size, y + size - radius)
          ctx.quadraticCurveTo(x + size, y + size, x + size - radius, y + size)
          ctx.lineTo(x + radius, y + size)
          ctx.quadraticCurveTo(x, y + size, x, y + size - radius)
          ctx.lineTo(x, y + radius)
          ctx.quadraticCurveTo(x, y, x + radius, y)
          ctx.closePath()
          ctx.fill()
          ctx.stroke()
          break
          
        case 'diamond':
          ctx.beginPath()
          ctx.moveTo(x + size / 2, y)
          ctx.lineTo(x + size, y + size / 2)
          ctx.lineTo(x + size / 2, y + size)
          ctx.lineTo(x, y + size / 2)
          ctx.closePath()
          ctx.fill()
          ctx.stroke()
          break
      }
    },
    async kickUser(player) {
      if (!confirm(`确定要踢出用户 ${player.username} 吗？`)) {
        return
      }
      
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/kick`, {
          operatorId: this.currentUser.id,
          targetUserId: player.id
        })
        
        if (response.data.success) {
          alert(`用户 ${player.username} 已被踢出房间`)
        }
      } catch (err) {
        console.error('踢出用户失败:', err)
        alert('踢出用户失败: ' + (err.response?.data?.message || err.message))
      }
    },
    banUser(player) {
      this.banTarget = player
      this.banReason = ''
      this.showBanConfirm = true
    },
    async confirmBan() {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/ban`, {
          operatorId: this.currentUser.id,
          targetUserId: this.banTarget.id,
          reason: this.banReason
        })
        
        if (response.data.success) {
          alert(`用户 ${this.banTarget.username} 已被封禁`)
        }
      } catch (err) {
        console.error('封禁用户失败:', err)
        alert('封禁用户失败: ' + (err.response?.data?.message || err.message))
      } finally {
        this.showBanConfirm = false
        this.banTarget = null
        this.banReason = ''
      }
    },
    async togglePrivate() {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/private`, {
          operatorId: this.currentUser.id
        })
        
        if (response.data.success) {
          this.room.isPrivate = response.data.isPrivate
        }
      } catch (err) {
        console.error('切换私密房间失败:', err)
        alert('切换私密房间失败: ' + (err.response?.data?.message || err.message))
      }
    },
    async toggleDownloadRestriction() {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/download-restriction`, {
          operatorId: this.currentUser.id
        })
        
        if (response.data.success) {
          this.room.isDownloadRestricted = response.data.isDownloadRestricted
          this.canDownload = this.isOwner || !this.room.isDownloadRestricted
        }
      } catch (err) {
        console.error('切换下载限制失败:', err)
        alert('切换下载限制失败: ' + (err.response?.data?.message || err.message))
      }
    },
    confirmDissolve() {
      this.showConfirmDissolve = true
    },
    async dissolveRoom() {
      if (!confirm('确定要解散房间吗？此操作不可逆！')) {
        return
      }
      
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/dissolve`, {
          operatorId: this.currentUser.id
        })
        
        if (response.data.success) {
          alert('房间已解散')
          this.$router.push('/rooms')
        }
      } catch (err) {
        console.error('解散房间失败:', err)
        alert('解散房间失败: ' + (err.response?.data?.message || err.message))
      } finally {
        this.showConfirmDissolve = false
      }
    },
    async loadPendingAppeals() {
      if (!this.isOwner) return
      
      try {
        const response = await axios.get(`/api/rooms/${this.$route.params.id}/appeals/pending`, {
          params: { operatorId: this.currentUser.id }
        })
        
        if (response.data.success) {
          this.pendingAppeals = response.data.appeals || []
        }
      } catch (err) {
        console.error('加载申诉失败:', err)
      }
      
      this.showAppealsPanel = true
    },
    async approveAppeal(appeal) {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/appeals/${appeal.id}/handle`, {
          operatorId: this.currentUser.id,
          action: 'approved'
        })
        
        if (response.data.success) {
          alert('已同意该申诉，用户可以重新加入房间')
          this.pendingAppeals = this.pendingAppeals.filter(a => a.id !== appeal.id)
        }
      } catch (err) {
        console.error('处理申诉失败:', err)
        alert('处理申诉失败: ' + (err.response?.data?.message || err.message))
      }
    },
    async rejectAppeal(appeal) {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/appeals/${appeal.id}/handle`, {
          operatorId: this.currentUser.id,
          action: 'rejected'
        })
        
        if (response.data.success) {
          alert('已拒绝该申诉')
          this.pendingAppeals = this.pendingAppeals.filter(a => a.id !== appeal.id)
        }
      } catch (err) {
        console.error('处理申诉失败:', err)
        alert('处理申诉失败: ' + (err.response?.data?.message || err.message))
      }
    },
    formatTime(isoString) {
      if (!isoString) return ''
      const date = new Date(isoString)
      return date.toLocaleString('zh-CN', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
      })
    },
    async loadShareStatus() {
      try {
        const response = await axios.get(`/api/rooms/${this.$route.params.id}/share-status`)
        this.isShared = response.data.isShared
        this.artworkId = response.data.artworkId || null
      } catch (err) {
        console.error('加载分享状态失败:', err)
      }
    },
    renderSharePreview() {
      const canvas = this.$refs.sharePreviewCanvas
      if (!canvas || !this.room) return
      
      const ctx = canvas.getContext('2d')
      const pixelSize = 10
      const gap = 1
      const borderRadius = 2
      
      canvas.width = this.room.width * (pixelSize + gap) + gap * 2
      canvas.height = this.room.height * (pixelSize + gap) + gap * 2
      
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      
      for (let y = 0; y < this.room.height; y++) {
        for (let x = 0; x < this.room.width; x++) {
          const index = y * this.room.width + x
          const pixel = this.pixels[index] || { color: '#e8e8e8', shape: 'rounded' }
          
          const px = gap + x * (pixelSize + gap)
          const py = gap + y * (pixelSize + gap)
          
          this.drawPixelToCanvas(ctx, px, py, pixelSize, pixel.color, pixel.shape, borderRadius)
        }
      }
    },
    drawPixelToCanvas(ctx, x, y, size, color, shape, borderRadius) {
      ctx.fillStyle = color
      ctx.strokeStyle = 'rgba(0, 0, 0, 0.1)'
      ctx.lineWidth = 1
      
      switch (shape) {
        case 'square':
          ctx.fillRect(x, y, size, size)
          ctx.strokeRect(x, y, size, size)
          break
        case 'circle':
          ctx.beginPath()
          ctx.arc(x + size / 2, y + size / 2, size / 2, 0, Math.PI * 2)
          ctx.fill()
          ctx.stroke()
          break
        case 'rounded':
          const radius = Math.min(borderRadius, size / 4)
          ctx.beginPath()
          ctx.moveTo(x + radius, y)
          ctx.lineTo(x + size - radius, y)
          ctx.quadraticCurveTo(x + size, y, x + size, y + radius)
          ctx.lineTo(x + size, y + size - radius)
          ctx.quadraticCurveTo(x + size, y + size, x + size - radius, y + size)
          ctx.lineTo(x + radius, y + size)
          ctx.quadraticCurveTo(x, y + size, x, y + size - radius)
          ctx.lineTo(x, y + radius)
          ctx.quadraticCurveTo(x, y, x + radius, y)
          ctx.closePath()
          ctx.fill()
          ctx.stroke()
          break
        case 'diamond':
          ctx.beginPath()
          ctx.moveTo(x + size / 2, y)
          ctx.lineTo(x + size, y + size / 2)
          ctx.lineTo(x + size / 2, y + size)
          ctx.lineTo(x, y + size / 2)
          ctx.closePath()
          ctx.fill()
          ctx.stroke()
          break
      }
    },
    generateThumbnail() {
      const canvas = this.$refs.sharePreviewCanvas
      if (!canvas) return null
      return canvas.toDataURL('image/png')
    },
    async shareToCommunity() {
      if (this.room?.isPrivate) {
        this.sharingStatus = '请先关闭私密模式再分享作品'
        return
      }
      
      try {
        const thumbnail = this.generateThumbnail()
        
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/share`, {
          userId: this.currentUser.id,
          thumbnail: thumbnail
        })
        
        if (response.data.success) {
          this.sharingStatus = '作品已成功分享到社区！'
          this.isShared = true
          this.artworkId = response.data.artwork.id
        }
      } catch (err) {
        console.error('分享失败:', err)
        const message = err.response?.data?.message || '分享失败'
        this.sharingStatus = message
        
        if (err.response?.data?.existingArtwork) {
          this.isShared = true
          this.artworkId = err.response.data.existingArtwork.id
        }
      }
    },
    async togglePrivateFromShare() {
      try {
        const response = await axios.post(`/api/rooms/${this.$route.params.id}/private`, {
          operatorId: this.currentUser.id
        })
        
        if (response.data.success) {
          this.room.isPrivate = response.data.isPrivate
          if (this.socket) {
            this.socket.emit('room_settings_update', {
              roomId: this.$route.params.id,
              isPrivate: response.data.isPrivate
            })
          }
          this.sharingStatus = response.data.isPrivate ? '私密模式已开启' : '私密模式已关闭'
        }
      } catch (err) {
        console.error('切换私密模式失败:', err)
        this.sharingStatus = '切换私密模式失败: ' + (err.response?.data?.message || err.message)
      }
    },
    goToGallery() {
      this.$router.push('/share')
    }
  }
}
</script>

<style scoped>
.game-room-container {
  min-height: 100vh;
  background: #f5f5f5;
  display: flex;
  flex-direction: column;
}

.header {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  padding: 15px 30px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-shrink: 0;
}

.room-info {
  display: flex;
  align-items: center;
  gap: 20px;
}

.room-info h1 {
  margin: 0;
  font-size: 22px;
}

.room-size {
  background: rgba(255, 255, 255, 0.2);
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 14px;
}

.actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.action-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
  font-size: 14px;
}

.action-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: translateY(-1px);
}

.leave-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.3s;
}

.leave-btn:hover {
  background: rgba(255, 255, 255, 0.3);
  transform: translateY(-1px);
}

.main-content {
  display: flex;
  flex: 1;
  overflow: hidden;
}

.canvas-wrapper {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  padding: 20px;
  overflow: auto;
  background: #e8e8e8;
}

.pixel-canvas {
  cursor: crosshair;
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.15);
  max-width: 100%;
  max-height: 100%;
}

.toolbar {
  width: 280px;
  background: white;
  border-left: 1px solid #e0e0e0;
  padding: 20px;
  overflow-y: auto;
  flex-shrink: 0;
}

.tool-section {
  margin-bottom: 30px;
}

.tool-section h3 {
  margin: 0 0 15px 0;
  color: #333;
  font-size: 16px;
  border-bottom: 2px solid #f0f0f0;
  padding-bottom: 8px;
}

.user-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.user-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px;
  background: #f9f9f9;
  border-radius: 8px;
  transition: background 0.2s;
}

.user-item.active {
  background: #f0f4ff;
  border: 1px solid #667eea;
}

.user-color {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  flex-shrink: 0;
}

.user-item .username {
  font-size: 14px;
  color: #333;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.user-item .pixel-count {
  font-size: 12px;
  color: #666;
  background: #e8e8e8;
  padding: 2px 8px;
  border-radius: 10px;
  font-weight: 600;
  flex-shrink: 0;
}

.user-item.active .pixel-count {
  background: rgba(102, 126, 234, 0.2);
  color: #667eea;
}

.user-item .you {
  color: #667eea;
  font-size: 12px;
  flex-shrink: 0;
}

.color-picker {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 8px;
  margin-bottom: 15px;
}

.color-swatch {
  width: 100%;
  padding-bottom: 100%;
  border-radius: 6px;
  cursor: pointer;
  border: 2px solid transparent;
  transition: transform 0.2s, border-color 0.2s;
}

.color-swatch.active {
  border-color: #333;
  transform: scale(1.1);
}

.color-swatch:hover {
  transform: scale(1.05);
}

.custom-color {
  display: flex;
  align-items: center;
  gap: 10px;
}

.custom-color label {
  font-size: 14px;
  color: #666;
}

.custom-color input[type="color"] {
  width: 50px;
  height: 30px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.shape-options {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 10px;
}

.shape-options button {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  padding: 15px;
  border: 2px solid #e0e0e0;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
}

.shape-options button.active {
  border-color: #667eea;
  background: #f0f4ff;
}

.shape-options button:hover {
  border-color: #667eea;
}

.shape-options button span {
  font-size: 13px;
  color: #333;
}

.shape-preview {
  width: 24px;
  height: 24px;
  background: #667eea;
}

.shape-preview.square {
  border-radius: 2px;
}

.shape-preview.circle {
  border-radius: 50%;
}

.shape-preview.rounded {
  border-radius: 6px;
}

.shape-preview.diamond {
  transform: rotate(45deg) scale(0.7);
}

.current-tool {
  display: flex;
  align-items: center;
  gap: 15px;
  padding: 15px;
  background: #f9f9f9;
  border-radius: 8px;
}

.tool-preview {
  width: 40px;
  height: 40px;
  border-radius: 8px;
  flex-shrink: 0;
}

.current-tool span {
  font-size: 14px;
  color: #666;
}

.owner-badge {
  background: linear-gradient(135deg, #ff6b6b 0%, #ee5a6f 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.private-badge {
  background: linear-gradient(135deg, #ffa726 0%, #ff9800 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.restricted-badge {
  background: linear-gradient(135deg, #9c27b0 0%, #7b1fa2 100%);
  color: white;
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 600;
}

.settings-btn {
  background: rgba(255, 255, 255, 0.25);
  border: 1px solid rgba(255, 255, 255, 0.4);
}

.action-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  transform: none !important;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
  border-bottom: 2px solid #f0f0f0;
  padding-bottom: 8px;
}

.section-header h3 {
  margin: 0;
  border-bottom: none;
  padding-bottom: 0;
}

.owner-actions {
  display: flex;
  gap: 5px;
}

.appeals-btn {
  background: none;
  border: none;
  padding: 4px 8px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  position: relative;
  transition: background 0.2s;
}

.appeals-btn:hover {
  background: #f0f0f0;
}

.appeals-btn .badge {
  position: absolute;
  top: -5px;
  right: -5px;
  background: #ff4757;
  color: white;
  font-size: 10px;
  padding: 2px 6px;
  border-radius: 10px;
  min-width: 16px;
  text-align: center;
}

.user-item .user-actions {
  display: flex;
  gap: 5px;
  flex-shrink: 0;
}

.action-icon {
  background: none;
  border: none;
  padding: 2px 6px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.2s;
}

.action-icon:hover {
  background: #e0e0e0;
}

.action-icon.ban:hover {
  background: #ffebee;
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
  max-width: 500px;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.2);
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  padding-bottom: 15px;
  border-bottom: 1px solid #e0e0e0;
}

.modal-header h3 {
  margin: 0;
  color: #333;
  font-size: 20px;
}

.close-btn {
  background: none;
  border: none;
  font-size: 28px;
  color: #999;
  cursor: pointer;
  line-height: 1;
  padding: 0;
  transition: color 0.2s;
}

.close-btn:hover {
  color: #333;
}

.settings-modal {
  max-width: 450px;
}

.settings-section {
  margin-bottom: 20px;
}

.setting-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  background: #f9f9f9;
  border-radius: 8px;
  margin-bottom: 10px;
}

.setting-info h4 {
  margin: 0 0 5px 0;
  color: #333;
  font-size: 15px;
}

.setting-desc {
  margin: 0;
  color: #666;
  font-size: 12px;
}

.toggle-btn {
  width: 50px;
  height: 28px;
  background: #e0e0e0;
  border: none;
  border-radius: 14px;
  position: relative;
  cursor: pointer;
  transition: background 0.3s;
  padding: 0;
}

.toggle-btn.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
}

.toggle-slider {
  position: absolute;
  top: 3px;
  left: 3px;
  width: 22px;
  height: 22px;
  background: white;
  border-radius: 50%;
  transition: left 0.3s;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.2);
}

.toggle-btn.active .toggle-slider {
  left: 25px;
}

.danger-zone {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid #e0e0e0;
}

.danger-zone h4 {
  margin: 0 0 10px 0;
  color: #d32f2f;
  font-size: 14px;
}

.danger-btn {
  background: linear-gradient(135deg, #ff4757 0%, #c0392b 100%);
  color: white;
  border: none;
  padding: 12px 24px;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  font-weight: 500;
  transition: transform 0.2s, box-shadow 0.2s;
}

.danger-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(255, 71, 87, 0.4);
}

.danger-desc {
  margin: 8px 0 0 0;
  color: #999;
  font-size: 12px;
}

.confirm-modal {
  text-align: center;
  max-width: 400px;
}

.confirm-modal h3 {
  margin: 0 0 15px 0;
  color: #333;
  font-size: 20px;
}

.confirm-modal p {
  color: #666;
  margin: 0 0 20px 0;
}

.modal-actions {
  display: flex;
  gap: 15px;
  justify-content: flex-end;
  margin-top: 20px;
}

.cancel-btn {
  padding: 10px 24px;
  border: 1px solid #e0e0e0;
  background: white;
  color: #666;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: background 0.2s;
}

.cancel-btn:hover {
  background: #f0f0f0;
}

.appeals-modal {
  max-width: 500px;
  max-height: 80vh;
  overflow-y: auto;
}

.empty-appeals {
  text-align: center;
  padding: 40px;
  color: #999;
}

.appeals-list {
  display: flex;
  flex-direction: column;
  gap: 15px;
}

.appeal-item {
  padding: 15px;
  background: #f9f9f9;
  border-radius: 8px;
  border-left: 4px solid #ffa726;
}

.appeal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 10px;
}

.appeal-user {
  font-weight: 600;
  color: #333;
  font-size: 14px;
}

.appeal-time {
  font-size: 12px;
  color: #999;
}

.appeal-reason {
  margin: 0;
  color: #666;
  font-size: 13px;
  line-height: 1.5;
}

.appeal-actions {
  display: flex;
  gap: 10px;
  margin-top: 12px;
}

.approve-btn {
  padding: 8px 16px;
  background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: transform 0.2s;
}

.approve-btn:hover {
  transform: translateY(-1px);
}

.reject-btn {
  padding: 8px 16px;
  background: linear-gradient(135deg, #e74c3c 0%, #c0392b 100%);
  color: white;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  font-size: 13px;
  transition: transform 0.2s;
}

.reject-btn:hover {
  transform: translateY(-1px);
}

.form-group {
  margin-bottom: 15px;
}

.form-group label {
  display: block;
  margin-bottom: 8px;
  color: #333;
  font-weight: 500;
  font-size: 14px;
}

.form-group input {
  width: 100%;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  transition: border-color 0.3s;
  box-sizing: border-box;
}

.form-group input:focus {
  outline: none;
  border-color: #667eea;
}

.share-btn {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%) !important;
  border: none !important;
  display: flex;
  align-items: center;
  gap: 6px;
}

.share-btn .icon {
  font-size: 16px;
}

.share-modal {
  max-width: 500px;
}

.share-preview {
  margin-bottom: 20px;
}

.share-preview h4 {
  margin: 0 0 12px 0;
  color: #333;
  font-size: 15px;
}

.preview-wrapper {
  background: #f9f9f9;
  padding: 15px;
  border-radius: 8px;
  display: flex;
  justify-content: center;
}

.share-preview-canvas {
  max-width: 100%;
  border-radius: 6px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.share-info {
  margin-bottom: 15px;
}

.info-item {
  display: flex;
  padding: 12px 15px;
  background: #f9f9f9;
  border-radius: 8px;
  margin-bottom: 10px;
}

.info-item.warning {
  background: #fff3e0;
}

.info-item .label {
  color: #666;
  font-weight: 500;
  min-width: 80px;
}

.info-item .value {
  color: #333;
}

.info-item .warning-text {
  color: #e65100;
  font-weight: 500;
}

.info-item .success-text {
  color: #2e7d32;
  font-weight: 500;
}

.status-message {
  padding: 12px 15px;
  border-radius: 8px;
  margin-bottom: 15px;
  font-size: 14px;
}

.status-message.success {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-message.error {
  background: #ffebee;
  color: #c62828;
}

.status-message.info {
  background: #e3f2fd;
  color: #1565c0;
}

.share-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.toggle-private-btn {
  padding: 12px 24px;
  background: linear-gradient(135deg, #ffa726 0%, #ff9800 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.toggle-private-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(255, 152, 0, 0.3);
}

.share-confirm-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.share-confirm-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
}

.share-confirm-btn .icon {
  font-size: 16px;
}

.gallery-btn {
  background: linear-gradient(135deg, #2ecc71 0%, #27ae60 100%);
  color: white;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.gallery-btn:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 15px rgba(46, 204, 113, 0.4);
}

.gallery-btn .icon {
  font-size: 16px;
}
</style>
