<template>
  <div class="create-room-container">
    <header class="header">
      <h1>创建房间</h1>
      <button @click="goBack" class="back-btn">返回</button>
    </header>

    <main class="main-content">
      <div class="form-section">
        <form @submit.prevent="createRoom">
          <div class="form-group">
            <label>房间名称</label>
            <input 
              type="text" 
              v-model="roomName" 
              placeholder="请输入房间名称"
              required
            />
          </div>

          <div class="form-group">
            <label>画布尺寸</label>
            <div class="size-options">
              <button 
                type="button"
                :class="{ active: selectedSize === '16x16' }"
                @click="selectedSize = '16x16'; customWidth = 16; customHeight = 16"
              >16 x 16</button>
              <button 
                type="button"
                :class="{ active: selectedSize === '32x32' }"
                @click="selectedSize = '32x32'; customWidth = 32; customHeight = 32"
              >32 x 32</button>
              <button 
                type="button"
                :class="{ active: selectedSize === '64x64' }"
                @click="selectedSize = '64x64'; customWidth = 64; customHeight = 64"
              >64 x 64</button>
              <button 
                type="button"
                :class="{ active: selectedSize === 'custom' }"
                @click="selectedSize = 'custom'"
              >自定义</button>
            </div>
          </div>

          <div v-if="selectedSize === 'custom'" class="custom-size">
            <div class="form-group">
              <label>宽度</label>
              <input 
                type="number" 
                v-model.number="customWidth" 
                :min="4" 
                :max="128"
              />
            </div>
            <div class="form-group">
              <label>高度</label>
              <input 
                type="number" 
                v-model.number="customHeight" 
                :min="4" 
                :max="128"
              />
            </div>
          </div>

          <div class="form-group">
            <label>色块大小: {{ pixelSize }}px</label>
            <input 
              type="range" 
              v-model.number="pixelSize" 
              :min="8" 
              :max="32" 
              step="4"
            />
          </div>

          <button type="submit" class="submit-btn">创建房间</button>
        </form>
      </div>

      <div class="preview-section">
        <h3>预览</h3>
        <div class="preview-container" ref="previewContainer">
          <canvas ref="previewCanvas" class="preview-canvas"></canvas>
        </div>
      </div>
    </main>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'CreateRoom',
  data() {
    return {
      user: null,
      roomName: '',
      selectedSize: '32x32',
      customWidth: 32,
      customHeight: 32,
      pixelSize: 16
    }
  },
  computed: {
    width() {
      return this.selectedSize === 'custom' ? this.customWidth : parseInt(this.selectedSize.split('x')[0])
    },
    height() {
      return this.selectedSize === 'custom' ? this.customHeight : parseInt(this.selectedSize.split('x')[1])
    }
  },
  mounted() {
    this.user = JSON.parse(localStorage.getItem('user'))
    this.$nextTick(() => {
      this.drawPreview()
    })
  },
  watch: {
    width() {
      this.$nextTick(() => {
        this.drawPreview()
      })
    },
    height() {
      this.$nextTick(() => {
        this.drawPreview()
      })
    },
    pixelSize() {
      this.$nextTick(() => {
        this.drawPreview()
      })
    }
  },
  methods: {
    drawPreview() {
      const canvas = this.$refs.previewCanvas
      if (!canvas) return

      const ctx = canvas.getContext('2d')
      const container = this.$refs.previewContainer
      
      const containerWidth = container.offsetWidth - 40
      const containerHeight = 400
      
      let scaleX = containerWidth / (this.width * this.pixelSize)
      let scaleY = containerHeight / (this.height * this.pixelSize)
      const scale = Math.min(scaleX, scaleY, 1)
      
      const actualPixelSize = this.pixelSize * scale
      const gap = 2 * scale
      const borderRadius = 4 * scale
      
      canvas.width = this.width * (actualPixelSize + gap) + gap
      canvas.height = this.height * (actualPixelSize + gap) + gap
      
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      
      for (let y = 0; y < this.height; y++) {
        for (let x = 0; x < this.width; x++) {
          const px = gap + x * (actualPixelSize + gap)
          const py = gap + y * (actualPixelSize + gap)
          
          ctx.fillStyle = '#e8e8e8'
          ctx.beginPath()
          ctx.roundRect(px, py, actualPixelSize, actualPixelSize, borderRadius)
          ctx.fill()
          
          ctx.strokeStyle = '#d0d0d0'
          ctx.lineWidth = 1
          ctx.stroke()
        }
      }
    },
    async createRoom() {
      try {
        const response = await axios.post('/api/rooms', {
          name: this.roomName,
          width: this.width,
          height: this.height,
          pixelSize: this.pixelSize,
          creatorId: this.user.id
        })
        
        if (response.data.room) {
          const roomId = response.data.room.id
          await axios.post(`/api/rooms/${roomId}/join`, {
            userId: this.user.id,
            displayName: this.user.username
          })
          this.$router.push(`/room/${roomId}`)
        }
      } catch (err) {
        alert(err.response?.data?.message || '创建房间失败')
      }
    },
    goBack() {
      this.$router.push('/rooms')
    }
  }
}
</script>

<style scoped>
.create-room-container {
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

.back-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.3s;
}

.back-btn:hover {
  background: rgba(255, 255, 255, 0.3);
}

.main-content {
  display: flex;
  gap: 40px;
  padding: 30px 40px;
}

.form-section {
  flex: 1;
  max-width: 500px;
  background: white;
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.preview-section {
  flex: 1;
  background: white;
  padding: 30px;
  border-radius: 12px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.preview-section h3 {
  margin: 0 0 20px 0;
  color: #333;
}

.preview-container {
  display: flex;
  justify-content: center;
  align-items: center;
  min-height: 400px;
  background: #fafafa;
  border-radius: 8px;
  padding: 20px;
  overflow: auto;
}

.preview-canvas {
  max-width: 100%;
}

.form-group {
  margin-bottom: 25px;
}

.form-group label {
  display: block;
  margin-bottom: 10px;
  color: #333;
  font-weight: 500;
}

.form-group input[type="text"],
.form-group input[type="number"] {
  width: 100%;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  transition: border-color 0.3s;
}

.form-group input[type="text"]:focus,
.form-group input[type="number"]:focus {
  outline: none;
  border-color: #667eea;
}

.size-options {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.size-options button {
  padding: 12px 8px;
  border: 2px solid #e0e0e0;
  background: white;
  border-radius: 8px;
  cursor: pointer;
  font-size: 14px;
  transition: all 0.2s;
}

.size-options button.active {
  border-color: #667eea;
  background: #f0f4ff;
  color: #667eea;
  font-weight: 500;
}

.size-options button:hover {
  border-color: #667eea;
}

.custom-size {
  display: flex;
  gap: 20px;
  margin-top: 15px;
}

.custom-size .form-group {
  flex: 1;
  margin-bottom: 0;
}

.form-group input[type="range"] {
  width: 100%;
  cursor: pointer;
}

.submit-btn {
  width: 100%;
  padding: 14px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.submit-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
}
</style>
