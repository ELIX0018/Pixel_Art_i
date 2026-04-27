<template>
  <div class="game-room-container">
    <header class="header">
      <div class="room-info">
        <h1>{{ room?.name }}</h1>
        <span class="room-size">{{ room?.width }} x {{ room?.height }}</span>
      </div>
      <div class="actions">
        <button @click="exportJSON" class="action-btn">导出JSON</button>
        <button @click="triggerImport" class="action-btn">导入JSON</button>
        <button @click="exportImage" class="action-btn">导出图片</button>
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
          <h3>在线用户 ({{ room?.players?.length || 0 }}/5)</h3>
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
      pixelCounts: {}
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
        const response = await axios.get(`/api/rooms/${roomId}`)
        this.room = response.data
        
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
        alert('加载房间失败')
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
</style>
