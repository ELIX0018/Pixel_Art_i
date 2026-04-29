<template>
  <div class="portfolio-detail-container">
    <header class="header">
      <div class="header-left">
        <button @click="goBack" class="back-btn">
          <span class="icon">←</span>
          返回
        </button>
        <h1>{{ portfolio?.name || '加载中...' }}</h1>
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

    <main class="main-content" v-if="portfolio">
      <div class="portfolio-header">
        <div class="portfolio-info">
          <div class="info-row">
            <span class="label">创建者:</span>
            <span class="value">{{ portfolio.creatorName }}</span>
          </div>
          <div class="info-row" v-if="portfolio.description">
            <span class="label">描述:</span>
            <span class="value">{{ portfolio.description }}</span>
          </div>
          <div class="info-row">
            <span class="label">作品数量:</span>
            <span class="value">{{ portfolio.artworkCount }}</span>
          </div>
          <div class="info-row">
            <span class="label">关注者:</span>
            <span class="value">{{ portfolio.followerCount }}</span>
          </div>
          <div class="info-row" v-if="portfolio.editors.length > 0">
            <span class="label">编辑者:</span>
            <span class="value">
              {{ portfolio.editors.map(e => e.username).join(', ') }}
            </span>
          </div>
        </div>

        <div class="action-buttons">
          <button 
            v-if="user && !portfolio.isOwner && !portfolio.canEdit"
            @click="toggleFollow"
            :class="['follow-btn', { following: portfolio.isFollowing }]"
          >
            <span class="icon">{{ portfolio.isFollowing ? '✓' : '+' }}</span>
            {{ portfolio.isFollowing ? '已关注' : '关注' }}
          </button>

          <button 
            v-if="user && !portfolio.isOwner && !portfolio.canEdit"
            @click="showJoinRequestDialog = true"
            class="join-btn"
          >
            <span class="icon">📝</span>
            申请加入
          </button>

          <button 
            v-if="portfolio.isOwner"
            @click="showAddArtworkDialog = true"
            class="add-btn"
          >
            <span class="icon">+</span>
            添加作品
          </button>

          <button 
            v-if="portfolio.isOwner"
            @click="showEditDialog = true"
            class="edit-btn"
          >
            <span class="icon">✏️</span>
            编辑
          </button>

          <button 
            v-if="portfolio.isOwner"
            @click="showRequestsDialog = true"
            class="requests-btn"
          >
            <span class="icon">📋</span>
            申请列表
            <span v-if="pendingRequests.length > 0" class="badge">{{ pendingRequests.length }}</span>
          </button>
        </div>
      </div>

      <div class="artworks-section">
        <h2>作品列表</h2>
        
        <div v-if="portfolio.artworks.length === 0" class="empty-state">
          <div class="empty-icon">🎨</div>
          <h3>暂无作品</h3>
          <p v-if="portfolio.canEdit">点击上方按钮添加作品到作品集</p>
          <p v-else>这个作品集还没有添加任何作品</p>
        </div>

        <div v-else class="artworks-grid">
          <div 
            v-for="artwork in portfolio.artworks" 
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

            <div class="artwork-info">
              <h3 class="artwork-name">{{ artwork.roomName }}</h3>
              <div class="artwork-meta">
                <div class="meta-item rating">
                  <span class="stars">
                    <span v-for="i in 5" :key="i" class="star" :class="{ filled: i <= Math.floor(artwork.averageRating || 0) }">★</span>
                  </span>
                  <span class="rating-value">{{ artwork.averageRating || '暂无' }}</span>
                </div>
              </div>
            </div>

            <div class="card-actions" v-if="portfolio.canEdit">
              <button 
                @click="removeArtwork(artwork)"
                class="remove-btn"
              >
                移除
              </button>
            </div>
          </div>
        </div>
      </div>
    </main>

    <div v-if="showEditDialog" class="modal-overlay" @click.self="closeEditDialog">
      <div class="modal-content edit-modal">
        <div class="modal-header">
          <h3>编辑作品集</h3>
          <button @click="closeEditDialog" class="close-btn">×</button>
        </div>

        <div class="form-group">
          <label>作品集名称</label>
          <input 
            type="text" 
            v-model="editForm.name" 
            placeholder="请输入作品集名称"
          />
        </div>

        <div class="form-group">
          <label>描述</label>
          <textarea 
            v-model="editForm.description" 
            placeholder="描述一下这个作品集..."
            rows="3"
          ></textarea>
        </div>

        <div class="modal-actions">
          <button @click="closeEditDialog" class="cancel-btn">取消</button>
          <button 
            @click="updatePortfolio" 
            class="confirm-btn"
            :disabled="!editForm.name.trim()"
          >
            保存
          </button>
        </div>
      </div>
    </div>

    <div v-if="showAddArtworkDialog" class="modal-overlay" @click.self="closeAddArtworkDialog">
      <div class="modal-content add-artwork-modal">
        <div class="modal-header">
          <h3>添加作品</h3>
          <button @click="closeAddArtworkDialog" class="close-btn">×</button>
        </div>

        <div class="artwork-selector">
          <div v-if="loadingArtworks" class="loading">加载中...</div>
          <div v-else-if="userArtworks.length === 0" class="empty-selector">
            <p>您还没有分享的作品，先去创作并分享作品吧！</p>
          </div>
          <div v-else class="artwork-list">
            <div 
              v-for="artwork in userArtworks" 
              :key="artwork.id" 
              class="artwork-item"
              :class="{ selected: selectedArtworks.includes(artwork.id), added: isArtworkInPortfolio(artwork.id) }"
              @click="toggleArtworkSelection(artwork)"
            >
              <div class="artwork-item-preview">
                <canvas 
                  :ref="el => setArtworkCanvasRef(artwork.id, el)"
                  class="item-canvas"
                ></canvas>
              </div>
              <div class="artwork-item-info">
                <h4>{{ artwork.roomName }}</h4>
                <p>尺寸: {{ artwork.width }} × {{ artwork.height }}</p>
              </div>
              <div class="artwork-item-status">
                <span v-if="isArtworkInPortfolio(artwork.id)" class="status-added">已添加</span>
                <span v-else-if="selectedArtworks.includes(artwork.id)" class="status-selected">已选</span>
              </div>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button @click="closeAddArtworkDialog" class="cancel-btn">取消</button>
          <button 
            @click="addSelectedArtworks" 
            class="confirm-btn"
            :disabled="selectedArtworks.length === 0"
          >
            添加选中的 ({{ selectedArtworks.length }})
          </button>
        </div>
      </div>
    </div>

    <div v-if="showJoinRequestDialog" class="modal-overlay" @click.self="closeJoinRequestDialog">
      <div class="modal-content request-modal">
        <div class="modal-header">
          <h3>申请加入作品集</h3>
          <button @click="closeJoinRequestDialog" class="close-btn">×</button>
        </div>

        <div class="form-group">
          <label>申请理由</label>
          <textarea 
            v-model="joinRequestMessage" 
            placeholder="请描述您为什么想要加入这个作品集..."
            rows="4"
          ></textarea>
        </div>

        <div class="modal-actions">
          <button @click="closeJoinRequestDialog" class="cancel-btn">取消</button>
          <button 
            @click="submitJoinRequest" 
            class="confirm-btn"
            :disabled="!joinRequestMessage.trim()"
          >
            提交申请
          </button>
        </div>
      </div>
    </div>

    <div v-if="showRequestsDialog" class="modal-overlay" @click.self="closeRequestsDialog">
      <div class="modal-content requests-modal">
        <div class="modal-header">
          <h3>加入申请列表</h3>
          <button @click="closeRequestsDialog" class="close-btn">×</button>
        </div>

        <div class="requests-list">
          <div v-if="pendingRequests.length === 0" class="empty-requests">
            <p>暂无待处理的申请</p>
          </div>
          <div v-else class="request-item" v-for="req in pendingRequests" :key="req.id">
            <div class="request-info">
              <h4>{{ req.username }}</h4>
              <p class="request-message">{{ req.message || '无留言' }}</p>
              <p class="request-time">申请时间: {{ formatTime(req.createdAt) }}</p>
            </div>
            <div class="request-actions">
              <button @click="approveRequest(req)" class="approve-btn">批准</button>
              <button @click="rejectRequest(req)" class="reject-btn">拒绝</button>
            </div>
          </div>
        </div>

        <div class="modal-actions">
          <button @click="closeRequestsDialog" class="cancel-btn">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'PortfolioDetail',
  data() {
    return {
      user: null,
      portfolio: null,
      portfolioId: null,
      showEditDialog: false,
      showAddArtworkDialog: false,
      showJoinRequestDialog: false,
      showRequestsDialog: false,
      editForm: {
        name: '',
        description: ''
      },
      userArtworks: [],
      selectedArtworks: [],
      loadingArtworks: false,
      joinRequestMessage: '',
      canvasRefs: {},
      artworkCanvasRefs: {}
    }
  },
  computed: {
    pendingRequests() {
      if (!this.portfolio || !this.portfolio.isOwner) return []
      return this.portfolio.joinRequests || []
    }
  },
  async mounted() {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      this.user = JSON.parse(userStr)
    }
    this.portfolioId = this.$route.params.id
    await this.loadPortfolio()
  },
  methods: {
    setCanvasRef(key, el) {
      if (el) {
        this.canvasRefs[key] = el
      }
    },
    setArtworkCanvasRef(key, el) {
      if (el) {
        this.artworkCanvasRefs[key] = el
      }
    },
    async loadPortfolio() {
      try {
        const params = {}
        if (this.user) {
          params.userId = this.user.id
        }
        const response = await axios.get(`/api/portfolios/${this.portfolioId}`, { params })
        this.portfolio = response.data
        
        this.editForm.name = this.portfolio.name
        this.editForm.description = this.portfolio.description || ''
        
        if (this.portfolio.isOwner) {
          await this.loadPendingRequests()
        }
        
        this.$nextTick(() => {
          this.renderAllCanvases()
        })
      } catch (err) {
        console.error('加载作品集失败:', err)
        alert('加载失败: ' + (err.response?.data?.message || err.message))
        this.$router.push('/portfolios')
      }
    },
    async loadPendingRequests() {
      try {
        const response = await axios.get(`/api/portfolios/${this.portfolioId}/join-requests`, {
          params: { userId: this.user.id }
        })
        if (response.data.success) {
          this.portfolio.joinRequests = response.data.requests
        }
      } catch (err) {
        console.error('加载申请列表失败:', err)
      }
    },
    renderAllCanvases() {
      if (this.portfolio && this.portfolio.artworks) {
        this.portfolio.artworks.forEach(artwork => {
          const canvas = this.canvasRefs[artwork.id]
          if (canvas) {
            this.renderCanvas(canvas, artwork)
          }
        })
      }
      
      if (this.userArtworks) {
        this.userArtworks.forEach(artwork => {
          const canvas = this.artworkCanvasRefs[artwork.id]
          if (canvas) {
            this.renderCanvas(canvas, artwork, true)
          }
        })
      }
    },
    renderCanvas(canvas, artwork, mini = false) {
      const ctx = canvas.getContext('2d')
      const pixelSize = mini ? 4 : 8
      const gap = 1
      
      canvas.width = artwork.width * (pixelSize + gap) + gap
      canvas.height = artwork.height * (pixelSize + gap) + gap
      
      ctx.clearRect(0, 0, canvas.width, canvas.height)
      
      for (let y = 0; y < artwork.height; y++) {
        for (let x = 0; x < artwork.width; x++) {
          const index = y * artwork.width + x
          const color = '#e8e8e8'
          
          const px = gap + x * (pixelSize + gap)
          const py = gap + y * (pixelSize + gap)
          
          ctx.fillStyle = color
          ctx.fillRect(px, py, pixelSize, pixelSize)
        }
      }
    },
    goBack() {
      this.$router.back()
    },
    goToRooms() {
      this.$router.push('/rooms')
    },
    goToLogin() {
      this.$router.push('/')
    },
    logout() {
      localStorage.removeItem('user')
      this.user = null
      this.loadPortfolio()
    },
    viewArtwork(artwork) {
      this.$router.push(`/share`)
    },
    async toggleFollow() {
      if (!this.user) {
        alert('请先登录')
        this.$router.push('/')
        return
      }
      
      try {
        const endpoint = this.portfolio.isFollowing 
          ? `/api/portfolios/${this.portfolioId}/unfollow`
          : `/api/portfolios/${this.portfolioId}/follow`
        
        const response = await axios.post(endpoint, {
          userId: this.user.id
        })
        
        if (response.data.success) {
          this.portfolio.isFollowing = !this.portfolio.isFollowing
          this.portfolio.followerCount = response.data.followerCount
        }
      } catch (err) {
        console.error('关注操作失败:', err)
        alert('操作失败: ' + (err.response?.data?.message || err.message))
      }
    },
    closeEditDialog() {
      this.showEditDialog = false
    },
    async updatePortfolio() {
      if (!this.editForm.name.trim()) {
        return
      }
      
      try {
        const response = await axios.put(`/api/portfolios/${this.portfolioId}`, {
          userId: this.user.id,
          name: this.editForm.name.trim(),
          description: this.editForm.description.trim()
        })
        
        if (response.data.success) {
          alert('更新成功！')
          this.closeEditDialog()
          this.loadPortfolio()
        }
      } catch (err) {
        console.error('更新失败:', err)
        alert('更新失败: ' + (err.response?.data?.message || err.message))
      }
    },
    async closeAddArtworkDialog() {
      this.showAddArtworkDialog = false
      this.userArtworks = []
      this.selectedArtworks = []
    },
    async loadUserArtworks() {
      if (!this.user) return
      
      this.loadingArtworks = true
      try {
        const response = await axios.get('/api/user/artworks', {
          params: { userId: this.user.id }
        })
        
        if (response.data.success) {
          this.userArtworks = response.data.artworks
          
          this.$nextTick(() => {
            this.userArtworks.forEach(artwork => {
              const canvas = this.artworkCanvasRefs[artwork.id]
              if (canvas) {
                this.renderCanvas(canvas, artwork, true)
              }
            })
          })
        }
      } catch (err) {
        console.error('加载用户作品失败:', err)
      } finally {
        this.loadingArtworks = false
      }
    },
    isArtworkInPortfolio(artworkId) {
      if (!this.portfolio) return false
      return this.portfolio.artworks.some(a => a.id === artworkId)
    },
    toggleArtworkSelection(artwork) {
      if (this.isArtworkInPortfolio(artwork.id)) {
        return
      }
      
      const index = this.selectedArtworks.indexOf(artwork.id)
      if (index === -1) {
        this.selectedArtworks.push(artwork.id)
      } else {
        this.selectedArtworks.splice(index, 1)
      }
    },
    async addSelectedArtworks() {
      if (this.selectedArtworks.length === 0) {
        return
      }
      
      let successCount = 0
      for (const artworkId of this.selectedArtworks) {
        try {
          const response = await axios.post(`/api/portfolios/${this.portfolioId}/artworks`, {
            userId: this.user.id,
            artworkId: artworkId
          })
          
          if (response.data.success) {
            successCount++
          }
        } catch (err) {
          console.error(`添加作品 ${artworkId} 失败:`, err)
        }
      }
      
      alert(`成功添加 ${successCount} 个作品！`)
      this.closeAddArtworkDialog()
      this.loadPortfolio()
    },
    async removeArtwork(artwork) {
      if (!confirm(`确定要将作品《${artwork.roomName}》从作品集中移除吗？`)) {
        return
      }
      
      try {
        const response = await axios.delete(`/api/portfolios/${this.portfolioId}/artworks/${artwork.id}`, {
          params: { userId: this.user.id }
        })
        
        if (response.data.success) {
          alert('移除成功！')
          this.loadPortfolio()
        }
      } catch (err) {
        console.error('移除失败:', err)
        alert('移除失败: ' + (err.response?.data?.message || err.message))
      }
    },
    closeJoinRequestDialog() {
      this.showJoinRequestDialog = false
      this.joinRequestMessage = ''
    },
    async submitJoinRequest() {
      if (!this.joinRequestMessage.trim()) {
        return
      }
      
      try {
        const response = await axios.post(`/api/portfolios/${this.portfolioId}/join-request`, {
          userId: this.user.id,
          username: this.user.username,
          message: this.joinRequestMessage.trim()
        })
        
        if (response.data.success) {
          alert('申请已提交，等待创建者审批！')
          this.closeJoinRequestDialog()
        }
      } catch (err) {
        console.error('提交申请失败:', err)
        alert('提交失败: ' + (err.response?.data?.message || err.message))
      }
    },
    closeRequestsDialog() {
      this.showRequestsDialog = false
    },
    async approveRequest(req) {
      try {
        const response = await axios.post(`/api/portfolios/${this.portfolioId}/join-requests/${req.id}/approve`, {
          userId: this.user.id
        })
        
        if (response.data.success) {
          alert('已批准申请！')
          this.loadPendingRequests()
          this.loadPortfolio()
        }
      } catch (err) {
        console.error('批准申请失败:', err)
        alert('操作失败: ' + (err.response?.data?.message || err.message))
      }
    },
    async rejectRequest(req) {
      try {
        const response = await axios.post(`/api/portfolios/${this.portfolioId}/join-requests/${req.id}/reject`, {
          userId: this.user.id
        })
        
        if (response.data.success) {
          alert('已拒绝申请！')
          this.loadPendingRequests()
        }
      } catch (err) {
        console.error('拒绝申请失败:', err)
        alert('操作失败: ' + (err.response?.data?.message || err.message))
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
  },
  watch: {
    showAddArtworkDialog(val) {
      if (val) {
        this.loadUserArtworks()
      }
    }
  }
}
</script>

<style scoped>
.portfolio-detail-container {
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

.back-btn {
  background: rgba(255, 255, 255, 0.2);
  color: white;
  border: 1px solid rgba(255, 255, 255, 0.3);
  padding: 8px 16px;
  border-radius: 6px;
  cursor: pointer;
  transition: background 0.3s;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.back-btn:hover {
  background: rgba(255, 255, 255, 0.3);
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

.portfolio-header {
  background: white;
  border-radius: 12px;
  padding: 30px;
  margin-bottom: 30px;
  display: flex;
  justify-content: space-between;
  gap: 30px;
  flex-wrap: wrap;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.portfolio-info {
  flex: 1;
  min-width: 300px;
}

.info-row {
  display: flex;
  margin-bottom: 12px;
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
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-content: flex-start;
}

.follow-btn, .join-btn, .add-btn, .edit-btn, .requests-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 20px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.2s;
}

.follow-btn {
  background: #f0f0f0;
  color: #333;
  border: 2px solid #e0e0e0;
}

.follow-btn:hover {
  background: #e0e0e0;
}

.follow-btn.following {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-color: transparent;
}

.join-btn {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.add-btn {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
  color: white;
}

.edit-btn {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
  color: white;
}

.requests-btn {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
  color: white;
  position: relative;
}

.requests-btn .badge {
  position: absolute;
  top: -8px;
  right: -8px;
  background: #f5576c;
  color: white;
  font-size: 12px;
  padding: 2px 6px;
  border-radius: 10px;
  min-width: 20px;
  text-align: center;
}

.follow-btn:hover, .join-btn:hover, .add-btn:hover, .edit-btn:hover, .requests-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
}

.artworks-section {
  background: white;
  border-radius: 12px;
  padding: 30px;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
}

.artworks-section h2 {
  margin: 0 0 20px 0;
  color: #333;
  font-size: 20px;
}

.empty-state {
  text-align: center;
  padding: 60px 40px;
}

.empty-icon {
  font-size: 60px;
  margin-bottom: 15px;
}

.empty-state h3 {
  margin: 0 0 10px 0;
  color: #333;
  font-size: 20px;
}

.empty-state p {
  margin: 0;
  color: #666;
  font-size: 14px;
}

.artworks-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 20px;
}

.artwork-card {
  background: #f9f9f9;
  border-radius: 12px;
  overflow: hidden;
  transition: transform 0.2s, box-shadow 0.2s;
}

.artwork-card:hover {
  transform: translateY(-3px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
}

.artwork-preview {
  position: relative;
  background: #fff;
  padding: 15px;
  cursor: pointer;
}

.preview-canvas {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  border-radius: 8px;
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
  border-radius: 8px;
}

.artwork-preview:hover .preview-overlay {
  background: rgba(102, 126, 234, 0.1);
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
}

.artwork-name {
  margin: 0 0 10px 0;
  color: #333;
  font-size: 15px;
  font-weight: 600;
}

.artwork-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.meta-item.rating {
  display: flex;
  align-items: center;
  gap: 5px;
}

.stars {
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
  color: #666;
  font-size: 13px;
}

.card-actions {
  padding: 10px 15px;
  border-top: 1px solid #e0e0e0;
}

.remove-btn {
  width: 100%;
  padding: 8px;
  background: #f0f0f0;
  color: #e74c3c;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  transition: background 0.3s;
}

.remove-btn:hover {
  background: #ffeeee;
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
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.edit-modal, .request-modal {
  max-width: 500px;
}

.add-artwork-modal, .requests-modal {
  max-width: 700px;
  max-height: 80vh;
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

.form-group {
  margin-bottom: 20px;
  padding: 0 30px;
}

.form-group:first-of-type {
  margin-top: 20px;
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
  resize: vertical;
  min-height: 40px;
  box-sizing: border-box;
  font-family: inherit;
  transition: border-color 0.3s;
}

.form-group input:focus,
.form-group textarea:focus {
  outline: none;
  border-color: #667eea;
}

.form-group textarea {
  min-height: 100px;
}

.modal-actions {
  display: flex;
  gap: 15px;
  justify-content: flex-end;
  padding: 20px 30px 30px;
  flex-shrink: 0;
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

.artwork-selector {
  flex: 1;
  overflow-y: auto;
  padding: 20px 30px;
}

.loading, .empty-selector, .empty-requests {
  text-align: center;
  padding: 40px;
  color: #666;
}

.artwork-list {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 15px;
}

.artwork-item {
  background: #f9f9f9;
  border-radius: 8px;
  padding: 10px;
  cursor: pointer;
  transition: all 0.2s;
  border: 2px solid transparent;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.artwork-item:hover {
  background: #f0f0f0;
}

.artwork-item.selected {
  border-color: #667eea;
  background: #f0f4ff;
}

.artwork-item.added {
  opacity: 0.6;
  cursor: not-allowed;
}

.artwork-item-preview {
  display: flex;
  justify-content: center;
}

.item-canvas {
  width: 100px;
  height: 100px;
  background: #fff;
  border-radius: 6px;
}

.artwork-item-info {
  text-align: center;
}

.artwork-item-info h4 {
  margin: 0 0 5px 0;
  color: #333;
  font-size: 13px;
}

.artwork-item-info p {
  margin: 0;
  color: #666;
  font-size: 12px;
}

.artwork-item-status {
  text-align: center;
}

.status-added, .status-selected {
  font-size: 12px;
  padding: 2px 8px;
  border-radius: 10px;
}

.status-added {
  background: #e8f5e9;
  color: #2e7d32;
}

.status-selected {
  background: #e3f2fd;
  color: #1565c0;
}

.requests-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 30px;
}

.request-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 15px;
  background: #f9f9f9;
  border-radius: 8px;
  margin-bottom: 10px;
}

.request-info h4 {
  margin: 0 0 5px 0;
  color: #333;
  font-size: 15px;
}

.request-message {
  margin: 0 0 5px 0;
  color: #666;
  font-size: 13px;
}

.request-time {
  margin: 0;
  color: #999;
  font-size: 12px;
}

.request-actions {
  display: flex;
  gap: 10px;
}

.approve-btn, .reject-btn {
  padding: 8px 16px;
  border: none;
  border-radius: 6px;
  font-size: 13px;
  cursor: pointer;
  transition: transform 0.2s;
}

.approve-btn {
  background: #11998e;
  color: white;
}

.reject-btn {
  background: #f5576c;
  color: white;
}

.approve-btn:hover, .reject-btn:hover {
  transform: translateY(-1px);
}
</style>
