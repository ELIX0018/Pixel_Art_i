# 在线多人像素风格创作项目

一个基于 Vue3 + Python Flask 的在线多人像素艺术创作平台，支持实时协作创作。

## 功能特性

### 1. 用户系统
- 用户注册与登录
- 本地数据存储

### 2. 房间系统
- 创建房间：可选择画布尺寸（16x16、32x32、64x64 或自定义）
- 选择色块大小（8px - 32px）
- 实时预览画布效果
- 加入现有房间
- 每个房间最多支持 5 人同时创作

### 3. 创作区域
- 像素块画布，支持点击和拖拽绘制
- 默认色块为灰白色
- 每个像素为圆角正方形
- 色块之间有微小缝隙分隔

### 4. 工具栏
- **在线用户列表**：显示房间内所有用户，最多5人
- **颜色选择**：15种预设颜色 + 自定义颜色选择器
- **像素形状**：方形、圆形、圆角、菱形四种形状可选
- **当前工具预览**：显示当前选择的颜色和形状

### 5. 多人协作
- Socket.IO 实时通信
- 每秒同步作品状态
- 支持实时看到其他用户的创作

## 技术栈

### 前端
- Vue 3
- Vite
- Vue Router
- Axios
- Socket.IO Client

### 后端
- Python 3
- Flask
- Flask-SocketIO
- Flask-CORS
- Eventlet

## 项目结构

```
picture/
├── frontend/                # Vue 前端项目
│   ├── src/
│   │   ├── router/         # 路由配置
│   │   │   └── index.js
│   │   ├── views/          # 页面组件
│   │   │   ├── Login.vue      # 登录/注册页面
│   │   │   ├── RoomList.vue   # 房间列表页面
│   │   │   ├── CreateRoom.vue # 创建房间页面
│   │   │   └── GameRoom.vue   # 游戏房间页面
│   │   ├── App.vue
│   │   └── main.js
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── run.bat            # 前端启动脚本
├── backend/                # Python 后端项目
│   ├── app.py             # Flask 主应用
│   ├── config.py          # 配置文件
│   ├── models.py          # 数据模型
│   ├── requirements.txt   # Python 依赖
│   └── run.bat            # 后端启动脚本
└── README.md
```

## 安装与运行

### 环境要求
- Node.js 16+
- Python 3.8+

### 步骤 1: 启动后端

```bash
cd backend

# 安装依赖
pip install -r requirements.txt

# 启动服务
python app.py
```

或直接双击运行 `backend/run.bat`

后端服务将在 `http://localhost:5000` 启动

### 步骤 2: 启动前端

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

或直接双击运行 `frontend/run.bat`

前端服务将在 `http://localhost:3000` 启动

### 步骤 3: 访问应用

打开浏览器访问 `http://localhost:3000`

## 使用说明

1. **注册/登录**：首次使用需要注册账号，已注册用户可直接登录
2. **创建房间**：点击"创建房间"按钮，设置房间名称、画布尺寸、色块大小，可实时预览
3. **加入房间**：从房间列表中点击任意房间加入
4. **开始创作**：
   - 在右侧工具栏选择颜色
   - 选择像素形状（方形、圆形、圆角、菱形）
   - 在左侧画布点击或拖拽进行绘制
5. **多人协作**：其他用户加入房间后，可实时看到彼此的创作

## API 接口

### 认证接口
- `POST /api/register` - 用户注册
- `POST /api/login` - 用户登录

### 房间接口
- `GET /api/rooms` - 获取房间列表
- `POST /api/rooms` - 创建房间
- `GET /api/rooms/<id>` - 获取房间详情
- `POST /api/rooms/<id>/join` - 加入房间
- `POST /api/rooms/<id>/leave` - 离开房间
- `PUT /api/rooms/<id>/sync` - 同步像素数据

### Socket.IO 事件
- `join` - 加入房间
- `leave` - 离开房间
- `pixel_update` - 像素更新
- `sync` - 同步数据
- `user_joined` - 用户加入通知
- `user_left` - 用户离开通知

## 配置说明

### 后端配置 (config.py)
- `MAX_ROOMS` - 最大房间数 (默认 100)
- `MAX_PLAYERS_PER_ROOM` - 每房间最大人数 (默认 5)
- `SYNC_INTERVAL` - 同步间隔秒数 (默认 1)
- `DEFAULT_PIXEL_COLOR` - 默认像素颜色
- `DEFAULT_PIXEL_SHAPE` - 默认像素形状

### 前端配置 (vite.config.js)
- API 代理已配置，`/api` 请求会代理到 `http://localhost:5000`

## 数据存储

数据以 JSON 文件形式存储在后端目录：
- `users.json` - 用户数据
- `rooms.json` - 房间数据（不含在线用户）

## 注意事项

1. 这是开发版本，密码以明文存储，生产环境建议加密
2. 数据存储在本地 JSON 文件，生产环境建议使用数据库
3. 实时同步依赖 Socket.IO，确保网络连接稳定
4. 画布尺寸建议不超过 64x64，过大可能影响性能
