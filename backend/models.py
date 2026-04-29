import json
import os
import uuid
from datetime import datetime
from config import Config

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, 'users.json')
ROOMS_FILE = os.path.join(BASE_DIR, 'rooms.json')
SHARED_ARTWORKS_FILE = os.path.join(BASE_DIR, 'shared_artworks.json')
PORTFOLIOS_FILE = os.path.join(BASE_DIR, 'portfolios.json')
NOTIFICATIONS_FILE = os.path.join(BASE_DIR, 'notifications.json')

users_db = {}
rooms_db = {}
shared_artworks_db = {}
portfolios_db = {}
notifications_db = {}
online_players = {}
player_pixel_counts = {}
next_user_id = 1
next_room_id = 1
next_artwork_id = 1
next_portfolio_id = 1
next_notification_id = 1
guest_counter = 0

def load_data():
    global users_db, rooms_db, shared_artworks_db, portfolios_db, notifications_db, online_players, player_pixel_counts
    global next_user_id, next_room_id, next_artwork_id, next_portfolio_id, next_notification_id, guest_counter
    
    users_db = {}
    rooms_db = {}
    shared_artworks_db = {}
    portfolios_db = {}
    notifications_db = {}
    online_players = {}
    player_pixel_counts = {}
    next_user_id = 1
    next_room_id = 1
    next_artwork_id = 1
    next_portfolio_id = 1
    next_notification_id = 1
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
    
    if os.path.exists(PORTFOLIOS_FILE):
        try:
            with open(PORTFOLIOS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    portfolios_db = json.loads(content)
                
                if portfolios_db:
                    next_portfolio_id = max(int(pid) for pid in portfolios_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load portfolios.json: {e}, starting with empty database")
            portfolios_db = {}
    
    if os.path.exists(NOTIFICATIONS_FILE):
        try:
            with open(NOTIFICATIONS_FILE, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    notifications_db = json.loads(content)
                
                if notifications_db:
                    next_notification_id = max(int(nid) for nid in notifications_db.keys()) + 1
        except (json.JSONDecodeError, ValueError) as e:
            print(f"[Warning] Failed to load notifications.json: {e}, starting with empty database")
            notifications_db = {}
    
    print(f"[Models] Loaded {len(users_db)} users, {len(rooms_db)} rooms, {len(shared_artworks_db)} shared artworks, {len(portfolios_db)} portfolios, {len(notifications_db)} notifications")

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
    
    with open(PORTFOLIOS_FILE, 'w', encoding='utf-8') as f:
        json.dump(portfolios_db, f, ensure_ascii=False, indent=2)
    
    with open(NOTIFICATIONS_FILE, 'w', encoding='utf-8') as f:
        json.dump(notifications_db, f, ensure_ascii=False, indent=2)
    
    print(f"[Models] Saved {len(users_db)} users, {len(rooms_db)} rooms, {len(shared_artworks_db)} shared artworks, {len(portfolios_db)} portfolios, {len(notifications_db)} notifications")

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


class Portfolio:
    def __init__(self, id, name, description, creator_id, creator_name):
        self.id = str(id)
        self.name = name
        self.description = description or ''
        self.creatorId = str(creator_id)
        self.creatorName = creator_name
        self.artworkIds = []
        self.followerIds = []
        self.editors = []
        self.createdAt = datetime.now().isoformat()
        self.updatedAt = datetime.now().isoformat()
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'creatorId': self.creatorId,
            'creatorName': self.creatorName,
            'artworkIds': self.artworkIds,
            'followerIds': self.followerIds,
            'editors': self.editors,
            'createdAt': self.createdAt,
            'updatedAt': self.updatedAt
        }
    
    @staticmethod
    def create(name, description, creator_id, creator_name):
        global next_portfolio_id
        
        portfolio = Portfolio(next_portfolio_id, name, description, creator_id, creator_name)
        portfolios_db[portfolio.id] = portfolio.to_dict()
        next_portfolio_id += 1
        save_data()
        
        print(f"[Models] Created portfolio {portfolio.id}: {name}")
        return portfolio
    
    @staticmethod
    def get_by_id(portfolio_id):
        portfolio_id = str(portfolio_id)
        return portfolios_db.get(portfolio_id)
    
    @staticmethod
    def get_all():
        result = []
        for portfolio_id in sorted(portfolios_db.keys(), key=int, reverse=True):
            portfolio = portfolios_db[portfolio_id]
            result.append(portfolio)
        return result
    
    @staticmethod
    def get_by_creator(creator_id):
        creator_id = str(creator_id)
        result = []
        for portfolio_id in sorted(portfolios_db.keys(), key=int, reverse=True):
            portfolio = portfolios_db[portfolio_id]
            if portfolio.get('creatorId') == creator_id:
                result.append(portfolio)
        return result
    
    @staticmethod
    def get_followed_by_user(user_id):
        user_id = str(user_id)
        result = []
        for portfolio_id in sorted(portfolios_db.keys(), key=int, reverse=True):
            portfolio = portfolios_db[portfolio_id]
            if user_id in portfolio.get('followerIds', []):
                result.append(portfolio)
        return result
    
    @staticmethod
    def update(portfolio_id, data):
        portfolio_id = str(portfolio_id)
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        if 'name' in data:
            portfolio['name'] = data['name']
        if 'description' in data:
            portfolio['description'] = data['description']
        
        portfolio['updatedAt'] = datetime.now().isoformat()
        save_data()
        return True, portfolio
    
    @staticmethod
    def add_artwork(portfolio_id, artwork_id):
        portfolio_id = str(portfolio_id)
        artwork_id = str(artwork_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        if artwork_id in portfolio['artworkIds']:
            return False, '该作品已在作品集中'
        
        portfolio['artworkIds'].append(artwork_id)
        portfolio['updatedAt'] = datetime.now().isoformat()
        save_data()
        
        print(f"[Models] Added artwork {artwork_id} to portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def remove_artwork(portfolio_id, artwork_id):
        portfolio_id = str(portfolio_id)
        artwork_id = str(artwork_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        if artwork_id not in portfolio['artworkIds']:
            return False, '该作品不在作品集中'
        
        portfolio['artworkIds'] = [aid for aid in portfolio['artworkIds'] if aid != artwork_id]
        portfolio['updatedAt'] = datetime.now().isoformat()
        save_data()
        
        print(f"[Models] Removed artwork {artwork_id} from portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def follow(portfolio_id, user_id):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        if user_id in portfolio['followerIds']:
            return False, '您已关注该作品集'
        
        portfolio['followerIds'].append(user_id)
        save_data()
        
        print(f"[Models] User {user_id} followed portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def unfollow(portfolio_id, user_id):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        if user_id not in portfolio['followerIds']:
            return False, '您未关注该作品集'
        
        portfolio['followerIds'] = [uid for uid in portfolio['followerIds'] if uid != user_id]
        save_data()
        
        print(f"[Models] User {user_id} unfollowed portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def add_editor(portfolio_id, user_id, username):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        
        for editor in portfolio['editors']:
            if editor['userId'] == user_id:
                return False, '该用户已是编辑者'
        
        portfolio['editors'].append({
            'userId': user_id,
            'username': username,
            'joinedAt': datetime.now().isoformat()
        })
        save_data()
        
        print(f"[Models] Added editor {user_id} to portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def remove_editor(portfolio_id, user_id):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False, '作品集不存在'
        
        portfolio = portfolios_db[portfolio_id]
        portfolio['editors'] = [e for e in portfolio['editors'] if e['userId'] != user_id]
        save_data()
        
        print(f"[Models] Removed editor {user_id} from portfolio {portfolio_id}")
        return True, portfolio
    
    @staticmethod
    def is_editor(portfolio_id, user_id):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False
        
        portfolio = portfolios_db[portfolio_id]
        for editor in portfolio.get('editors', []):
            if editor['userId'] == user_id:
                return True
        return False
    
    @staticmethod
    def is_owner(portfolio_id, user_id):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        if portfolio_id not in portfolios_db:
            return False
        
        portfolio = portfolios_db[portfolio_id]
        return portfolio.get('creatorId') == user_id
    
    @staticmethod
    def can_edit(portfolio_id, user_id):
        user_id = str(user_id)
        return Portfolio.is_owner(portfolio_id, user_id) or Portfolio.is_editor(portfolio_id, user_id)


class PortfolioJoinRequest:
    def __init__(self, id, portfolio_id, user_id, username, message):
        self.id = str(id)
        self.portfolioId = str(portfolio_id)
        self.userId = str(user_id)
        self.username = username
        self.message = message
        self.status = 'pending'
        self.createdAt = datetime.now().isoformat()
        self.resolvedAt = None
        self.resolvedBy = None
    
    def to_dict(self):
        return {
            'id': self.id,
            'portfolioId': self.portfolioId,
            'userId': self.userId,
            'username': self.username,
            'message': self.message,
            'status': self.status,
            'createdAt': self.createdAt,
            'resolvedAt': self.resolvedAt,
            'resolvedBy': self.resolvedBy
        }
    
    @staticmethod
    def create(portfolio_id, user_id, username, message):
        portfolio_id = str(portfolio_id)
        user_id = str(user_id)
        
        for req_id in notifications_db:
            req = notifications_db[req_id]
            if req.get('type') == 'join_request' and \
               req.get('portfolioId') == portfolio_id and \
               req.get('userId') == user_id and \
               req.get('status') == 'pending':
                return False, '您已有待处理的加入申请'
        
        req_id = str(uuid.uuid4())[:8]
        
        request_data = {
            'id': req_id,
            'type': 'join_request',
            'portfolioId': portfolio_id,
            'userId': user_id,
            'username': username,
            'message': message,
            'status': 'pending',
            'createdAt': datetime.now().isoformat(),
            'resolvedAt': None,
            'resolvedBy': None
        }
        
        notifications_db[req_id] = request_data
        save_data()
        
        print(f"[Models] Created join request {req_id} for portfolio {portfolio_id} by user {user_id}")
        return True, request_data
    
    @staticmethod
    def get_by_portfolio(portfolio_id):
        portfolio_id = str(portfolio_id)
        result = []
        for req_id in sorted(notifications_db.keys(), key=lambda x: notifications_db[x].get('createdAt', ''), reverse=True):
            req = notifications_db[req_id]
            if req.get('type') == 'join_request' and req.get('portfolioId') == portfolio_id:
                result.append(req)
        return result
    
    @staticmethod
    def get_by_id(request_id):
        request_id = str(request_id)
        return notifications_db.get(request_id)
    
    @staticmethod
    def handle(request_id, action, operator_id):
        request_id = str(request_id)
        operator_id = str(operator_id)
        
        if request_id not in notifications_db:
            return False, '申请不存在'
        
        req = notifications_db[request_id]
        
        if req.get('type') != 'join_request':
            return False, '不是加入申请'
        
        if req.get('status') != 'pending':
            return False, '该申请已被处理'
        
        if action not in ['approved', 'rejected']:
            return False, '无效的操作'
        
        req['status'] = action
        req['resolvedAt'] = datetime.now().isoformat()
        req['resolvedBy'] = operator_id
        
        if action == 'approved':
            portfolio = Portfolio.get_by_id(req['portfolioId'])
            if portfolio:
                Portfolio.add_editor(req['portfolioId'], req['userId'], req['username'])
        
        save_data()
        
        print(f"[Models] Join request {request_id} {action} by {operator_id}")
        return True, req


class Notification:
    def __init__(self, id, user_id, notification_type, title, content, portfolio_id=None, related_id=None):
        self.id = str(id)
        self.userId = str(user_id)
        self.type = notification_type
        self.title = title
        self.content = content
        self.portfolioId = str(portfolio_id) if portfolio_id else None
        self.relatedId = str(related_id) if related_id else None
        self.isRead = False
        self.createdAt = datetime.now().isoformat()
    
    def to_dict(self):
        return {
            'id': self.id,
            'userId': self.userId,
            'type': self.type,
            'title': self.title,
            'content': self.content,
            'portfolioId': self.portfolioId,
            'relatedId': self.relatedId,
            'isRead': self.isRead,
            'createdAt': self.createdAt
        }
    
    @staticmethod
    def create(user_id, notification_type, title, content, portfolio_id=None, related_id=None):
        global next_notification_id
        
        notification = Notification(
            next_notification_id,
            user_id,
            notification_type,
            title,
            content,
            portfolio_id,
            related_id
        )
        
        notifications_db[notification.id] = notification.to_dict()
        next_notification_id += 1
        save_data()
        
        print(f"[Models] Created notification {notification.id} for user {user_id}")
        return notification
    
    @staticmethod
    def get_by_user(user_id, unread_only=False):
        user_id = str(user_id)
        result = []
        
        for notification_id in sorted(
            notifications_db.keys(),
            key=lambda x: notifications_db[x].get('createdAt', ''),
            reverse=True
        ):
            notification = notifications_db[notification_id]
            
            if notification.get('type') == 'join_request':
                continue
            
            if notification.get('userId') == user_id:
                if unread_only and notification.get('isRead', False):
                    continue
                result.append(notification)
        
        return result
    
    @staticmethod
    def get_pending_join_requests(portfolio_id):
        return PortfolioJoinRequest.get_by_portfolio(portfolio_id)
    
    @staticmethod
    def mark_as_read(notification_id):
        notification_id = str(notification_id)
        
        if notification_id not in notifications_db:
            return False, '通知不存在'
        
        notifications_db[notification_id]['isRead'] = True
        save_data()
        return True, notifications_db[notification_id]
    
    @staticmethod
    def mark_all_as_read(user_id):
        user_id = str(user_id)
        count = 0
        
        for notification_id in notifications_db:
            notification = notifications_db[notification_id]
            if notification.get('userId') == user_id and not notification.get('isRead', False):
                notification['isRead'] = True
                count += 1
        
        save_data()
        return count
    
    @staticmethod
    def get_unread_count(user_id):
        user_id = str(user_id)
        count = 0
        
        for notification_id in notifications_db:
            notification = notifications_db[notification_id]
            
            if notification.get('type') == 'join_request':
                continue
            
            if notification.get('userId') == user_id and not notification.get('isRead', False):
                count += 1
        
        return count


def create_portfolio_update_notification(portfolio_id, artwork_name):
    portfolio = Portfolio.get_by_id(portfolio_id)
    if not portfolio:
        return
    
    portfolio_name = portfolio.get('name', '作品集')
    
    for follower_id in portfolio.get('followerIds', []):
        Notification.create(
            user_id=follower_id,
            notification_type='portfolio_update',
            title=f'作品集有新作品',
            content=f'作品集《{portfolio_name}》添加了新作品：{artwork_name}',
            portfolio_id=portfolio_id
        )


def create_join_request_notification(portfolio_id, applicant_username):
    portfolio = Portfolio.get_by_id(portfolio_id)
    if not portfolio:
        return
    
    creator_id = portfolio.get('creatorId')
    portfolio_name = portfolio.get('name', '作品集')
    
    Notification.create(
        user_id=creator_id,
        notification_type='join_request_notification',
        title=f'新的加入申请',
        content=f'用户 {applicant_username} 申请加入作品集《{portfolio_name}》',
        portfolio_id=portfolio_id
    )


def create_request_result_notification(user_id, portfolio_name, is_approved):
    result_text = '已通过' if is_approved else '被拒绝'
    
    Notification.create(
        user_id=user_id,
        notification_type='request_result',
        title=f'申请{result_text}',
        content=f'您加入作品集《{portfolio_name}》的申请{result_text}',
        portfolio_id=None
    )


load_data()
