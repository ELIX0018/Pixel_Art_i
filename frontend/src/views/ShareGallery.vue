<template>
  <div class="share-gallery-container">
    <header class="header">
      <div class="header-left">
        <h1>作品分享</h1>
        <button @click="goToRooms" class="nav-btn">返回房间列表</button>
      </div>
      <div class="user-info">
        <template v-if="user">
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
        <button @click="refreshArtworks" class="refresh-btn">
          <span class="icon">🔄</span>
          刷新列表
        </button>
      </div>

      <div v-if="artworks.length === 0" class="empty-state">
        <div class="empty-icon">🎨</div>
        <h3>暂无分享作品</h3>
        <p>快来成为第一个分享作品的创作者吧！</p>
        <button v-if="user" @click="goToRooms" class="create-btn">去创作</button>
      </div>

      <div v-else class="artworks-grid">
        <div 
          v-for="artwork in artworks" 
          :key="artwork.id" 
          class="artwork-card"
        >
          <div class="artwork-preview" @click="viewArtwork(artwork)">
            <canvas 
              :ref="el => setCanvasRef(artwork.id, el)"
              class="preview-canvas"
            ></canvas>
            <div class="preview-overlay">
              <span class="view-text">点击查看</span>
            </div>
          </div>

          <div class="artwork-info" @click="viewArtwork(artwork)">
            <h3 class="artwork-name">{{ artwork.roomName }}</h3>
            <p class="creator">创作者: {{ artwork.creatorName }}</p>
          </div>

          <div class="artwork-meta">
            <div class="meta-item rating">
              <span class="stars">
                <span v-for="i in 5" :key="i" class="star" :class="{ filled: i <= Math.floor(artwork.averageRating) }">★</span>
              </span>
              <span class="rating-value">{{ artwork.averageRating || '暂无' }}</span>
              <span class="rating-count">({{ artwork.ratingCount }})</span>
            </div>
            <div class="meta-item comments">
              <span class="icon">💬</span>
              <span>{{ artwork.commentCount }}</span>
            </div>
          </div>
        </div>
      </div>
    </main>

    <div v-if="showDetail" class="modal-overlay" @click.self="closeDetail">
      <div class="modal-content detail-modal">
        <div class="modal-header">
          <h3>{{ selectedArtwork?.roomName }}</h3>
          <button @click="closeDetail" class="close-btn">×</button>
        </div>

        <div class="detail-content">
          <div class="artwork-detail-preview">
            <canvas 
              ref="detailCanvas"
              class="detail-canvas"
            ></canvas>
          </div>

          <div class="artwork-detail-info">
            <div class="info-row">
              <span class="label">创作者:</span>
              <span class="value">{{ selectedArtwork?.creatorName }}</span>
            </div>
            <div class="info-row">
              <span class="label">尺寸:</span>
              <span class="value">{{ selectedArtwork?.width }} × {{ selectedArtwork?.height }}</span>
            </div>
            <div class="info-row">
              <span class="label">分享时间:</span>
              <span class="value">{{ formatTime(selectedArtwork?.createdAt) }}</span>
            </div>
          </div>

          <div class="action-buttons">
            <button @click="goToRoom" class="enter-btn">
              <span class="icon">🎮</span>
              进入创作房间
            </button>
          </div>

          <div class="rating-section">
            <h4>评分</h4>
            <div class="rating-display">
              <div class="current-rating">
                <span class="stars-large">
                  <span 
                    v-for="i in 5" 
                    :key="i" 
                    class="star-large" 
                    :class="{ filled: i <= Math.floor(averageRating) }"
                  >★</span>
                </span>
                <span class="rating-text">{{ averageRating || '暂无评分' }}</span>
                <span class="rating-count-large">({{ ratingCount }} 人评分)</span>
              </div>

              <div class="user-rating" v-if="user">
                <span class="label">我的评分:</span>
                <div class="rating-stars">
                  <span 
                    v-for="i in 5" 
                    :key="i" 
                    class="star-clickable" 
                    :class="{ filled: i <= myRating }"
                    @click="setRating(i)"
                  >★</span>
                </div>
                <span v-if="myRating > 0" class="my-rating-text">已评 {{ myRating }} 星</span>
              </div>
              <div v-else class="login-prompt">
                <span>请先登录后再评分</span>
              </div>
            </div>
          </div>

          <div class="comments-section">
            <div class="section-header">
              <h4>评论 ({{ comments.length }})</h4>
            </div>

            <div class="comment-input-section" v-if="user">
              <textarea 
                v-model="newComment"
                placeholder="写下你的评论..."
                class="comment-input"
                rows="3"
              ></textarea>
              <div class="comment-actions">
                <button 
                  @click="submitComment" 
                  class="submit-comment-btn"
                  :disabled="!newComment.trim()"
                >
                  发表评论
                </button>
              </div>
            </div>
            <div v-else class="login-prompt">
              <span>请先登录后再评论</span>
            </div>

            <div class="comments-list">
              <div v-if="comments.length === 0" class="no-comments">
                <p>暂无评论，快来发表第一条评论吧！</p>
              </div>
              <div v-else class="comment-item" v-for="comment in comments" :key="comment.id">
                <div class="comment-header">
                  <span class="comment-author">{{ comment.username }}</span>
                  <span class="comment-time">{{ formatTime(comment.createdAt) }}</span>
                </div>
                <p class="comment-content">{{ comment.content }}</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'ShareGallery',
  data() {
    return {
      user: null,
      artworks: [],
      showDetail: false,
      selectedArtwork: null,
      detailArtwork: null,
      newComment: '',
      comments: [],
      myRating: 0,
      averageRating: 0,
      ratingCount: 0,
      canvasRefs: {}
    }
  },
  async mounted() {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      this.user = JSON.parse(userStr)
    }
    await this.loadArtworks()
  },
  methods: {
    setCanvasRef(id, el) {
      if (el) {
        this.canvasRefs[id] = el
        this.$nextTick(() => this.renderThumbnail(id))
      }
    },
    renderThumbnail(id) {
      const artwork = this.artworks.find(a => a.id === id)
      const canvas = this.canvasRefs[id]
      
      if (!artwork || !canvas) return
      
      const ctx = canvas.getContext('2d')
      const pixelSize = 8
      const gap = 1
      
      canvas.width = artwork.width * (pixelSize + gap) + gap
      canvas.height = artwork.height * (pixelSize + gap) + gap
      
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      
      if (artwork.thumbnail) {
        const img = new Image()
        img.onload = () => {
          ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
        }
        img.src = artwork.thumbnail
      } else {
        for (let y = 0; y < artwork.height; y++) {
          for (let x = 0; x < artwork.width; x++) {
            const index = y * artwork.width + x
            const pixel = { color: '#e8e8e8' }
            
            const px = gap + x * (pixelSize + gap)
            const py = gap + y * (pixelSize + gap)
            
            ctx.fillStyle = pixel.color
            ctx.fillRect(px, py, pixelSize, pixelSize)
          }
        }
      }
    },
    async loadArtworks() {
      try {
        const response = await axios.get('/api/shared-artworks')
        this.artworks = response.data
        this.canvasRefs = {}
        this.$nextTick(() => {
          this.artworks.forEach(artwork => {
            if (this.canvasRefs[artwork.id]) {
              this.renderThumbnail(artwork.id)
            }
          })
        })
      } catch (err) {
        console.error('加载分享作品失败:', err)
      }
    },
    async refreshArtworks() {
      await this.loadArtworks()
    },
    async viewArtwork(artwork) {
      this.selectedArtwork = artwork
      this.showDetail = true
      this.myRating = 0
      this.newComment = ''
      
      try {
        const params = {}
        if (this.user) {
          params.userId = this.user.id
        }
        
        const response = await axios.get(`/api/shared-artworks/${artwork.id}`, { params })
        this.detailArtwork = response.data
        this.comments = response.data.comments || []
        this.averageRating = response.data.averageRating
        this.ratingCount = response.data.ratingCount
        this.myRating = response.data.myRating || 0
        
        this.$nextTick(() => {
          this.renderDetailCanvas()
        })
      } catch (err) {
        console.error('加载作品详情失败:', err)
        alert('加载作品详情失败: ' + (err.response?.data?.message || err.message))
      }
    },
    renderDetailCanvas() {
      const canvas = this.$refs.detailCanvas
      if (!canvas || !this.detailArtwork) return
      
      const ctx = canvas.getContext('2d')
      const pixelSize = this.detailArtwork.pixelSize || 16
      const gap = 2
      const borderRadius = 4
      
      canvas.width = this.detailArtwork.width * (pixelSize + gap) + gap * 2
      canvas.height = this.detailArtwork.height * (pixelSize + gap) + gap * 2
      
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      
      const pixels = this.detailArtwork.pixels || []
      
      for (let y = 0; y < this.detailArtwork.height; y++) {
        for (let x = 0; x < this.detailArtwork.width; x++) {
          const index = y * this.detailArtwork.width + x
          const pixel = pixels[index] || { color: '#e8e8e8', shape: 'rounded' }
          
          const px = gap + x * (pixelSize + gap)
          const py = gap + y * (pixelSize + gap)
          
          this.drawPixel(ctx, px, py, pixelSize, pixel.color, pixel.shape, borderRadius)
        }
      }
    },
    drawPixel(ctx, x, y, size, color, shape, borderRadius) {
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
    closeDetail() {
      this.showDetail = false
      this.selectedArtwork = null
      this.detailArtwork = null
      this.comments = []
      this.newComment = ''
    },
    goToRooms() {
      this.$router.push('/rooms')
    },
    goToLogin() {
      this.$router.push('/')
    },
    goToRoom() {
      if (this.selectedArtwork) {
        this.$router.push(`/room/${this.selectedArtwork.roomId}`)
      }
    },
    logout() {
      localStorage.removeItem('user')
      this.user = null
    },
    async setRating(rating) {
      if (!this.user) {
        alert('请先登录后再评分')
        return
      }
      
      try {
        const response = await axios.post(`/api/shared-artworks/${this.selectedArtwork.id}/rate`, {
          userId: this.user.id,
          rating: rating,
          username: this.user.username
        })
        
        if (response.data.success) {
          this.myRating = rating
          this.averageRating = response.data.averageRating
          this.ratingCount = response.data.ratingCount
          alert('评分成功！')
          
          const artwork = this.artworks.find(a => a.id === this.selectedArtwork.id)
          if (artwork) {
            artwork.averageRating = response.data.averageRating
            artwork.ratingCount = response.data.ratingCount
          }
        }
      } catch (err) {
        console.error('评分失败:', err)
        alert('评分失败: ' + (err.response?.data?.message || err.message))
      }
    },
    async submitComment() {
      if (!this.user) {
        alert('请先登录后再评论')
        return
      }
      
      if (!this.newComment.trim()) {
        alert('评论内容不能为空')
        return
      }
      
      try {
        const response = await axios.post(`/api/shared-artworks/${this.selectedArtwork.id}/comment`, {
          userId: this.user.id,
          content: this.newComment.trim(),
          username: this.user.username
        })
        
        if (response.data.success) {
          this.comments.push(response.data.comment)
          this.newComment = ''
          
          const artwork = this.artworks.find(a => a.id === this.selectedArtwork.id)
          if (artwork) {
            artwork.commentCount = response.data.commentCount
          }
        }
      } catch (err) {
        console.error('评论失败:', err)
        alert('评论失败: ' + (err.response?.data?.message || err.message))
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
    }
  }
}
</script>

<style scoped>
.share-gallery-container {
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

.header-left {
  display: flex;
  align-items: center;
  gap: 20px;
}

.header h1 {
  margin: 0;
  font-size: 24px;
}

.nav-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.3s;
  font-size: 14px;
}

.nav-btn:hover {
  background: rgba(255, 255, 255, 0.3);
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
  margin-bottom: 30px;
}

.refresh-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 24px;
  background: white;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.refresh-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
}

