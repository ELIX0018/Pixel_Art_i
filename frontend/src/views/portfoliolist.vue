<template>
  <div class="portfolio-list-container">
    <header class="header">
      <div class="header-left">
        <h1>作品集</h1>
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
        <div class="filter-tabs">
          <button 
            :class="{ active: activeFilter === 'all' }" 
            @click="activeFilter = 'all'; loadPortfolios()"
          >
            全部作品集
          </button>
          <button 
            v-if="user"
            :class="{ active: activeFilter === 'my' }" 
            @click="activeFilter = 'my'; loadPortfolios()"
          >
            我的作品集
          </button>
          <button 
            v-if="user"
            :class="{ active: activeFilter === 'followed' }" 
            @click="activeFilter = 'followed'; loadPortfolios()"
          >
            我关注的
          </button>
        </div>
        <div class="action-buttons">
          <button v-if="user" @click="showCreateDialog = true" class="create-btn">
            <span class="icon">+</span>
            创建作品集
          </button>
          <button @click="loadPortfolios" class="refresh-btn">
            <span class="icon">🔄</span>
            刷新
          </button>
        </div>
      </div>

      <div v-if="portfolios.length === 0" class="empty-state">
        <div class="empty-icon">📁</div>
        <h3>暂无作品集</h3>
        <p v-if="activeFilter === 'all'">快来创建第一个作品集，展示您的像素艺术作品吧！</p>
        <p v-else-if="activeFilter === 'my'">您还没有创建作品集，点击上方按钮创建一个吧！</p>
        <p v-else>您还没有关注任何作品集</p>
        <button v-if="user && activeFilter !== 'followed'" @click="showCreateDialog = true" class="create-btn">
          创建作品集
        </button>
      </div>

      <div v-else class="portfolios-grid">
        <div 
          v-for="portfolio in portfolios" 
          :key="portfolio.id" 
          class="portfolio-card"
          @click="goToDetail(portfolio.id)"
        >
          <div class="portfolio-preview">
            <div v-if="portfolio.artworks && portfolio.artworks.length > 0" class="artwork-previews">
              <canvas 
                v-for="artwork in portfolio.artworks.slice(0, 3)" 
                :key="artwork.id"
                :ref="el => setCanvasRef(portfolio.id + '-' + artwork.id, el)"
                class="mini-preview"
              ></canvas>
            </div>
            <div v-else class="empty-preview">
              <span class="icon">📁</span>
              <span>暂无作品</span>
            </div>
          </div>

          <div class="portfolio-info">
            <h3 class="portfolio-name">{{ portfolio.name }}</h3>
            <p class="creator">创建者: {{ portfolio.creatorName }}</p>
          </div>

          <div class="portfolio-meta">
            <div class="meta-item">
              <span class="icon">🎨</span>
              <span>{{ portfolio.artworkCount }} 作品</span>
            </div>
            <div class="meta-item">
              <span class="icon">👥</span>
              <span>{{ portfolio.followerCount }} 关注</span>
            </div>
          </div>
        </div>
      </div>
    </main>

    <div v-if="showCreateDialog" class="modal-overlay" @click.self="closeCreateDialog">
      <div class="modal-content create-modal">
        <div class="modal-header">
          <h3>创建作品集</h3>
          <button @click="closeCreateDialog" class="close-btn">×</button>
        </div>

        <div class="form-group">
          <label>作品集名称</label>
          <input 
            type="text" 
            v-model="newPortfolio.name" 
            placeholder="请输入作品集名称"
            @keyup.enter="createPortfolio"
          />
        </div>

        <div class="form-group">
          <label>描述 (可选)</label>
          <textarea 
            v-model="newPortfolio.description" 
            placeholder="描述一下这个作品集..."
            rows="3"
          ></textarea>
        </div>

        <div class="modal-actions">
          <button @click="closeCreateDialog" class="cancel-btn">取消</button>
          <button 
            @click="createPortfolio" 
            class="confirm-btn"
            :disabled="!newPortfolio.name.trim()"
          >
            创建
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

