import { createRouter, createWebHistory } from 'vue-router'
import Login from '../views/Login.vue'
import RoomList from '../views/RoomList.vue'
import CreateRoom from '../views/CreateRoom.vue'
import GameRoom from '../views/GameRoom.vue'
import ShareGallery from '../views/ShareGallery.vue'
import PortfolioList from '../views/PortfolioList.vue'
import PortfolioDetail from '../views/PortfolioDetail.vue'

const routes = [
  {
    path: '/',
    name: 'Login',
    component: Login,
    meta: { requiresAuth: false }
  },
  {
    path: '/rooms',
    name: 'RoomList',
    component: RoomList,
    meta: { requiresAuth: false }
  },
  {
    path: '/share',
    name: 'ShareGallery',
    component: ShareGallery,
    meta: { requiresAuth: false }
  },
  {
    path: '/portfolios',
    name: 'PortfolioList',
    component: PortfolioList,
    meta: { requiresAuth: false }
  },
  {
    path: '/portfolio/:id',
    name: 'PortfolioDetail',
    component: PortfolioDetail,
    meta: { requiresAuth: false }
  },
  {
    path: '/create-room',
    name: 'CreateRoom',
    component: CreateRoom,
    meta: { requiresAuth: true }
  },
  {
    path: '/room/:id',
    name: 'GameRoom',
    component: GameRoom,
    meta: { requiresAuth: false }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  const isAuthenticated = localStorage.getItem('user')
  
  if (to.meta.requiresAuth && !isAuthenticated) {
    next('/')
  } else {
    next()
  }
})

export default router
