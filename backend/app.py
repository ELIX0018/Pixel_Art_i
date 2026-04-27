from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
from config import Config
from models import User, Room, save_data, rooms_db
from models import add_player_to_room, remove_player_from_room, get_room_players, get_room_with_players, generate_guest_id
from models import get_player_pixel_count, increment_player_pixel_count, get_room_pixel_counts, reset_player_pixel_count
import json
from datetime import datetime

app = Flask(__name__)
app.config.from_object(Config)
CORS(app, resources={r"/api/*": {"origins": "*"}})
socketio = SocketIO(app, cors_allowed_origins="*", async_mode=Config.SOCKETIO_ASYNC_MODE)

print(f"[App] Starting with async_mode: {Config.SOCKETIO_ASYNC_MODE}")

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    user = User.create(username, password)
    if not user:
        return jsonify({'message': '用户名已存在'}), 400
    
    return jsonify({
        'message': '注册成功',
        'user': user.to_dict()
    }), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'message': '用户名和密码不能为空'}), 400
    
    user_data = User.get_by_username(username)
    if not user_data:
        return jsonify({'message': '用户不存在'}), 404
    
    if not User.verify_password(user_data, password):
        return jsonify({'message': '密码错误'}), 401
    
    return jsonify({
        'message': '登录成功',
        'user': {
            'id': user_data['id'],
            'username': user_data['username']
        }
    }), 200

@app.route('/api/rooms', methods=['GET'])
def get_rooms():
    rooms = Room.get_all()
    rooms_list = []
    for room in rooms:
        rooms_list.append({
            'id': room['id'],
            'name': room['name'],
            'width': room['width'],
            'height': room['height'],
            'pixelSize': room['pixelSize'],
            'creatorId': room['creatorId'],
            'status': 'playing' if len(room.get('players', [])) > 0 else 'waiting',
            'players': room.get('players', [])
        })
    print(f"[API] Get rooms: {len(rooms_list)} rooms")
    for r in rooms_list:
        print(f"  - Room {r['id']}: {r['name']}, players: {len(r['players'])}")
    return jsonify(rooms_list), 200

@app.route('/api/rooms', methods=['POST'])
def create_room():
    data = request.get_json()
    name = data.get('name', '未命名房间')
    width = data.get('width', 32)
    height = data.get('height', 32)
    pixel_size = data.get('pixelSize', 16)
    creator_id = data.get('creatorId')
    
    width = max(4, min(128, width))
    height = max(4, min(128, height))
    pixel_size = max(8, min(32, pixel_size))
    
    room = Room.create(name, width, height, pixel_size, creator_id or 'system')
    if not room:
        return jsonify({'message': '房间数量已达上限'}), 503
    
    room_dict = room.to_dict()
    room_dict['players'] = []
    
    print(f"[API] Created room: {room_dict['id']} - {room_dict['name']}")
    
    return jsonify({
        'message': '房间创建成功',
        'room': room_dict
    }), 201

@app.route('/api/rooms/<room_id>', methods=['GET'])
def get_room(room_id):
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    players = get_room_players(room_id)
    room['players'] = players
    room['status'] = 'playing' if len(players) > 0 else 'waiting'
    
    print(f"[API] Get room {room_id}: players={len(players)}")
    return jsonify(room), 200