.refresh-btn .icon {
  font-size: 18px;
}

.empty-state {
  text-align: center;
  padding: 80px 40px;
}

.empty-icon {
  font-size: 80px;
  margin-bottom: 20px;
}

.empty-state h3 {
  margin: 0 0 10px 0;
  color: #333;
  font-size: 24px;
}

.empty-state p {
  margin: 0 0 30px 0;
  color: #666;
  font-size: 16px;
}

.create-btn {
  padding: 12px 32px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.create-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
}

.artworks-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 25px;
}

.artwork-card {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex;
  flex-direction: column;
}

.artwork-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.artwork-preview {
  position: relative;
  background: #f9f9f9;
  padding: 15px;
  cursor: pointer;
}

.preview-canvas {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.preview-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(102, 126, 234, 0);
  display: flex;
  justify-content: center;
  align-items: center;
  transition: background 0.3s;
}

.artwork-preview:hover .preview-overlay {
  background: rgba(102, 126, 234, 0.2);
}

.view-text {
  color: white;
  background: rgba(0, 0, 0, 0.6);
  padding: 8px 16px;
  border-radius: 20px;
  font-size: 14px;
  opacity: 0;
  transition: opacity 0.3s;
}

.artwork-preview:hover .view-text {
  opacity: 1;
}

