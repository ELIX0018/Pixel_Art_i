from flask import Flask, request, jsonify
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
from config import Config
from models import User, Room, save_data, rooms_db, shared_artworks_db
from models import add_player_to_room, remove_player_from_room, get_room_players, get_room_with_players, generate_guest_id
from models import get_player_pixel_count, increment_player_pixel_count, get_room_pixel_counts, reset_player_pixel_count
from models import is_room_owner, is_user_banned, ban_user, unban_user, can_user_appeal, submit_appeal, handle_appeal, get_pending_appeals
from models import toggle_download_restriction, toggle_private, dissolve_room
from models import SharedArtwork, add_rating, add_comment, get_user_rating
from models import Portfolio, PortfolioJoinRequest, Notification
from models import create_portfolio_update_notification, create_join_request_notification, create_request_result_notification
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
    current_user_id = request.args.get('userId')
    
    for room in rooms:
        is_owner = str(room.get('creatorId', '')) == str(current_user_id) if current_user_id else False
        is_private = room.get('isPrivate', False)
        is_dissolved = room.get('isDissolved', False)
        
        if is_dissolved:
            continue
        
        if is_private and not is_owner:
            continue
        
        rooms_list.append({
            'id': room['id'],
            'name': room['name'],
            'width': room['width'],
            'height': room['height'],
            'pixelSize': room['pixelSize'],
            'creatorId': room['creatorId'],
            'status': 'playing' if len(room.get('players', [])) > 0 else 'waiting',
            'players': room.get('players', []),
            'isPrivate': room.get('isPrivate', False),
            'isDownloadRestricted': room.get('isDownloadRestricted', False),
            'isDissolved': room.get('isDissolved', False)
        })
    print(f"[API] Get rooms: {len(rooms_list)} rooms (filtered by privacy)")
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
    
    user_id = request.args.get('userId')
    is_owner = str(room.get('creatorId', '')) == str(user_id) if user_id else False
    
    if room.get('isDissolved', False):
        return jsonify({'message': '该房间已解散'}), 403
    
    if room.get('isPrivate', False) and not is_owner:
        return jsonify({'message': '该房间为私密房间，只有房主可进入'}), 403
    
    if user_id and is_user_banned(room_id, user_id):
        return jsonify({
            'message': '您已被房主封禁，无法进入该房间',
            'canAppeal': can_user_appeal(room_id, user_id)
        }), 403
    
    players = get_room_players(room_id)
    room['players'] = players
    room['status'] = 'playing' if len(players) > 0 else 'waiting'
    
    print(f"[API] Get room {room_id}: players={len(players)}, isOwner={is_owner}")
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
    
    if room.get('isDissolved', False):
        return jsonify({'message': '该房间已解散'}), 403
    
    is_owner = str(room.get('creatorId', '')) == str(user_id)
    
    if room.get('isPrivate', False) and not is_owner:
        return jsonify({'message': '该房间为私密房间，只有房主可进入'}), 403
    
    if is_user_banned(room_id, user_id):
        return jsonify({
            'message': '您已被房主封禁，无法加入该房间',
            'canAppeal': can_user_appeal(room_id, user_id)
        }), 403
    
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
        'players': players,
        'isOwner': is_owner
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

