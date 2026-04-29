import json
import os
import uuid
from datetime import datetime
from config import Config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, 'users.json')
ROOMS_FILE = os.path.join(BASE_DIR, 'rooms.json')
SHARED_ARTWORKS_FILE = os.path.join(BASE_DIR, 'shared_artworks.json')

users_db = {}
rooms_db = {}
shared_artworks_db = {}
online_players = {}
player_pixel_counts = {}
next_user_id = 1
next_room_id = 1
next_artwork_id = 1
guest_counter = 0

def load_data():
    global users_db, rooms_db, shared_artworks_db, online_players, player_pixel_counts, next_user_id, next_room_id, next_artwork_id, guest_counter
    
    users_db = {}
    rooms_db = {}
    shared_artworks_db = {}
    online_players = {}
    player_pixel_counts = {}
    next_user_id = 1
    next_room_id = 1
    next_artwork_id = 1
    guest_counter = 0
    
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    users_db = json.loads(content)
                if users_db:
                    next_user_id = max(int(uid) for uid in users_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load users.json: {e}, starting with empty database")
            users_db = {}
    
    if os.path.exists(ROOMS_FILE):
        try:
            with open(ROOMS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    rooms_db = json.loads(content)
                if rooms_db:
                    next_room_id = max(int(rid) for rid in rooms_db.keys()) + 1
            for room_id in rooms_db.keys():
                online_players[room_id] = []
                room = rooms_db[room_id]
                
                if 'pixelCounts' in room:
                    player_pixel_counts[room_id] = room['pixelCounts']
                    print(f"[Models] Loaded pixel counts for room {room_id}: {room['pixelCounts']}")
                else:
                    player_pixel_counts[room_id] = {}
                
                if room and 'pixels' in room:
                    pixels_updated = 0
                    for pixel in room['pixels']:
                        if 'modifiedAt' not in pixel:
                            pixel['modifiedAt'] = 0
                            pixels_updated += 1
                        if 'modifiedBy' not in pixel:
                            pixel['modifiedBy'] = None
                            pixels_updated += 1
                    if pixels_updated > 0:
                        print(f"[Models] Updated {pixels_updated} pixels in room {room_id} for backward compatibility")
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load rooms.json: {e}, starting with empty database")
            rooms_db = {}
    
    if os.path.exists(SHARED_ARTWORKS_FILE):
        try:
            with open(SHARED_ARTWORKS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    shared_artworks_db = json.loads(content)
                
                for artwork_id in shared_artworks_db:
                    artwork = shared_artworks_db[artwork_id]
                    ratings = artwork.get('ratings', [])
                    comments = artwork.get('comments', [])
                    
                    total_ratings = len(ratings)
                    avg_rating = sum(r['rating'] for r in ratings) / total_ratings if total_ratings > 0 else 0
                    
                    artwork['averageRating'] = round(avg_rating, 1)
                    artwork['ratingCount'] = total_ratings
                    artwork['commentCount'] = len(comments)
                
                if shared_artworks_db:
                    next_artwork_id = max(int(aid) for aid in shared_artworks_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load shared_artworks.json: {e}, starting with empty database")
            shared_artworks_db = {}
    
    print(f"[Models] Loaded {len(users_db)} users, {len(rooms_db)} rooms, {len(shared_artworks_db)} shared artworks")

def save_data():
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_db, f, ensure_ascii=False, indent=2)
    
    for room_id in rooms_db.keys():
        if room_id in player_pixel_counts:
            rooms_db[room_id]['pixelCounts'] = player_pixel_counts[room_id]
    
    with open(ROOMS_FILE, 'w', encoding='utf-8') as f:
        json.dump(rooms_db, f, ensure_ascii=False, indent=2)
    
    with open(SHARED_ARTWORKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(shared_artworks_db, f, ensure_ascii=False, indent=2)
    
    print(f"[Models] Saved {len(users_db)} users, {len(rooms_db)} rooms, {len(shared_artworks_db)} shared artworks, pixel counts: {player_pixel_counts}")

def generate_guest_id():
    global guest_counter
    guest_counter += 1
    return f"guest_{guest_counter}_{uuid.uuid4().hex[:8]}"

def get_room_with_players(room_id):
    room = rooms_db.get(str(room_id))
    if not room:
        return None
    
    room_copy = room.copy()
    room_copy['players'] = online_players.get(str(room_id), [])
    return room_copy

def get_all_rooms_with_players():
    result = []
    for room_id, room in rooms_db.items():
        room_copy = room.copy()
        room_copy['players'] = online_players.get(room_id, [])
        result.append(room_copy)
    return result

def add_player_to_room(room_id, user_id, display_name=None, is_guest=False):
    room_id = str(room_id)
    user_id = str(user_id)
    
    if room_id not in rooms_db:
        return False, '房间不存在', None
    
    if room_id not in online_players:
        online_players[room_id] = []
    
    players = online_players[room_id]
    
    if len(players) >= Config.MAX_PLAYERS_PER_ROOM:
        return False, '房间已满', None
    
    for player in players:
        if player['id'] == user_id:
            return True, '已在房间中', player
    
    if display_name is None:
        user_data = users_db.get(user_id)
        if user_data:
            display_name = user_data['username']
        else:
            display_name = f"用户{user_id}"
    
    player_info = {
        'id': user_id,
        'username': display_name,
        'isGuest': is_guest
    }
    players.append(player_info)
    online_players[room_id] = players
    
    print(f"[Models] Player {display_name} ({'guest' if is_guest else 'user'}) joined room {room_id}, players: {len(players)}")
    return True, '加入成功', player_info

def remove_player_from_room(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    
    if room_id not in online_players:
        return True
    
    player_info = None
    for p in online_players[room_id]:
        if p['id'] == user_id:
            player_info = p
            break
    
    online_players[room_id] = [p for p in online_players[room_id] if p['id'] != user_id]
    
    if player_info:
        print(f"[Models] Player {player_info.get('username', user_id)} left room {room_id}, players: {len(online_players[room_id])}")
    return True

def get_room_players(room_id):
    return online_players.get(str(room_id), [])

def get_player_pixel_count(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in player_pixel_counts:
        return 0
    return player_pixel_counts[room_id].get(user_id, 0)

def increment_player_pixel_count(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in player_pixel_counts:
        player_pixel_counts[room_id] = {}
    if user_id not in player_pixel_counts[room_id]:
        player_pixel_counts[room_id][user_id] = 0
    player_pixel_counts[room_id][user_id] += 1
    return player_pixel_counts[room_id][user_id]

def get_room_pixel_counts(room_id):
    room_id = str(room_id)
    return player_pixel_counts.get(room_id, {})

def reset_player_pixel_count(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id in player_pixel_counts and user_id in player_pixel_counts[room_id]:
        player_pixel_counts[room_id][user_id] = 0

def is_room_owner(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in rooms_db:
        return False
    return rooms_db[room_id].get('creatorId') == user_id

def is_user_banned(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in rooms_db:
        return False
    banned_users = rooms_db[room_id].get('bannedUsers', {})
    return user_id in banned_users

def ban_user(room_id, user_id, reason=None):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    if 'bannedUsers' not in rooms_db[room_id]:
        rooms_db[room_id]['bannedUsers'] = {}
    
    rooms_db[room_id]['bannedUsers'][user_id] = {
        'reason': reason,
        'bannedAt': datetime.now().isoformat()
    }
    
    remove_player_from_room(room_id, user_id)
    save_data()
    return True, '用户已被封禁'

def unban_user(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    if 'bannedUsers' in rooms_db[room_id] and user_id in rooms_db[room_id]['bannedUsers']:
        del rooms_db[room_id]['bannedUsers'][user_id]
        save_data()
        return True, '用户已被解禁'
    return False, '用户未被封禁'

def can_user_appeal(room_id, user_id):
    room_id = str(room_id)
    user_id = str(user_id)
    if room_id not in rooms_db:
        return False
    
    appeals = rooms_db[room_id].get('appeals', {})
    if user_id not in appeals:
        return True
    
    user_appeals = appeals[user_id]
    if not user_appeals:
        return True
    
    latest_appeal = user_appeals[-1]
    appeal_time = datetime.fromisoformat(latest_appeal['createdAt'])
    now = datetime.now()
    
    if (now - appeal_time).total_seconds() < 24 * 60 * 60:
        if latest_appeal['status'] == 'rejected':
            return False
        if latest_appeal['status'] == 'pending':
            return False
    
    return True

def submit_appeal(room_id, user_id, reason, display_name=None):
    room_id = str(room_id)
    user_id = str(user_id)
    
    if not can_user_appeal(room_id, user_id):
        return False, '您今天已提交过申诉且被拒绝，或有未处理的申诉'
    
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    if 'appeals' not in rooms_db[room_id]:
        rooms_db[room_id]['appeals'] = {}
    
    if user_id not in rooms_db[room_id]['appeals']:
        rooms_db[room_id]['appeals'][user_id] = []
    
    appeal = {
        'id': str(uuid.uuid4())[:8],
        'userId': user_id,
        'displayName': display_name or f"用户{user_id[-4:]}",
        'reason': reason,
        'status': 'pending',
        'createdAt': datetime.now().isoformat(),
        'resolvedAt': None,
        'resolvedBy': None,
        'resolution': None
    }
    
    rooms_db[room_id]['appeals'][user_id].append(appeal)
    save_data()
    return True, '申诉已提交，等待房主处理', appeal

def handle_appeal(room_id, appeal_id, action):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    appeals = rooms_db[room_id].get('appeals', {})
    for user_id, user_appeals in appeals.items():
        for appeal in user_appeals:
            if appeal['id'] == appeal_id:
                if appeal['status'] != 'pending':
                    return False, '该申诉已被处理'
                
                appeal['status'] = action
                appeal['resolvedAt'] = datetime.now().isoformat()
                
                if action == 'approved':
                    if 'bannedUsers' in rooms_db[room_id] and user_id in rooms_db[room_id]['bannedUsers']:
                        del rooms_db[room_id]['bannedUsers'][user_id]
                    appeal['resolution'] = '房主已同意您的申诉，您可以重新加入房间'
                else:
                    appeal['resolution'] = '房主已拒绝您的申诉'
                
                save_data()
                return True, '申诉已处理', appeal
    
    return False, '申诉不存在'

def get_pending_appeals(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return []
    
    appeals = rooms_db[room_id].get('appeals', {})
    pending = []
    for user_appeals in appeals.values():
        for appeal in user_appeals:
            if appeal['status'] == 'pending':
                pending.append(appeal)
    return pending

def toggle_download_restriction(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    current = rooms_db[room_id].get('isDownloadRestricted', False)
    rooms_db[room_id]['isDownloadRestricted'] = not current
    save_data()
    return True, not current

def toggle_private(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    current = rooms_db[room_id].get('isPrivate', False)
    rooms_db[room_id]['isPrivate'] = not current
    save_data()
    return True, not current

def dissolve_room(room_id):
    room_id = str(room_id)
    if room_id not in rooms_db:
        return False, '房间不存在'
    
    rooms_db[room_id]['isDissolved'] = True
    rooms_db[room_id]['status'] = 'dissolved'
    
    for player in online_players.get(room_id, []):
        remove_player_from_room(room_id, player['id'])
    
    save_data()
    return True, '房间已解散'

class User:
    def __init__(self, id, username, password):
        self.id = str(id)
        self.username = username
        self.password = password
        self.created_at = datetime.now().isoformat()
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'created_at': self.created_at
        }
    
    @staticmethod
    def create(username, password):
        global next_user_id
        
        for user in users_db.values():
            if user['username'] == username:
                return None
        
        user = User(next_user_id, username, password)
        users_db[user.id] = {
            'id': user.id,
            'username': user.username,
            'password': user.password,
            'created_at': user.created_at
        }
        next_user_id += 1
        save_data()
        return user
    
    @staticmethod
    def get_by_username(username):
        for user_data in users_db.values():
            if user_data['username'] == username:
                return user_data
        return None
    
    @staticmethod
    def get_by_id(user_id):
        return users_db.get(str(user_id))
    
    @staticmethod
    def verify_password(user_data, password):
        return user_data['password'] == password


class Room:
    def __init__(self, id, name, width, height, pixel_size, creator_id):
        self.id = str(id)
        self.name = name
        self.width = width
        self.height = height
        self.pixelSize = pixel_size
        self.creatorId = creator_id
        self.status = 'waiting'
        self.pixels = []
        self.created_at = datetime.now().isoformat()
        
        self.isPrivate = False
        self.isDownloadRestricted = False
        self.isDissolved = False
        self.bannedUsers = {}
        self.appeals = {}
        
        total_pixels = width * height
        for _ in range(total_pixels):
            self.pixels.append({
                'color': Config.DEFAULT_PIXEL_COLOR,
                'shape': Config.DEFAULT_PIXEL_SHAPE,
                'modifiedAt': 0,
                'modifiedBy': None
            })
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'width': self.width,
            'height': self.height,
            'pixelSize': self.pixelSize,
            'creatorId': self.creatorId,
            'status': self.status,
            'pixels': self.pixels,
            'created_at': self.created_at,
            'isPrivate': self.isPrivate,
            'isDownloadRestricted': self.isDownloadRestricted,
            'isDissolved': self.isDissolved,
            'bannedUsers': self.bannedUsers,
            'appeals': self.appeals
        }
    
    @staticmethod
    def create(name, width, height, pixel_size, creator_id):
        global next_room_id
        
        if len(rooms_db) >= Config.MAX_ROOMS:
            return None
        
        room = Room(next_room_id, name, width, height, pixel_size, creator_id)
        rooms_db[room.id] = room.to_dict()
        online_players[room.id] = []
        next_room_id += 1
        save_data()
        
        print(f"[Models] Created room {room.id}: {name}, {width}x{height}")
        return room
    
    @staticmethod
    def get_by_id(room_id):
        return get_room_with_players(room_id)
    
    @staticmethod
    def get_all():
        return get_all_rooms_with_players()
    
    @staticmethod
    def delete(room_id):
        room_id = str(room_id)
        if room_id in rooms_db:
            del rooms_db[room_id]
            if room_id in online_players:
                del online_players[room_id]
            save_data()
            return True
        return False


class SharedArtwork:
    def __init__(self, id, room_id, room_name, creator_id, creator_name, pixels, width, height, pixel_size, thumbnail=None):
        self.id = str(id)
        self.roomId = str(room_id)
        self.roomName = room_name
        self.creatorId = str(creator_id)
        self.creatorName = creator_name
        self.pixels = pixels
        self.width = width
        self.height = height
        self.pixelSize = pixel_size
        self.thumbnail = thumbnail
        self.ratings = []
        self.comments = []
        self.createdAt = datetime.now().isoformat()
    
    def to_dict(self):
        total_ratings = len(self.ratings)
        avg_rating = sum(r['rating'] for r in self.ratings) / total_ratings if total_ratings > 0 else 0
        
        return {
            'id': self.id,
            'roomId': self.roomId,
            'roomName': self.roomName,
            'creatorId': self.creatorId,
            'creatorName': self.creatorName,
            'pixels': self.pixels,
            'width': self.width,
            'height': self.height,
            'pixelSize': self.pixelSize,
            'thumbnail': self.thumbnail,
            'ratings': self.ratings,
            'comments': self.comments,
            'averageRating': round(avg_rating, 1),
            'ratingCount': total_ratings,
            'commentCount': len(self.comments),
            'createdAt': self.createdAt
        }
    
    @staticmethod
    def create(room_id, room_name, creator_id, creator_name, pixels, width, height, pixel_size, thumbnail=None):
        global next_artwork_id
        
        artwork = SharedArtwork(
            next_artwork_id,
            room_id,
            room_name,
            creator_id,
            creator_name,
            pixels,
            width,
            height,
            pixel_size,
            thumbnail
        )
        
        shared_artworks_db[artwork.id] = artwork.to_dict()
        next_artwork_id += 1
        save_data()
        
        print(f"[Models] Created shared artwork {artwork.id}: {room_name}")
        return artwork
    
    @staticmethod
    def get_by_id(artwork_id):
        artwork_id = str(artwork_id)
        if artwork_id in shared_artworks_db:
            return shared_artworks_db[artwork_id]
        return None
    
    @staticmethod
    def get_all():
        result = []
        for artwork_id in sorted(shared_artworks_db.keys(), key=int, reverse=True):
            artwork = shared_artworks_db[artwork_id]
            result.append(artwork)
        return result
    
    @staticmethod
    def get_by_room_id(room_id):
        room_id = str(room_id)
        result = []
        for artwork_id in shared_artworks_db:
            artwork = shared_artworks_db[artwork_id]
            if artwork.get('roomId') == room_id:
                result.append(artwork)
        return result


def add_rating(artwork_id, user_id, rating, username=None):
    artwork_id = str(artwork_id)
    user_id = str(user_id)
    
    if artwork_id not in shared_artworks_db:
        return False, '作品不存在', None
    
    artwork = shared_artworks_db[artwork_id]
    
    existing_rating = None
    for r in artwork['ratings']:
        if r['userId'] == user_id:
            existing_rating = r
            break
    
    rating_data = {
        'userId': user_id,
        'username': username or f"用户{user_id}",
        'rating': rating,
        'ratedAt': datetime.now().isoformat()
    }
    
    if existing_rating:
        existing_rating.update(rating_data)
    else:
        artwork['ratings'].append(rating_data)
    
    total_ratings = len(artwork['ratings'])
    avg_rating = sum(r['rating'] for r in artwork['ratings']) / total_ratings if total_ratings > 0 else 0
    artwork['averageRating'] = round(avg_rating, 1)
    artwork['ratingCount'] = total_ratings
    
    save_data()
    return True, '评分成功', rating_data


def add_comment(artwork_id, user_id, content, username=None):
    artwork_id = str(artwork_id)
    user_id = str(user_id)
    
    if artwork_id not in shared_artworks_db:
        return False, '作品不存在', None
    
    if not content or not content.strip():
        return False, '评论内容不能为空', None
    
    artwork = shared_artworks_db[artwork_id]
    
    comment = {
        'id': str(uuid.uuid4())[:8],
        'userId': user_id,
        'username': username or f"用户{user_id}",
        'content': content.strip(),
        'createdAt': datetime.now().isoformat()
    }
    
    artwork['comments'].append(comment)
    artwork['commentCount'] = len(artwork['comments'])
    save_data()
    
    return True, '评论成功', comment


def get_user_rating(artwork_id, user_id):
    artwork_id = str(artwork_id)
    user_id = str(user_id)
    
    if artwork_id not in shared_artworks_db:
        return None
    
    artwork = shared_artworks_db[artwork_id]
    for r in artwork.get('ratings', []):
        if r['userId'] == user_id:
            return r
    return None


load_data()