.artwork-info {
  padding: 15px;
  cursor: pointer;
}

.artwork-name {
  margin: 0 0 8px 0;
  color: #333;
  font-size: 16px;
  font-weight: 600;
}

.creator {
  margin: 0;
  color: #666;
  font-size: 13px;
}

.artwork-meta {
  padding: 12px 15px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
}

.rating .stars {
  display: flex;
  gap: 2px;
}

.star {
  color: #ddd;
  font-size: 14px;
}

.star.filled {
  color: #ffc107;
}

.rating-value {
  color: #333;
  font-weight: 600;
  margin-left: 5px;
}

.rating-count {
  color: #999;
}

.comments .icon {
  font-size: 14px;
}

.modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.6);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 1000;
  padding: 20px;
}

.modal-content {
  background: white;
  border-radius: 12px;
  width: 100%;
  max-width: 900px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.detail-modal {
  max-width: 800px;
}

.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 30px;
  border-bottom: 1px solid #e0e0e0;
  flex-shrink: 0;
}

.modal-header h3 {
  margin: 0;
  color: #333;
  font-size: 22px;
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

.detail-content {
  padding: 30px;
  overflow-y: auto;
}

.artwork-detail-preview {
  background: #f9f9f9;
  padding: 20px;
  border-radius: 12px;
  margin-bottom: 25px;
  display: flex;
  justify-content: center;
}

.detail-canvas {
  max-width: 100%;
  border-radius: 8px;
  box-shadow: 0 4px 15px rgba(0, 0, 0, 0.1);
}

.artwork-detail-info {
  margin-bottom: 25px;
  padding: 20px;
  background: #f9f9f9;
  border-radius: 8px;
}

.info-row {
  display: flex;
  margin-bottom: 10px;
}

.info-row:last-child {
  margin-bottom: 0;
}

.info-row .label {
  color: #666;
  font-weight: 500;
  min-width: 80px;
}

.info-row .value {
  color: #333;
}

.action-buttons {
  margin-bottom: 25px;
  display: flex;
  justify-content: center;
}

.enter-btn {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 40px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 16px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.enter-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
}

.enter-btn .icon {
  font-size: 18px;
}

.rating-section {
  margin-bottom: 25px;
  padding: 20px;
  background: #f9f9f9;
  border-radius: 8px;
}

.rating-section h4 {
  margin: 0 0 15px 0;
  color: #333;
  font-size: 16px;
}

.current-rating {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
  margin-bottom: 20px;
}

.stars-large {
  display: flex;
  gap: 5px;
}

.star-large {
  color: #ddd;
  font-size: 28px;
}

.star-large.filled {
  color: #ffc107;
}

.rating-text {
  font-size: 18px;
  font-weight: 600;
  color: #333;
}

.rating-count-large {
  font-size: 14px;
  color: #999;
}

.user-rating {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 15px;
  padding-top: 15px;
  border-top: 1px solid #e0e0e0;
}

.user-rating .label {
  color: #666;
  font-size: 14px;
}

.rating-stars {
  display: flex;
  gap: 5px;
}

.star-clickable {
  color: #ddd;
  font-size: 24px;
  cursor: pointer;
  transition: transform 0.1s;
}

.star-clickable:hover {
  transform: scale(1.2);
}

.star-clickable.filled {
  color: #ffc107;
}

.my-rating-text {
  color: #667eea;
  font-size: 14px;
}

.login-prompt {
  text-align: center;
  padding-top: 15px;
  border-top: 1px solid #e0e0e0;
  color: #999;
  font-size: 14px;
}

.comments-section {
  padding: 20px;
  background: #f9f9f9;
  border-radius: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 15px;
}

.section-header h4 {
  margin: 0;
  color: #333;
  font-size: 16px;
}

.comment-input-section {
  margin-bottom: 20px;
}

.comment-input {
  width: 100%;
  padding: 12px 16px;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  font-size: 14px;
  resize: vertical;
  min-height: 80px;
  box-sizing: border-box;
  font-family: inherit;
  transition: border-color 0.3s;
}

.comment-input:focus {
  outline: none;
  border-color: #667eea;
}

.comment-actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 10px;
}

.submit-comment-btn {
  padding: 10px 24px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s, opacity 0.2s;
}

.submit-comment-btn:hover:not(:disabled) {
  transform: translateY(-1px);
}

.submit-comment-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.no-comments {
  text-align: center;
  padding: 30px;
  color: #999;
}

.comments-list {
  max-height: 300px;
  overflow-y: auto;
}

.comment-item {
  padding: 15px;
  background: white;
  border-radius: 8px;
  margin-bottom: 10px;
}

.comment-item:last-child {
  margin-bottom: 0;
}

.comment-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.comment-author {
  font-weight: 600;
  color: #333;
  font-size: 14px;
}

.comment-time {
  color: #999;
  font-size: 12px;
}

.comment-content {
  margin: 0;
  color: #555;
  font-size: 14px;
  line-height: 1.6;
}
</style>