@app.route('/api/rooms/<room_id>/state', methods=['GET'])
def get_room_state(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    players = get_room_players(room_id)
    pixel_counts = get_room_pixel_counts(room_id)
    
    return jsonify({
        'roomId': room_id,
        'pixels': room.get('pixels', []),
        'players': players,
        'pixelCounts': pixel_counts,
        'timestamp': int(datetime.now().timestamp() * 1000)
    }), 200

@app.route('/api/rooms/<room_id>/join', methods=['POST'])
def join_room_api(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    display_name = data.get('displayName')
    
    is_guest = False
    
    if not user_id:
        user_id = generate_guest_id()
        is_guest = True
        print(f"[API] Guest user joining: {user_id}, displayName: {display_name}")
    else:
        user_data = User.get_by_id(user_id)
        if not user_data and not display_name:
            return jsonify({'message': '用户不存在'}), 404
        print(f"[API] Registered user joining: {user_id}, displayName: {display_name}")
    
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    if not display_name:
        user_data = User.get_by_id(user_id)
        if user_data:
            display_name = user_data['username']
        else:
            display_name = f"访客{user_id[-4:]}"
    
    success, message, player_info = add_player_to_room(room_id, user_id, display_name, is_guest)
    
    if not success and message == '房间已满':
        return jsonify({'message': message}), 403
    
    players = get_room_players(room_id)
    
    print(f"[API] Player {display_name} joined room {room_id}, total players: {len(players)}")
    
    if player_info:
        socketio.emit('user_joined', {
            'roomId': room_id,
            'player': player_info
        }, room=room_id)
    
    return jsonify({
        'success': True,
        'message': message,
        'player': player_info,
        'players': players
    }), 200

@app.route('/api/rooms/<room_id>/leave', methods=['POST'])
def leave_room_api(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '需要用户ID'}), 400
    
    room = Room.get_by_id(room_id)
    if not room:
        return jsonify({'message': '房间不存在'}), 404
    
    remove_player_from_room(room_id, user_id)
    
    players = get_room_players(room_id)
    print(f"[API] Player {user_id} left room {room_id}, remaining players: {len(players)}")
    
    socketio.emit('user_left', {
        'roomId': room_id,
        'userId': str(user_id)
    }, room=room_id)
    
    return jsonify({
        'success': True,
        'message': '离开房间成功'
    }), 200

@app.route('/api/rooms/<room_id>/sync', methods=['PUT'])
def sync_room(room_id):
    data = request.get_json()
    pixels = data.get('pixels')
    user_id = data.get('userId')
    
    if pixels is None:
        return jsonify({'message': '需要像素数据'}), 400
    
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    current_pixels = room.get('pixels', [])
    
    if len(pixels) == len(current_pixels):
        updated_count = 0
        current_time = int(datetime.now().timestamp() * 1000)
        
        for i, pixel in enumerate(pixels):
            current_pixel = current_pixels[i]
            current_timestamp = current_pixel.get('modifiedAt', 0)
            new_timestamp = pixel.get('modifiedAt', current_time)
            
            if new_timestamp > current_timestamp:
                current_pixels[i] = {
                    'color': pixel['color'],
                    'shape': pixel['shape'],
                    'modifiedAt': new_timestamp,
                    'modifiedBy': user_id
                }
                updated_count += 1
        
        if updated_count > 0:
            room['pixels'] = current_pixels
            
            user_id_str = str(user_id) if user_id else None
            if user_id_str:
                for _ in range(updated_count):
                    increment_player_pixel_count(room_id, user_id_str)
                
                new_count = get_player_pixel_count(room_id, user_id_str)
                print(f"[API] Room {room_id} sync: {updated_count} pixels updated by {user_id_str}, new count: {new_count}")
                
                socketio.emit('pixel_count_update', {
                    'userId': user_id_str,
                    'count': new_count
                }, room=room_id)
            else:
                print(f"[API] Room {room_id} sync: {updated_count} pixels updated (no user_id)")
            
            save_data()
            
            socketio.emit('sync', {
                'roomId': room_id,
                'pixels': current_pixels
            }, room=room_id)
        
        return jsonify({
            'success': True,
            'message': '同步成功',
            'updatedCount': updated_count
        }), 200
    
    return jsonify({'message': '同步失败'}), 400

@socketio.on('connect')
def handle_connect():
    print(f"[SocketIO] Client connected: {request.sid}")

@socketio.on('join')
def on_join(data):
    room_id = data.get('roomId')
    user_id = data.get('userId')
    
    if room_id and user_id:
        join_room(room_id)
        print(f"[SocketIO] User {user_id} joined Socket.IO room {room_id}")
        
        room = get_room_with_players(room_id)
        if room:
            players = room.get('players', [])
            pixel_counts = get_room_pixel_counts(room_id)
            print(f"[SocketIO] Sending sync to {request.sid}: {len(players)} players, {len(room.get('pixels', []))} pixels")
            emit('sync', {
                'pixels': room.get('pixels', []),
                'players': players,
                'pixelCounts': pixel_counts
            }, room=request.sid)

@socketio.on('leave')
def on_leave(data):
    room_id = data.get('roomId')
    user_id = data.get('userId')
    
    if room_id and user_id:
        leave_room(room_id)
        print(f"[SocketIO] User {user_id} left Socket.IO room {room_id}")

@socketio.on('pixel_update')
def on_pixel_update(data):
    room_id = data.get('roomId')
    pixel_index = data.get('pixelIndex')
    pixel = data.get('pixel')
    timestamp = data.get('timestamp', 0)
    user_id = data.get('userId')
    
    if room_id is not None and pixel_index is not None and pixel:
        room_id = str(room_id)
        if room_id in rooms_db:
            room = rooms_db[room_id]
            pixels = room.get('pixels', [])
            if 0 <= pixel_index < len(pixels):
                current_pixel = pixels[pixel_index]
                current_timestamp = current_pixel.get('modifiedAt', 0)
                
                if timestamp >= current_timestamp:
                    user_id_str = str(user_id) if user_id else None
                    pixels[pixel_index] = {
                        'color': pixel['color'],
                        'shape': pixel['shape'],
                        'modifiedAt': timestamp,
                        'modifiedBy': user_id_str
                    }
                    room['pixels'] = pixels
                    save_data()
                    
                    new_count = 0
                    if user_id_str:
                        new_count = increment_player_pixel_count(room_id, user_id_str)
                    
                    print(f"[SocketIO] Pixel {pixel_index} updated in room {room_id} by {user_id_str}, timestamp: {timestamp}, count: {new_count}")
                    
                    emit('pixel_update', {
                        'pixelIndex': pixel_index,
                        'pixel': pixels[pixel_index],
                        'userId': user_id_str
                    }, room=room_id, skip_sid=request.sid)
                    
                    if user_id_str:
                        emit('pixel_count_update', {
                            'userId': user_id_str,
                            'count': new_count
                        }, room=room_id)
                else:
                    print(f"[SocketIO] Pixel {pixel_index} update ignored - newer version exists. Current: {current_timestamp}, Received: {timestamp}")

@app.route('/api/rooms/<room_id>/export/json', methods=['GET'])
def export_json(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    
    export_data = {
        'version': '1.0',
        'exportedAt': datetime.now().isoformat(),
        'room': {
            'id': room.get('id'),
            'name': room.get('name'),
            'width': room.get('width'),
            'height': room.get('height'),
            'pixelSize': room.get('pixelSize')
        },
        'pixels': []
    }
    
    for pixel in room.get('pixels', []):
        export_data['pixels'].append({
            'color': pixel['color'],
            'shape': pixel['shape']
        })
    
    return jsonify(export_data), 200

@app.route('/api/rooms/<room_id>/import/json', methods=['POST'])
def import_json(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    data = request.get_json()
    if not data or 'pixels' not in data:
        return jsonify({'message': '无效的导入数据'}), 400
    
    room = rooms_db[room_id]
    current_pixels = room.get('pixels', [])
    import_pixels = data.get('pixels', [])
    
    expected_count = room.get('width', 0) * room.get('height', 0)
    if len(import_pixels) != len(current_pixels):
        return jsonify({
            'message': f'像素数量不匹配。期望: {len(current_pixels)}, 实际: {len(import_pixels)}'
        }), 400
    
    current_time = int(datetime.now().timestamp() * 1000)
    user_id = data.get('userId')
    
    for i, pixel in enumerate(import_pixels):
        current_pixels[i] = {
            'color': pixel.get('color', Config.DEFAULT_PIXEL_COLOR),
            'shape': pixel.get('shape', Config.DEFAULT_PIXEL_SHAPE),
            'modifiedAt': current_time,
            'modifiedBy': user_id
        }
    
    room['pixels'] = current_pixels
    save_data()
    
    socketio.emit('sync', {
        'roomId': room_id,
        'pixels': current_pixels
    }, room=room_id)
    
    print(f"[API] Room {room_id} imported with {len(import_pixels)} pixels by {user_id}")
    
    return jsonify({
        'success': True,
        'message': '导入成功',
        'importedCount': len(import_pixels)
    }), 200

@socketio.on('disconnect')
def handle_disconnect():
    print(f"[SocketIO] Client disconnected: {request.sid}")

if __name__ == '__main__':
    print('=' * 50)
    print('  Pixel Art Multiplayer Server')
    print('=' * 50)
    print(f'Python version: {__import__("sys").version}')
    print(f'Async mode: {Config.SOCKETIO_ASYNC_MODE}')
    print(f'HTTP server: http://localhost:5000')
    print(f'WebSocket: ws://localhost:5000')
    print('=' * 50)
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