export default {
  name: 'PortfolioList',
  data() {
    return {
      user: null,
      portfolios: [],
      activeFilter: 'all',
      showCreateDialog: false,
      newPortfolio: {
        name: '',
        description: ''
      },
      canvasRefs: {}
    }
  },
  async mounted() {
    const userStr = localStorage.getItem('user')
    if (userStr) {
      this.user = JSON.parse(userStr)
    }
    await this.loadPortfolios()
  },
  methods: {
    setCanvasRef(key, el) {
      if (el) {
        this.canvasRefs[key] = el
      }
    },
    async loadPortfolios() {
      try {
        const params = {
          filter: this.activeFilter
        }
        if (this.user) {
          params.userId = this.user.id
        }
        const response = await axios.get('/api/portfolios', { params })
        this.portfolios = response.data
        this.canvasRefs = {}
      } catch (err) {
        console.error('加载作品集失败:', err)
      }
    },
    goToRooms() {
      this.$router.push('/rooms')
    },
    goToLogin() {
      this.$router.push('/')
    },
    goToDetail(portfolioId) {
      this.$router.push(`/portfolio/${portfolioId}`)
    },
    logout() {
      localStorage.removeItem('user')
      this.user = null
      this.activeFilter = 'all'
      this.loadPortfolios()
    },
    closeCreateDialog() {
      this.showCreateDialog = false
      this.newPortfolio = {
        name: '',
        description: ''
      }
    },
    async createPortfolio() {
      if (!this.newPortfolio.name.trim()) {
        return
      }
      
      try {
        const response = await axios.post('/api/portfolios', {
          name: this.newPortfolio.name.trim(),
          description: this.newPortfolio.description.trim(),
          creatorId: this.user.id
        })
        
        if (response.data.success) {
          alert('作品集创建成功！')
          this.closeCreateDialog()
          this.activeFilter = 'my'
          await this.loadPortfolios()
          this.$router.push(`/portfolio/${response.data.portfolio.id}`)
        }
      } catch (err) {
        console.error('创建作品集失败:', err)
        alert('创建失败: ' + (err.response?.data?.message || err.message))
      }
    }
  }
}
</script>

<style scoped>
.portfolio-list-container {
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
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 30px;
  flex-wrap: wrap;
  gap: 20px;
}

.filter-tabs {
  display: flex;
  gap: 10px;
}

.filter-tabs button {
  padding: 10px 20px;
  background: white;
  border: 2px solid #e0e0e0;
  border-radius: 25px;
  font-size: 14px;
  cursor: pointer;
  transition: all 0.3s;
  color: #666;
}

.filter-tabs button:hover {
  border-color: #667eea;
  color: #667eea;
}

.filter-tabs button.active {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border-color: transparent;
}

.action-buttons {
  display: flex;
  gap: 15px;
}

.create-btn, .refresh-btn {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 24px;
  border: none;
  border-radius: 8px;
  font-size: 14px;
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
}

.create-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
}

.refresh-btn {
  background: white;
  color: #333;
  border: 2px solid #e0e0e0;
}

.create-btn:hover, .refresh-btn:hover {
  transform: translateY(-2px);
  box-shadow: 0 5px 20px rgba(0, 0, 0, 0.1);
}

.create-btn .icon {
  font-size: 18px;
  font-weight: bold;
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

.portfolios-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 25px;
}

.portfolio-card {
  background: white;
  border-radius: 12px;
  overflow: hidden;
  box-shadow: 0 2px 10px rgba(0, 0, 0, 0.1);
  transition: transform 0.2s, box-shadow 0.2s;
  cursor: pointer;
  display: flex;
  flex-direction: column;
}

.portfolio-card:hover {
  transform: translateY(-5px);
  box-shadow: 0 10px 30px rgba(0, 0, 0, 0.15);
}

.portfolio-preview {
  background: #f9f9f9;
  padding: 15px;
  min-height: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.artwork-previews {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  justify-content: center;
}

.mini-preview {
  width: 70px;
  height: 70px;
  background: #fff;
  border-radius: 8px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
}

.empty-preview {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  color: #999;
  font-size: 14px;
}

.empty-preview .icon {
  font-size: 36px;
}

.portfolio-info {
  padding: 15px;
}

.portfolio-name {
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

.portfolio-meta {
  padding: 12px 15px;
  border-top: 1px solid #f0f0f0;
  display: flex;
  gap: 20px;
}

.meta-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 13px;
  color: #666;
}

.meta-item .icon {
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
  max-width: 500px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.3);
}

.create-modal {
  max-width: 450px;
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
</style>