@app.route('/api/rooms/<room_id>/kick', methods=['POST'])
def kick_user(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    target_user_id = data.get('targetUserId')
    reason = data.get('reason')
    
    if not operator_id or not target_user_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    remove_player_from_room(room_id, target_user_id)
    
    socketio.emit('user_left', {
        'roomId': room_id,
        'userId': str(target_user_id)
    }, room=room_id)
    
    socketio.emit('user_kicked', {
        'roomId': room_id,
        'userId': str(target_user_id),
        'reason': reason
    }, room=room_id)
    
    print(f"[API] User {target_user_id} kicked from room {room_id} by owner {operator_id}")
    return jsonify({
        'success': True,
        'message': '用户已被踢出房间'
    }), 200

@app.route('/api/rooms/<room_id>/ban', methods=['POST'])
def ban_user_api(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    target_user_id = data.get('targetUserId')
    reason = data.get('reason')
    
    if not operator_id or not target_user_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    success, message = ban_user(room_id, target_user_id, reason)
    
    if success:
        socketio.emit('user_left', {
            'roomId': room_id,
            'userId': str(target_user_id)
        }, room=room_id)
        
        print(f"[API] User {target_user_id} banned from room {room_id} by owner {operator_id}")
    
    return jsonify({
        'success': success,
        'message': message
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/unban', methods=['POST'])
def unban_user_api(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    target_user_id = data.get('targetUserId')
    
    if not operator_id or not target_user_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    success, message = unban_user(room_id, target_user_id)
    
    print(f"[API] User {target_user_id} unbanned from room {room_id} by owner {operator_id}")
    return jsonify({
        'success': success,
        'message': message
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/appeal', methods=['POST'])
def submit_appeal_api(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    reason = data.get('reason')
    display_name = data.get('displayName')
    
    if not user_id or not reason:
        return jsonify({'message': '缺少必要参数'}), 400
    
    success, message, appeal = submit_appeal(room_id, user_id, reason, display_name)
    
    if success:
        print(f"[API] User {user_id} submitted appeal for room {room_id}")
    
    return jsonify({
        'success': success,
        'message': message,
        'appeal': appeal
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/appeals/pending', methods=['GET'])
def get_pending_appeals_api(room_id):
    operator_id = request.args.get('operatorId')
    
    if not operator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以查看申诉'}), 403
    
    pending = get_pending_appeals(room_id)
    return jsonify({
        'success': True,
        'appeals': pending
    }), 200

@app.route('/api/rooms/<room_id>/appeals/<appeal_id>/handle', methods=['POST'])
def handle_appeal_api(room_id, appeal_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    action = data.get('action')
    
    if not operator_id or not action:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以处理申诉'}), 403
    
    if action not in ['approved', 'rejected']:
        return jsonify({'message': '无效的操作'}), 400
    
    success, message, appeal = handle_appeal(room_id, appeal_id, action)
    
    if success:
        print(f"[API] Appeal {appeal_id} handled by owner {operator_id} with action {action}")
    
    return jsonify({
        'success': success,
        'message': message,
        'appeal': appeal
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/download-restriction', methods=['POST'])
def toggle_download_restriction_api(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    
    if not operator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    success, is_restricted = toggle_download_restriction(room_id)
    
    if success:
        print(f"[API] Download restriction for room {room_id} set to {is_restricted} by owner {operator_id}")
        socketio.emit('room_settings_update', {
            'roomId': room_id,
            'isDownloadRestricted': is_restricted
        }, room=room_id)
    
    return jsonify({
        'success': success,
        'isDownloadRestricted': is_restricted,
        'message': '下载限制已更新' if success else '操作失败'
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/private', methods=['POST'])
def toggle_private_api(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    
    if not operator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    success, is_private = toggle_private(room_id)
    
    if success:
        print(f"[API] Room {room_id} privacy set to {is_private} by owner {operator_id}")
        socketio.emit('room_settings_update', {
            'roomId': room_id,
            'isPrivate': is_private
        }, room=room_id)
    
    return jsonify({
        'success': success,
        'isPrivate': is_private,
        'message': '房间私密性已更新' if success else '操作失败'
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/dissolve', methods=['POST'])
def dissolve_room_api(room_id):
    data = request.get_json()
    operator_id = data.get('operatorId')
    
    if not operator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以执行此操作'}), 403
    
    success, message = dissolve_room(room_id)
    
    if success:
        print(f"[API] Room {room_id} dissolved by owner {operator_id}")
        socketio.emit('room_dissolved', {
            'roomId': room_id
        }, room=room_id)
    
    return jsonify({
        'success': success,
        'message': message
    }), 200 if success else 400

@app.route('/api/rooms/<room_id>/can-download', methods=['GET'])
def check_download_permission(room_id):
    user_id = request.args.get('userId')
    
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    is_owner = str(room.get('creatorId', '')) == str(user_id)
    is_restricted = room.get('isDownloadRestricted', False)
    
    can_download = is_owner or not is_restricted
    
    return jsonify({
        'success': True,
        'canDownload': can_download,
        'isOwner': is_owner,
        'isDownloadRestricted': is_restricted
    }), 200

@app.route('/api/rooms/<room_id>/banned', methods=['GET'])
def get_banned_users(room_id):
    operator_id = request.args.get('operatorId')
    
    if not operator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not is_room_owner(room_id, operator_id):
        return jsonify({'message': '只有房主可以查看封禁列表'}), 403
    
    room_id = str(room_id)
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    banned_users = rooms_db[room_id].get('bannedUsers', {})
    
    return jsonify({
        'success': True,
        'bannedUsers': banned_users
    }), 200

@socketio.on('disconnect')
def handle_disconnect():
    print(f"[SocketIO] Client disconnected: {request.sid}")

@app.route('/api/rooms/<room_id>/share', methods=['POST'])
def share_artwork(room_id):
    data = request.get_json()
    user_id = data.get('userId')
    thumbnail = data.get('thumbnail')
    
    if not user_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    room_id = str(room_id)
    user_id = str(user_id)
    
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    
    if room.get('isDissolved', False):
        return jsonify({'message': '该房间已解散'}), 403
    
    if not is_room_owner(room_id, user_id):
        return jsonify({'message': '只有房主可以分享作品'}), 403
    
    if room.get('isPrivate', False):
        return jsonify({'message': '请先关闭私密模式再分享作品'}), 400
    
    existing_artworks = SharedArtwork.get_by_room_id(room_id)
    if existing_artworks:
        return jsonify({
            'message': '该房间作品已分享到社区',
            'existingArtwork': existing_artworks[0]
        }), 400
    
    creator_name = room.get('creatorId', '')
    user_data = User.get_by_id(creator_name)
    if user_data:
        creator_name = user_data.get('username', creator_name)
    
    artwork = SharedArtwork.create(
        room_id=room_id,
        room_name=room.get('name', '未命名作品'),
        creator_id=room.get('creatorId', ''),
        creator_name=creator_name,
        pixels=room.get('pixels', []),
        width=room.get('width', 32),
        height=room.get('height', 32),
        pixel_size=room.get('pixelSize', 16),
        thumbnail=thumbnail
    )
    
    artwork_dict = artwork.to_dict()
    
    print(f"[API] Room {room_id} shared to community by owner {user_id}")
    
    return jsonify({
        'success': True,
        'message': '作品已成功分享到社区',
        'artwork': artwork_dict
    }), 201

@app.route('/api/shared-artworks', methods=['GET'])
def get_shared_artworks():
    artworks = SharedArtwork.get_all()
    
    result = []
    for artwork in artworks:
        result.append({
            'id': artwork['id'],
            'roomId': artwork['roomId'],
            'roomName': artwork['roomName'],
            'creatorId': artwork['creatorId'],
            'creatorName': artwork['creatorName'],
            'width': artwork['width'],
            'height': artwork['height'],
            'pixelSize': artwork['pixelSize'],
            'thumbnail': artwork['thumbnail'],
            'averageRating': artwork['averageRating'],
            'ratingCount': artwork['ratingCount'],
            'commentCount': artwork['commentCount'],
            'createdAt': artwork['createdAt']
        })
    
    print(f"[API] Get shared artworks: {len(result)} artworks")
    return jsonify(result), 200

@app.route('/api/shared-artworks/<artwork_id>', methods=['GET'])
def get_shared_artwork(artwork_id):
    user_id = request.args.get('userId')
    
    artwork = SharedArtwork.get_by_id(artwork_id)
    
    if not artwork:
        return jsonify({'message': '作品不存在'}), 404
    
    result = {
        'id': artwork['id'],
        'roomId': artwork['roomId'],
        'roomName': artwork['roomName'],
        'creatorId': artwork['creatorId'],
        'creatorName': artwork['creatorName'],
        'pixels': artwork['pixels'],
        'width': artwork['width'],
        'height': artwork['height'],
        'pixelSize': artwork['pixelSize'],
        'thumbnail': artwork['thumbnail'],
        'averageRating': artwork['averageRating'],
        'ratingCount': artwork['ratingCount'],
        'commentCount': artwork['commentCount'],
        'comments': artwork.get('comments', []),
        'createdAt': artwork['createdAt']
    }
    
    if user_id:
        user_rating = get_user_rating(artwork_id, user_id)
        if user_rating:
            result['myRating'] = user_rating.get('rating')
        else:
            result['myRating'] = None
    
    print(f"[API] Get shared artwork {artwork_id}")
    return jsonify(result), 200

@app.route('/api/shared-artworks/<artwork_id>/rate', methods=['POST'])
def rate_artwork(artwork_id):
    data = request.get_json()
    user_id = data.get('userId')
    rating = data.get('rating')
    username = data.get('username')
    
    if not user_id or rating is None:
        return jsonify({'message': '缺少必要参数'}), 400
    
    try:
        rating = float(rating)
        if rating < 1 or rating > 5:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({'message': '评分必须在1-5之间'}), 400
    
    success, message, rating_data = add_rating(artwork_id, user_id, rating, username)
    
    if not success:
        return jsonify({'message': message}), 400
    
    artwork = SharedArtwork.get_by_id(artwork_id)
    
    print(f"[API] Artwork {artwork_id} rated {rating} by user {user_id}")
    
    return jsonify({
        'success': True,
        'message': message,
        'rating': rating_data,
        'averageRating': artwork['averageRating'],
        'ratingCount': artwork['ratingCount']
    }), 200

@app.route('/api/shared-artworks/<artwork_id>/comment', methods=['POST'])
def comment_artwork(artwork_id):
    data = request.get_json()
    user_id = data.get('userId')
    content = data.get('content')
    username = data.get('username')
    
    if not user_id or not content:
        return jsonify({'message': '缺少必要参数'}), 400
    
    success, message, comment = add_comment(artwork_id, user_id, content, username)
    
    if not success:
        return jsonify({'message': message}), 400
    
    artwork = SharedArtwork.get_by_id(artwork_id)
    
    print(f"[API] Artwork {artwork_id} commented by user {user_id}")
    
    return jsonify({
        'success': True,
        'message': message,
        'comment': comment,
        'commentCount': artwork['commentCount']
    }), 200

@app.route('/api/shared-artworks/<artwork_id>/my-rating', methods=['GET'])
def get_my_rating(artwork_id):
    user_id = request.args.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    rating = get_user_rating(artwork_id, user_id)
    
    return jsonify({
        'success': True,
        'rating': rating.get('rating') if rating else None
    }), 200

@app.route('/api/rooms/<room_id>/share-status', methods=['GET'])
def get_share_status(room_id):
    room_id = str(room_id)
    
    if room_id not in rooms_db:
        return jsonify({'message': '房间不存在'}), 404
    
    room = rooms_db[room_id]
    is_private = room.get('isPrivate', False)
    
    existing_artworks = SharedArtwork.get_by_room_id(room_id)
    is_shared = len(existing_artworks) > 0
    
    result = {
        'isPrivate': is_private,
        'isShared': is_shared,
        'canShare': not is_private and not is_shared
    }
    
    if is_shared and existing_artworks:
        result['artworkId'] = existing_artworks[0]['id']
    
    return jsonify(result), 200


@app.route('/api/portfolios', methods=['GET'])
def get_portfolios():
    user_id = request.args.get('userId')
    filter_type = request.args.get('filter', 'all')
    
    portfolios = []
    
    if filter_type == 'my' and user_id:
        portfolios = Portfolio.get_by_creator(user_id)
    elif filter_type == 'followed' and user_id:
        portfolios = Portfolio.get_followed_by_user(user_id)
    else:
        portfolios = Portfolio.get_all()
    
    result = []
    for portfolio in portfolios:
        artworks_info = []
        for artwork_id in portfolio.get('artworkIds', []):
            artwork = SharedArtwork.get_by_id(artwork_id)
            if artwork:
                artworks_info.append({
                    'id': artwork['id'],
                    'roomName': artwork['roomName'],
                    'thumbnail': artwork.get('thumbnail')
                })
        
        result.append({
            'id': portfolio['id'],
            'name': portfolio['name'],
            'description': portfolio['description'],
            'creatorId': portfolio['creatorId'],
            'creatorName': portfolio['creatorName'],
            'artworkCount': len(portfolio.get('artworkIds', [])),
            'artworks': artworks_info[:3],
            'followerCount': len(portfolio.get('followerIds', [])),
            'editorCount': len(portfolio.get('editors', [])),
            'createdAt': portfolio['createdAt'],
            'updatedAt': portfolio['updatedAt']
        })
    
    print(f"[API] Get portfolios: {len(result)} portfolios (filter: {filter_type})")
    return jsonify(result), 200


@app.route('/api/portfolios', methods=['POST'])
def create_portfolio():
    data = request.get_json()
    name = data.get('name')
    description = data.get('description', '')
    creator_id = data.get('creatorId')
    
    if not name or not creator_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    user = User.get_by_id(creator_id)
    if not user:
        return jsonify({'message': '用户不存在'}), 404
    
    portfolio = Portfolio.create(name, description, creator_id, user.get('username', creator_id))
    
    print(f"[API] Created portfolio {portfolio.id}: {name}")
    return jsonify({
        'success': True,
        'message': '作品集创建成功',
        'portfolio': portfolio.to_dict()
    }), 201


@app.route('/api/portfolios/<portfolio_id>', methods=['GET'])
def get_portfolio(portfolio_id):
    portfolio = Portfolio.get_by_id(portfolio_id)
    
    if not portfolio:
        return jsonify({'message': '作品集不存在'}), 404
    
    user_id = request.args.get('userId')
    
    artworks_info = []
    for artwork_id in portfolio.get('artworkIds', []):
        artwork = SharedArtwork.get_by_id(artwork_id)
        if artwork:
            artworks_info.append({
                'id': artwork['id'],
                'roomId': artwork['roomId'],
                'roomName': artwork['roomName'],
                'thumbnail': artwork.get('thumbnail'),
                'width': artwork['width'],
                'height': artwork['height'],
                'averageRating': artwork.get('averageRating'),
                'ratingCount': artwork.get('ratingCount')
            })
    
    is_following = False
    can_edit = False
    is_owner = False
    
    if user_id:
        is_following = user_id in portfolio.get('followerIds', [])
        can_edit = Portfolio.can_edit(portfolio_id, user_id)
        is_owner = Portfolio.is_owner(portfolio_id, user_id)
    
    result = {
        'id': portfolio['id'],
        'name': portfolio['name'],
        'description': portfolio['description'],
        'creatorId': portfolio['creatorId'],
        'creatorName': portfolio['creatorName'],
        'artworks': artworks_info,
        'artworkCount': len(artworks_info),
        'followers': portfolio.get('followerIds', []),
        'followerCount': len(portfolio.get('followerIds', [])),
        'editors': portfolio.get('editors', []),
        'editorCount': len(portfolio.get('editors', [])),
        'createdAt': portfolio['createdAt'],
        'updatedAt': portfolio['updatedAt'],
        'isFollowing': is_following,
        'canEdit': can_edit,
        'isOwner': is_owner
    }
    
    print(f"[API] Get portfolio {portfolio_id}")
    return jsonify(result), 200


@app.route('/api/portfolios/<portfolio_id>', methods=['PUT'])
def update_portfolio(portfolio_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    if not Portfolio.is_owner(portfolio_id, user_id):
        return jsonify({'message': '只有作品集创建者可以编辑'}), 403
    
    update_data = {}
    if 'name' in data:
        update_data['name'] = data['name']
    if 'description' in data:
        update_data['description'] = data['description']
    
    success, result = Portfolio.update(portfolio_id, update_data)
    
    if not success:
        return jsonify({'message': result}), 400
    
    print(f"[API] Updated portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '作品集更新成功',
        'portfolio': result
    }), 200


@app.route('/api/portfolios/<portfolio_id>/artworks', methods=['POST'])
def add_artwork_to_portfolio(portfolio_id):
    data = request.get_json()
    user_id = data.get('userId')
    artwork_id = data.get('artworkId')
    
    if not user_id or not artwork_id:
        return jsonify({'message': '缺少必要参数'}), 400
    
    if not Portfolio.can_edit(portfolio_id, user_id):
        return jsonify({'message': '您没有编辑此作品集的权限'}), 403
    
    artwork = SharedArtwork.get_by_id(artwork_id)
    if not artwork:
        return jsonify({'message': '作品不存在'}), 404
    
    success, result = Portfolio.add_artwork(portfolio_id, artwork_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    create_portfolio_update_notification(portfolio_id, artwork.get('roomName', '作品'))
    
    print(f"[API] Added artwork {artwork_id} to portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '作品已添加到作品集',
        'portfolio': result
    }), 200


@app.route('/api/portfolios/<portfolio_id>/artworks/<artwork_id>', methods=['DELETE'])
def remove_artwork_from_portfolio(portfolio_id, artwork_id):
    user_id = request.args.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    if not Portfolio.can_edit(portfolio_id, user_id):
        return jsonify({'message': '您没有编辑此作品集的权限'}), 403
    
    success, result = Portfolio.remove_artwork(portfolio_id, artwork_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    print(f"[API] Removed artwork {artwork_id} from portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '作品已从作品集移除',
        'portfolio': result
    }), 200


@app.route('/api/portfolios/<portfolio_id>/follow', methods=['POST'])
def follow_portfolio(portfolio_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    portfolio = Portfolio.get_by_id(portfolio_id)
    if not portfolio:
        return jsonify({'message': '作品集不存在'}), 404
    
    success, result = Portfolio.follow(portfolio_id, user_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    print(f"[API] User {user_id} followed portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '关注成功',
        'followerCount': len(result.get('followerIds', []))
    }), 200


@app.route('/api/portfolios/<portfolio_id>/unfollow', methods=['POST'])
def unfollow_portfolio(portfolio_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    portfolio = Portfolio.get_by_id(portfolio_id)
    if not portfolio:
        return jsonify({'message': '作品集不存在'}), 404
    
    success, result = Portfolio.unfollow(portfolio_id, user_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    print(f"[API] User {user_id} unfollowed portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '取消关注成功',
        'followerCount': len(result.get('followerIds', []))
    }), 200


@app.route('/api/portfolios/<portfolio_id>/join-request', methods=['POST'])
def submit_join_request(portfolio_id):
    data = request.get_json()
    user_id = data.get('userId')
    username = data.get('username')
    message = data.get('message', '')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    portfolio = Portfolio.get_by_id(portfolio_id)
    if not portfolio:
        return jsonify({'message': '作品集不存在'}), 404
    
    if Portfolio.is_owner(portfolio_id, user_id) or Portfolio.is_editor(portfolio_id, user_id):
        return jsonify({'message': '您已是该作品集的成员'}), 400
    
    user = User.get_by_id(user_id)
    if not username and user:
        username = user.get('username', f"用户{user_id}")
    
    success, result = PortfolioJoinRequest.create(portfolio_id, user_id, username, message)
    
    if not success:
        return jsonify({'message': result}), 400
    
    create_join_request_notification(portfolio_id, username)
    
    print(f"[API] User {user_id} submitted join request for portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '申请已提交，等待创建者审批',
        'request': result
    }), 200


@app.route('/api/portfolios/<portfolio_id>/join-requests', methods=['GET'])
def get_join_requests(portfolio_id):
    user_id = request.args.get('userId')
    status = request.args.get('status', 'pending')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    if not Portfolio.is_owner(portfolio_id, user_id):
        return jsonify({'message': '只有作品集创建者可以查看申请'}), 403
    
    requests = PortfolioJoinRequest.get_by_portfolio(portfolio_id)
    
    if status == 'pending':
        requests = [r for r in requests if r.get('status') == 'pending']
    elif status == 'all':
        pass
    else:
        requests = [r for r in requests if r.get('status') == status]
    
    print(f"[API] Get join requests for portfolio {portfolio_id}: {len(requests)}")
    return jsonify({
        'success': True,
        'requests': requests
    }), 200


@app.route('/api/portfolios/<portfolio_id>/join-requests/<request_id>/approve', methods=['POST'])
def approve_join_request(portfolio_id, request_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    if not Portfolio.is_owner(portfolio_id, user_id):
        return jsonify({'message': '只有作品集创建者可以审批申请'}), 403
    
    success, result = PortfolioJoinRequest.handle(request_id, 'approved', user_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    portfolio = Portfolio.get_by_id(portfolio_id)
    if portfolio and result:
        create_request_result_notification(result.get('userId'), portfolio.get('name'), True)
    
    print(f"[API] Approved join request {request_id} for portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '申请已批准',
        'request': result
    }), 200


@app.route('/api/portfolios/<portfolio_id>/join-requests/<request_id>/reject', methods=['POST'])
def reject_join_request(portfolio_id, request_id):
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    if not Portfolio.is_owner(portfolio_id, user_id):
        return jsonify({'message': '只有作品集创建者可以审批申请'}), 403
    
    success, result = PortfolioJoinRequest.handle(request_id, 'rejected', user_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    portfolio = Portfolio.get_by_id(portfolio_id)
    if portfolio and result:
        create_request_result_notification(result.get('userId'), portfolio.get('name'), False)
    
    print(f"[API] Rejected join request {request_id} for portfolio {portfolio_id}")
    return jsonify({
        'success': True,
        'message': '申请已拒绝',
        'request': result
    }), 200


@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    user_id = request.args.get('userId')
    unread_only = request.args.get('unreadOnly', 'false').lower() == 'true'
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    notifications = Notification.get_by_user(user_id, unread_only=unread_only)
    
    print(f"[API] Get notifications for user {user_id}: {len(notifications)}")
    return jsonify({
        'success': True,
        'notifications': notifications
    }), 200


@app.route('/api/notifications/unread-count', methods=['GET'])
def get_unread_count():
    user_id = request.args.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    count = Notification.get_unread_count(user_id)
    
    print(f"[API] Get unread count for user {user_id}: {count}")
    return jsonify({
        'success': True,
        'count': count
    }), 200


@app.route('/api/notifications/<notification_id>/read', methods=['POST'])
def mark_notification_read(notification_id):
    success, result = Notification.mark_as_read(notification_id)
    
    if not success:
        return jsonify({'message': result}), 400
    
    print(f"[API] Marked notification {notification_id} as read")
    return jsonify({
        'success': True,
        'message': '已标记为已读',
        'notification': result
    }), 200


@app.route('/api/notifications/read-all', methods=['POST'])
def mark_all_notifications_read():
    data = request.get_json()
    user_id = data.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    count = Notification.mark_all_as_read(user_id)
    
    print(f"[API] Marked {count} notifications as read for user {user_id}")
    return jsonify({
        'success': True,
        'message': f'已标记 {count} 条通知为已读',
        'count': count
    }), 200


@app.route('/api/user/artworks', methods=['GET'])
def get_user_artworks():
    user_id = request.args.get('userId')
    
    if not user_id:
        return jsonify({'message': '缺少用户ID'}), 400
    
    all_artworks = SharedArtwork.get_all()
    user_artworks = []
    
    for artwork in all_artworks:
        if artwork.get('creatorId') == user_id:
            user_artworks.append({
                'id': artwork['id'],
                'roomId': artwork['roomId'],
                'roomName': artwork['roomName'],
                'thumbnail': artwork.get('thumbnail'),
                'width': artwork['width'],
                'height': artwork['height'],
                'averageRating': artwork.get('averageRating'),
                'ratingCount': artwork.get('ratingCount'),
                'createdAt': artwork.get('createdAt')
            })
    
    print(f"[API] Get user artworks for user {user_id}: {len(user_artworks)}")
    return jsonify({
        'success': True,
        'artworks': user_artworks
    }), 200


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
