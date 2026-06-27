import json
import os
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from urllib.parse import quote

# 初始化 Flask 应用
app = Flask(__name__)
app.secret_key = 'trippartner_secret_key_2024'

# 数据文件路径
DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data.json')

# 状态映射
STATUS_MAP = {
    'recruiting': {'label': '招募中', 'color': 'green'},
    'full': {'label': '已满', 'color': 'orange'},
    'ended': {'label': '已结束', 'color': 'gray'}
}

# 图片生成 API 地址
IMAGE_API_BASE = "https://trae-api-cn.mchost.guru/api/ide/v1/text_to_image"


def get_image_url(prompt, size="landscape_16_9"):
    """根据提示词生成图片 URL"""
    if not prompt:
        return ""
    return f"{IMAGE_API_BASE}?prompt={quote(prompt)}&image_size={size}"


# Hero 背景图提示词
HERO_IMAGE_PROMPT = "威尼斯大运河全景，水城风光，古典建筑，蓝天碧水，阳光明媚，旅行摄影，高清壁纸，宽画幅"


def load_data():
    """加载 data.json 数据"""
    with open(DATA_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_data(data):
    """保存数据到 data.json"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_trip_by_id(trip_id):
    """根据 ID 获取行程"""
    data = load_data()
    for trip in data['trips']:
        if trip['id'] == trip_id:
            return trip
    return None


def ensure_trip_creator(trip):
    """确保行程有 creator_name 字段"""
    if not trip.get('creator_name'):
        trip['creator_name'] = '匿名用户'
    return trip


def get_status_info(status):
    """获取状态显示信息"""
    return STATUS_MAP.get(status, {'label': '未知', 'color': 'gray'})


def get_current_user():
    """获取当前登录用户"""
    if 'user_id' in session:
        data = load_data()
        for user in data.get('users', []):
            if user['id'] == session['user_id']:
                return user
    return None


def get_user_notifications(user_id, limit=None):
    """获取用户的通知列表，按时间倒序"""
    data = load_data()
    notifications = [n for n in data.get('notifications', []) if n['user_id'] == user_id]
    notifications = sorted(notifications, key=lambda x: x['created_at'], reverse=True)
    if limit:
        notifications = notifications[:limit]
    return notifications


def get_unread_count(user_id):
    """获取用户未读通知数量"""
    data = load_data()
    return len([n for n in data.get('notifications', []) if n['user_id'] == user_id and not n['is_read']])


def create_notification(user_id, type, title, message, trip_id=None):
    """创建一条通知"""
    data = load_data()
    if 'notifications' not in data:
        data['notifications'] = []

    new_id = max([n['id'] for n in data['notifications']], default=0) + 1
    notification = {
        'id': new_id,
        'user_id': user_id,
        'type': type,
        'title': title,
        'message': message,
        'trip_id': trip_id,
        'is_read': False,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['notifications'].append(notification)
    save_data(data)
    return notification


def mark_notification_read(notification_id, user_id):
    """标记单条通知为已读"""
    data = load_data()
    for n in data.get('notifications', []):
        if n['id'] == notification_id and n['user_id'] == user_id:
            n['is_read'] = True
            save_data(data)
            return True
    return False


def mark_all_notifications_read(user_id):
    """标记用户所有通知为已读"""
    data = load_data()
    changed = False
    for n in data.get('notifications', []):
        if n['user_id'] == user_id and not n['is_read']:
            n['is_read'] = True
            changed = True
    if changed:
        save_data(data)
    return changed


def get_trip_likes_count(trip_id):
    """获取行程点赞数"""
    data = load_data()
    return len([l for l in data.get('likes', []) if l['trip_id'] == trip_id])


def get_trip_favorites_count(trip_id):
    """获取行程收藏数"""
    data = load_data()
    return len([f for f in data.get('favorites', []) if f['trip_id'] == trip_id])


def user_has_liked(user_id, trip_id):
    """检查用户是否已点赞"""
    data = load_data()
    return any(l['user_id'] == user_id and l['trip_id'] == trip_id for l in data.get('likes', []))


def user_has_favorited(user_id, trip_id):
    """检查用户是否已收藏"""
    data = load_data()
    return any(f['user_id'] == user_id and f['trip_id'] == trip_id for f in data.get('favorites', []))


def toggle_like(user_id, trip_id):
    """切换点赞状态，返回新的点赞状态"""
    data = load_data()
    if 'likes' not in data:
        data['likes'] = []

    for i, l in enumerate(data['likes']):
        if l['user_id'] == user_id and l['trip_id'] == trip_id:
            data['likes'].pop(i)
            save_data(data)
            return False

    new_id = max([l['id'] for l in data['likes']], default=0) + 1
    data['likes'].append({
        'id': new_id,
        'user_id': user_id,
        'trip_id': trip_id,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    save_data(data)
    return True


def toggle_favorite(user_id, trip_id):
    """切换收藏状态，返回新的收藏状态"""
    data = load_data()
    if 'favorites' not in data:
        data['favorites'] = []

    for i, f in enumerate(data['favorites']):
        if f['user_id'] == user_id and f['trip_id'] == trip_id:
            data['favorites'].pop(i)
            save_data(data)
            return False

    new_id = max([f['id'] for f in data['favorites']], default=0) + 1
    data['favorites'].append({
        'id': new_id,
        'user_id': user_id,
        'trip_id': trip_id,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    save_data(data)
    return True


def get_user_likes(user_id):
    """获取用户点赞的行程列表"""
    data = load_data()
    likes = [l for l in data.get('likes', []) if l['user_id'] == user_id]
    likes = sorted(likes, key=lambda x: x['created_at'], reverse=True)
    result = []
    for like in likes:
        trip = get_trip_by_id(like['trip_id'])
        if trip:
            trip['liked_at'] = like['created_at']
            recalc_trip_people(trip)
            trip['status_info'] = get_status_info(trip['status'])
            trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
            ensure_trip_creator(trip)
            result.append(trip)
    return result


def get_user_favorites(user_id):
    """获取用户收藏的行程列表"""
    data = load_data()
    favorites = [f for f in data.get('favorites', []) if f['user_id'] == user_id]
    favorites = sorted(favorites, key=lambda x: x['created_at'], reverse=True)
    result = []
    for fav in favorites:
        trip = get_trip_by_id(fav['trip_id'])
        if trip:
            trip['favorited_at'] = fav['created_at']
            recalc_trip_people(trip)
            trip['status_info'] = get_status_info(trip['status'])
            trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
            ensure_trip_creator(trip)
            result.append(trip)
    return result


def get_user_credit_score(user_id):
    """获取用户信用分"""
    data = load_data()
    reviews = [r for r in data.get('reviews', []) if r['to_user_id'] == user_id]
    if not reviews:
        return 10  # 默认初始信用分
    score = 10
    for r in reviews:
        if r['rating'] == 5:
            score += 2
        elif r['rating'] == 4:
            score += 1
        elif r['rating'] == 3:
            score += 0
        elif r['rating'] == 2:
            score -= 1
        elif r['rating'] == 1:
            score -= 2
    return max(0, score)


def get_credit_level(score):
    """根据信用分返回等级信息"""
    if score >= 20:
        return {'label': '优秀', 'color': 'green'}
    elif score >= 10:
        return {'label': '良好', 'color': 'blue'}
    elif score >= 0:
        return {'label': '一般', 'color': 'orange'}
    else:
        return {'label': '较差', 'color': 'red'}


def get_user_reviews(user_id):
    """获取用户收到的评价列表"""
    data = load_data()
    reviews = [r for r in data.get('reviews', []) if r['to_user_id'] == user_id]
    reviews = sorted(reviews, key=lambda x: x['created_at'], reverse=True)
    result = []
    for r in reviews:
        from_user = None
        for u in data.get('users', []):
            if u['id'] == r['from_user_id']:
                from_user = u
                break
        trip = get_trip_by_id(r.get('trip_id', 0))
        result.append({
            'id': r['id'],
            'rating': r['rating'],
            'comment': r['comment'],
            'from_user': from_user,
            'trip': trip,
            'created_at': r['created_at']
        })
    return result


def can_review(from_user_id, to_user_id, trip_id):
    """检查是否可以评价对方"""
    data = load_data()
    for r in data.get('reviews', []):
        if r['from_user_id'] == from_user_id and r['to_user_id'] == to_user_id and r['trip_id'] == trip_id:
            return False
    trip = get_trip_by_id(trip_id)
    if not trip or trip['status'] != 'ended':
        return False
    from_user = None
    to_user = None
    for u in data.get('users', []):
        if u['id'] == from_user_id:
            from_user = u
        if u['id'] == to_user_id:
            to_user = u
    if not from_user or not to_user:
        return False
    from_is_creator = trip.get('creator_id') == from_user_id
    from_is_confirmed = any(
        a.get('status') == 'confirmed' and a.get('name') == from_user['username']
        for a in trip.get('applications', [])
    )
    to_is_creator = trip.get('creator_id') == to_user_id
    to_is_confirmed = any(
        a.get('status') == 'confirmed' and a.get('name') == to_user['username']
        for a in trip.get('applications', [])
    )
    from_in_trip = from_is_creator or from_is_confirmed
    to_in_trip = to_is_creator or to_is_confirmed
    return from_in_trip and to_in_trip


def create_review(from_user_id, to_user_id, trip_id, rating, comment):
    """创建一条评价"""
    data = load_data()
    if 'reviews' not in data:
        data['reviews'] = []
    new_id = max([r['id'] for r in data['reviews']], default=0) + 1
    review = {
        'id': new_id,
        'from_user_id': from_user_id,
        'to_user_id': to_user_id,
        'trip_id': trip_id,
        'rating': int(rating),
        'comment': comment,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['reviews'].append(review)
    save_data(data)
    return review


def get_user_emergency_contacts(user_id):
    """获取用户的紧急联系人列表"""
    data = load_data()
    return [c for c in data.get('emergency_contacts', []) if c['user_id'] == user_id]


def add_emergency_contact(user_id, name, phone, relation):
    """添加紧急联系人"""
    data = load_data()
    if 'emergency_contacts' not in data:
        data['emergency_contacts'] = []
    new_id = max([c['id'] for c in data['emergency_contacts']], default=0) + 1
    contact = {
        'id': new_id,
        'user_id': user_id,
        'name': name,
        'phone': phone,
        'relation': relation,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['emergency_contacts'].append(contact)
    save_data(data)
    return contact


def delete_emergency_contact(contact_id, user_id):
    """删除紧急联系人"""
    data = load_data()
    original_len = len(data.get('emergency_contacts', []))
    data['emergency_contacts'] = [c for c in data.get('emergency_contacts', []) if not (c['id'] == contact_id and c['user_id'] == user_id)]
    if len(data['emergency_contacts']) < original_len:
        save_data(data)
        return True
    return False


def sync_trip_to_emergency_contacts(user_id, trip):
    """将行程信息同步给紧急联系人"""
    data = load_data()
    contacts = get_user_emergency_contacts(user_id)
    if not contacts:
        return []

    if 'emergency_syncs' not in data:
        data['emergency_syncs'] = []

    sync_records = []
    for contact in contacts:
        new_id = max([s['id'] for s in data['emergency_syncs']], default=0) + 1
        sync = {
            'id': new_id,
            'user_id': user_id,
            'contact_id': contact['id'],
            'contact_name': contact['name'],
            'trip_id': trip['id'],
            'trip_title': trip['title'],
            'trip_destination': trip['destination'],
            'trip_date': trip['date'],
            'sync_method': '站内通知',
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        data['emergency_syncs'].append(sync)
        sync_records.append(sync)

    save_data(data)
    return sync_records


def get_emergency_syncs(user_id):
    """获取用户的行程同步记录"""
    data = load_data()
    syncs = [s for s in data.get('emergency_syncs', []) if s['user_id'] == user_id]
    return sorted(syncs, key=lambda x: x['created_at'], reverse=True)


REPORT_TYPES = {
    'spam': '发布垃圾信息',
    'fraud': '涉嫌诈骗',
    'harassment': '骚扰或不当言行',
    'false_info': '发布虚假信息',
    'other': '其他'
}


def create_report(from_user_id, to_user_id, trip_id, report_type, description):
    """创建举报记录"""
    data = load_data()
    if 'reports' not in data:
        data['reports'] = []
    new_id = max([r['id'] for r in data['reports']], default=0) + 1
    report = {
        'id': new_id,
        'from_user_id': from_user_id,
        'to_user_id': to_user_id,
        'trip_id': trip_id,
        'type': report_type,
        'description': description,
        'status': 'pending',
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data['reports'].append(report)
    save_data(data)
    return report


def get_user_reports(user_id):
    """获取用户提交的举报记录"""
    data = load_data()
    reports = [r for r in data.get('reports', []) if r['from_user_id'] == user_id]
    return sorted(reports, key=lambda x: x['created_at'], reverse=True)


def add_to_blacklist(user_id, blocked_user_id):
    """将用户加入黑名单"""
    data = load_data()
    if 'blacklists' not in data:
        data['blacklists'] = []
    # 检查是否已存在
    for b in data['blacklists']:
        if b['user_id'] == user_id and b['blocked_user_id'] == blocked_user_id:
            return False
    new_id = max([b['id'] for b in data['blacklists']], default=0) + 1
    data['blacklists'].append({
        'id': new_id,
        'user_id': user_id,
        'blocked_user_id': blocked_user_id,
        'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    })
    save_data(data)
    return True


def remove_from_blacklist(user_id, blocked_user_id):
    """将用户移出黑名单"""
    data = load_data()
    original_len = len(data.get('blacklists', []))
    data['blacklists'] = [b for b in data.get('blacklists', []) if not (b['user_id'] == user_id and b['blocked_user_id'] == blocked_user_id)]
    if len(data['blacklists']) < original_len:
        save_data(data)
        return True
    return False


def get_blacklist(user_id):
    """获取用户的黑名单列表"""
    data = load_data()
    blocked = []
    for b in data.get('blacklists', []):
        if b['user_id'] == user_id:
            for u in data.get('users', []):
                if u['id'] == b['blocked_user_id']:
                    blocked.append({
                        'id': b['id'],
                        'user': u,
                        'created_at': b['created_at']
                    })
                    break
    return blocked


def is_blocked(user_id, blocked_user_id):
    """检查某用户是否在黑名单中"""
    data = load_data()
    return any(b['user_id'] == user_id and b['blocked_user_id'] == blocked_user_id for b in data.get('blacklists', []))


def get_user_safety_settings(user_id):
    """获取用户安全设置"""
    data = load_data()
    for s in data.get('safety_settings', []):
        if s['user_id'] == user_id:
            return s
    return None


def update_safety_settings(user_id, enabled, hide_contact=False, hide_name=False):
    """更新用户安全设置"""
    data = load_data()
    if 'safety_settings' not in data:
        data['safety_settings'] = []

    existing = None
    for i, s in enumerate(data['safety_settings']):
        if s['user_id'] == user_id:
            existing = i
            break

    settings = {
        'user_id': user_id,
        'enabled': enabled,
        'hide_contact': hide_contact,
        'hide_name': hide_name,
        'updated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }

    if existing is not None:
        data['safety_settings'][existing] = settings
    else:
        data['safety_settings'].append(settings)

    save_data(data)
    return settings


def is_female_only_mode(user_id):
    """检查用户是否开启了女生专属模式"""
    settings = get_user_safety_settings(user_id)
    return settings and settings.get('enabled', False)


def should_hide_contact(viewer_user_id, trip_creator_id):
    """检查是否应该隐藏联系方式"""
    settings = get_user_safety_settings(trip_creator_id)
    if not settings:
        return False
    if settings.get('hide_contact', False):
        # 即使是女性用户，如果开启了hide_contact，也需要检查是否报名被确认
        # 这里简化：创建者自己始终可见
        if viewer_user_id == trip_creator_id:
            return False
        return True
    if settings.get('enabled', False):
        # 女生专属模式下，未登录用户或非女性用户隐藏联系方式
        if not viewer_user_id:
            return True
        data = load_data()
        viewer = None
        for u in data.get('users', []):
            if u['id'] == viewer_user_id:
                viewer = u
                break
        if not viewer or viewer.get('gender') != '女':
            return True
    return False


def is_trip_visible_to_user(trip, viewer_user_id):
    """检查行程是否对当前用户可见（考虑女生专属模式）"""
    creator_id = trip.get('creator_id')
    if not creator_id:
        return True

    settings = get_user_safety_settings(creator_id)
    if not settings or not settings.get('enabled', False):
        return True

    # 女生专属模式开启时，只有女性用户能看到
    if not viewer_user_id:
        return False

    data = load_data()
    viewer = None
    for u in data.get('users', []):
        if u['id'] == viewer_user_id:
            viewer = u
            break

    if viewer and viewer.get('gender') == '女':
        return True

    # 创建者自己始终可见
    if viewer_user_id == creator_id:
        return True

    return False


@app.route('/')
def index():
    """首页 - Hero 大图 + 最新3条行程 + 搜索框"""
    data = load_data()
    # 按日期排序，取最新3条
    sorted_trips = sorted(data['trips'], key=lambda x: x['date'], reverse=True)
    latest_trips = sorted_trips[:3]
    # 给每条行程添加状态显示信息和图片
    for trip in latest_trips:
        recalc_trip_people(trip)
        trip['status_info'] = get_status_info(trip['status'])
        trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
        ensure_trip_creator(trip)

    hero_image = url_for('static', filename='images/hero.jpg')
    return render_template('index.html', trips=latest_trips, hero_image=hero_image)


@app.route('/trips')
def trip_list():
    """搭子列表页 - 卡片式网格布局"""
    data = load_data()
    query = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()

    trips = data['trips']
    current_user = get_current_user()

    # 女生专属模式筛选
    filtered_trips = []
    for t in trips:
        if is_trip_visible_to_user(t, current_user['id'] if current_user else None):
            filtered_trips.append(t)
    trips = filtered_trips

    # 按目的地搜索
    if query:
        trips = [t for t in trips if query.lower() in t['destination'].lower() or query.lower() in t['title'].lower()]

    # 按状态筛选
    if status_filter:
        trips = [t for t in trips if t['status'] == status_filter]

    # 按日期排序
    trips = sorted(trips, key=lambda x: x['date'], reverse=True)

    # 给每条行程添加状态显示信息和图片
    for trip in trips:
        recalc_trip_people(trip)
        trip['status_info'] = get_status_info(trip['status'])
        trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
        ensure_trip_creator(trip)

    return render_template('trips.html', trips=trips, query=query, status_filter=status_filter, status_map=STATUS_MAP)


@app.route('/trip/<int:trip_id>')
def trip_detail(trip_id):
    """行程详情页"""
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash('行程不存在', 'error')
        return redirect(url_for('trip_list'))

    trip['status_info'] = get_status_info(trip['status'])
    trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
    trip['likes_count'] = get_trip_likes_count(trip_id)
    trip['favorites_count'] = get_trip_favorites_count(trip_id)
    ensure_trip_creator(trip)
    recalc_trip_people(trip)

    # 计算已确认报名人数
    confirmed_count = len([a for a in trip.get('applications', []) if a.get('status') == 'confirmed'])
    trip['confirmed_count'] = confirmed_count

    current_user = get_current_user()
    has_liked = False
    has_favorited = False
    is_creator = False
    if current_user:
        has_liked = user_has_liked(current_user['id'], trip_id)
        has_favorited = user_has_favorited(current_user['id'], trip_id)
        is_creator = trip.get('creator_id') == current_user['id']

    # 检查是否应隐藏联系方式
    hide_contact = should_hide_contact(current_user['id'] if current_user else None, trip.get('creator_id'))

    return render_template('trip_detail.html', trip=trip,
                           has_liked=has_liked, has_favorited=has_favorited,
                           is_creator=is_creator, hide_contact=hide_contact)


@app.route('/create', methods=['GET', 'POST'])
def create_trip():
    """发布搭子页面"""
    # 检查登录状态
    current_user = get_current_user()
    if not current_user:
        flash('请先登录后再发布行程', 'error')
        return redirect(url_for('login', next=request.url))

    if request.method == 'POST':
        # 获取表单数据
        title = request.form.get('title', '').strip()
        destination = request.form.get('destination', '').strip()
        date = request.form.get('date', '').strip()
        people_needed = request.form.get('people_needed', '').strip()
        description = request.form.get('description', '').strip()
        contact = request.form.get('contact', '').strip()
        image_prompt = request.form.get('image_prompt', '').strip()

        # 表单校验
        errors = []
        if not title:
            errors.append('请填写行程标题')
        if not destination:
            errors.append('请填写目的地')
        if not date:
            errors.append('请选择出发日期')
        if not people_needed:
            errors.append('请填写需要的人数')
        elif not people_needed.isdigit() or int(people_needed) < 1:
            errors.append('人数必须是大于0的数字')
        if not description:
            errors.append('请填写行程描述')
        if not contact:
            errors.append('请填写联系方式')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('create_trip.html', form_data=request.form)

        # 保存新行程
        data = load_data()
        new_id = max([t['id'] for t in data['trips']], default=0) + 1
        if not image_prompt:
            image_prompt = f"{destination}风景，旅行，高清摄影"
        new_trip = {
            'id': new_id,
            'title': title,
            'destination': destination,
            'date': date,
            'people_needed': int(people_needed),
            'current_people': 1,
            'description': description,
            'contact': contact,
            'status': 'recruiting',
            'image_prompt': image_prompt,
            'creator_id': current_user['id'],
            'creator_name': current_user['username'],
            'applications': []
        }
        data['trips'].append(new_trip)
        save_data(data)

        flash('行程发布成功！', 'success')

        # 同步行程信息给紧急联系人
        sync_trip_to_emergency_contacts(current_user['id'], new_trip)

        return redirect(url_for('trip_detail', trip_id=new_id))

    return render_template('create_trip.html', form_data={})


@app.route('/trip/<int:trip_id>/apply', methods=['POST'])
def apply_trip(trip_id):
    """提交报名申请"""
    trip = get_trip_by_id(trip_id)
    if not trip:
        flash('行程不存在', 'error')
        return redirect(url_for('trip_list'))

    # 检查状态
    if trip['status'] != 'recruiting':
        flash('该行程当前不接受报名', 'error')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    # 获取表单数据
    name = request.form.get('name', '').strip()
    contact = request.form.get('contact', '').strip()
    message = request.form.get('message', '').strip()

    # 表单校验
    errors = []
    if not name:
        errors.append('请填写您的姓名')
    if not contact:
        errors.append('请填写您的联系方式')

    if errors:
        for error in errors:
            flash(error, 'error')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    # 保存报名信息
    data = load_data()
    trip_obj = None
    for t in data['trips']:
        if t['id'] == trip_id:
            t['applications'].append({
                'name': name,
                'contact': contact,
                'message': message,
                'status': 'pending',
                'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            })
            trip_obj = t
            break

    save_data(data)

    # 给行程创建者发送通知
    if trip_obj and trip_obj.get('creator_id'):
        creator_id = trip_obj['creator_id']
        create_notification(
            user_id=creator_id,
            type='application',
            title='收到新的报名申请',
            message=f'「{name}」报名了你的行程「{trip_obj["title"]}」，请及时确认',
            trip_id=trip_id
        )

    flash('报名申请已提交，等待发起人确认', 'success')

    # 同步行程信息给紧急联系人
    current_user_obj = get_current_user()
    if trip_obj and current_user_obj:
        sync_trip_to_emergency_contacts(current_user_obj['id'], trip_obj)

    return redirect(url_for('trip_detail', trip_id=trip_id))


@app.route('/login', methods=['GET', 'POST'])
def login():
    """用户登录"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        errors = []
        if not username:
            errors.append('请输入用户名')
        if not password:
            errors.append('请输入密码')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('login.html', form_data=request.form)

        # 验证用户
        data = load_data()
        user = None
        for u in data.get('users', []):
            if u['username'] == username and u['password'] == password:
                user = u
                break

        if not user:
            flash('用户名或密码错误', 'error')
            return render_template('login.html', form_data=request.form)

        # 登录成功，写入 session
        session['user_id'] = user['id']
        session['username'] = user['username']
        flash(f'欢迎回来，{user["username"]}！', 'success')

        next_url = request.args.get('next', url_for('index'))
        return redirect(next_url)

    return render_template('login.html', form_data={})


@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    """管理员登录"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        errors = []
        if not username:
            errors.append('请输入账号')
        if not password:
            errors.append('请输入密码')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('admin_login.html', form_data=request.form)

        if username == 'admin' and password == 'admin123':
            session['user_id'] = 0
            session['username'] = 'admin'
            session['is_admin'] = True
            flash('管理员登录成功', 'success')
            return redirect(url_for('admin', key='admin123'))
        else:
            flash('管理员账号或密码错误', 'error')
            return render_template('admin_login.html', form_data=request.form)

    return render_template('admin_login.html', form_data={})


@app.route('/register', methods=['GET', 'POST'])
def register():
    """用户注册"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        gender = request.form.get('gender', '').strip()

        errors = []
        if not username:
            errors.append('请输入用户名')
        elif len(username) < 2:
            errors.append('用户名至少2个字符')
        if not email:
            errors.append('请输入邮箱')
        if not password:
            errors.append('请输入密码')
        elif len(password) < 6:
            errors.append('密码至少6位')
        elif password != confirm_password:
            errors.append('两次输入的密码不一致')
        if not gender:
            errors.append('请选择性别')

        # 检查用户名是否已存在
        data = load_data()
        for u in data.get('users', []):
            if u['username'] == username:
                errors.append('用户名已被注册')
                break

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('register.html', form_data=request.form)

        # 创建新用户
        if 'users' not in data:
            data['users'] = []

        new_id = max([u['id'] for u in data['users']], default=0) + 1
        new_user = {
            'id': new_id,
            'username': username,
            'email': email,
            'password': password,
            'gender': gender,
            'created_at': datetime.now().strftime('%Y-%m-%d')
        }
        data['users'].append(new_user)
        save_data(data)

        flash('注册成功！请登录', 'success')
        return redirect(url_for('login'))

    return render_template('register.html', form_data={})


@app.route('/logout')
def logout():
    """用户登出"""
    session.clear()
    flash('已退出登录', 'success')
    return redirect(url_for('index'))


@app.route('/admin')
def admin():
    """管理后台 - 需要管理员登录"""
    # 检查是否已登录为管理员
    if not session.get('is_admin') or session.get('username') != 'admin':
        flash('请先登录管理员账号', 'error')
        return redirect(url_for('admin_login'))

    data = load_data()
    trips = sorted(data['trips'], key=lambda x: x['date'], reverse=True)
    for trip in trips:
        trip['status_info'] = get_status_info(trip['status'])

    users = data.get('users', [])

    # 获取所有举报记录，并关联用户信息
    reports = data.get('reports', [])
    reports_with_users = []
    for r in sorted(reports, key=lambda x: x['created_at'], reverse=True):
        from_user = None
        to_user = None
        for u in users:
            if u['id'] == r['from_user_id']:
                from_user = u
            if u['id'] == r['to_user_id']:
                to_user = u
        reports_with_users.append({
            'id': r['id'],
            'from_user': from_user,
            'to_user': to_user,
            'type': r['type'],
            'type_label': REPORT_TYPES.get(r['type'], r['type']),
            'description': r['description'],
            'status': r['status'],
            'created_at': r['created_at']
        })

    return render_template('admin.html', trips=trips, users=users,
                           reports=reports_with_users, report_types=REPORT_TYPES,
                           status_map=STATUS_MAP)


@app.route('/admin/<int:trip_id>/status', methods=['POST'])
def admin_update_status(trip_id):
    """管理员修改行程状态"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        return jsonify({'success': False, 'message': '请先登录管理员账号'}), 403

    new_status = request.form.get('status', '')
    if new_status not in STATUS_MAP:
        return jsonify({'success': False, 'message': '无效状态'}), 400

    data = load_data()
    updated_trip = None
    old_status = None
    for t in data['trips']:
        if t['id'] == trip_id:
            old_status = t['status']
            t['status'] = new_status
            updated_trip = t
            break

    save_data(data)

    # 给行程创建者发送状态变更通知
    if updated_trip and updated_trip.get('creator_id') and old_status != new_status:
        status_label = STATUS_MAP.get(new_status, {}).get('label', new_status)
        create_notification(
            user_id=updated_trip['creator_id'],
            type='status_change',
            title='行程状态已更新',
            message=f'你的行程「{updated_trip["title"]}」状态已变更为「{status_label}」',
            trip_id=trip_id
        )

    flash('状态更新成功', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/<int:trip_id>/delete', methods=['POST'])
def admin_delete_trip(trip_id):
    """管理员删除行程"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        return jsonify({'success': False, 'message': '请先登录管理员账号'}), 403

    data = load_data()
    data['trips'] = [t for t in data['trips'] if t['id'] != trip_id]
    save_data(data)

    flash('行程已删除', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/report/<int:report_id>/status', methods=['POST'])
def admin_update_report_status(report_id):
    """管理员处理举报"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        return jsonify({'success': False, 'message': '请先登录管理员账号'}), 403

    new_status = request.form.get('status', '')
    if new_status not in ['pending', 'resolved', 'rejected']:
        return jsonify({'success': False, 'message': '无效状态'}), 400

    data = load_data()

    # 驳回举报时删除举报记录
    if new_status == 'rejected':
        original_len = len(data.get('reports', []))
        data['reports'] = [r for r in data.get('reports', []) if r['id'] != report_id]
        if len(data['reports']) < original_len:
            save_data(data)
            flash('举报已驳回并删除', 'success')
        else:
            flash('举报记录不存在', 'error')
        return redirect(url_for('admin'))

    # 其他状态更新
    for r in data.get('reports', []):
        if r['id'] == report_id:
            r['status'] = new_status
            break

    save_data(data)
    flash('举报状态已更新', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/<int:user_id>/ban', methods=['POST'])
def admin_ban_user(user_id):
    """管理员拉黑用户并删除其所有行程"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        return jsonify({'success': False, 'message': '请先登录管理员账号'}), 403

    data = load_data()

    # 1. 将用户标记为已拉黑（禁用）
    user = None
    for u in data.get('users', []):
        if u['id'] == user_id:
            user = u
            break

    if not user:
        flash('用户不存在', 'error')
        return redirect(url_for('admin'))

    # 标记用户为已禁用
    user['is_banned'] = True
    user['banned_at'] = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    # 2. 删除该用户的所有行程
    deleted_count = 0
    data['trips'] = [t for t in data.get('trips', []) if t.get('creator_id') != user_id]
    deleted_count = len(data.get('trips', []))  # 简化统计

    # 3. 给被拉黑用户发送通知
    create_notification(
        user_id=user_id,
        type='status_change',
        title='账号已被限制',
        message='由于违反平台规定，您的账号已被限制使用，发布的行程已被下架。如有疑问请联系管理员。'
    )

    save_data(data)
    flash(f'用户「{user["username"]}」已被拉黑，其发布的行程已下架', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/<int:user_id>/unban', methods=['POST'])
def admin_unban_user(user_id):
    """管理员解除用户拉黑"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        return jsonify({'success': False, 'message': '请先登录管理员账号'}), 403

    data = load_data()

    user = None
    for u in data.get('users', []):
        if u['id'] == user_id:
            user = u
            break

    if not user:
        flash('用户不存在', 'error')
        return redirect(url_for('admin'))

    user['is_banned'] = False
    if 'banned_at' in user:
        del user['banned_at']

    save_data(data)
    flash(f'用户「{user["username"]}」已解除拉黑', 'success')
    return redirect(url_for('admin'))


@app.route('/admin/user/<int:user_id>/detail')
def admin_user_detail(user_id):
    """管理员查看用户详情"""
    if not session.get('is_admin') or session.get('username') != 'admin':
        flash('请先登录管理员账号', 'error')
        return redirect(url_for('admin_login'))

    data = load_data()
    user = None
    for u in data.get('users', []):
        if u['id'] == user_id:
            user = u
            break

    if not user:
        flash('用户不存在', 'error')
        return redirect(url_for('admin'))

    # 获取用户的行程
    user_trips = [t for t in data['trips'] if t.get('creator_id') == user_id]
    for trip in user_trips:
        recalc_trip_people(trip)
        trip['status_info'] = get_status_info(trip['status'])
        trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
        ensure_trip_creator(trip)

    # 获取用户的举报记录（被举报）
    user_reports = [r for r in data.get('reports', []) if r.get('to_user_id') == user_id]
    # 获取用户发起的举报（作为举报人）
    initiated_reports = [r for r in data.get('reports', []) if r.get('from_user_id') == user_id]
    report_types = {
        'spam': '垃圾信息',
        'harassment': '骚扰他人',
        'fraud': '欺诈行为',
        'inappropriate': '不当内容',
        'other': '其他'
    }
    for r in user_reports:
        r['type_label'] = report_types.get(r.get('type', ''), r.get('type', ''))
    for r in initiated_reports:
        r['type_label'] = report_types.get(r.get('type', ''), r.get('type', ''))

    # 获取用户收到的评价
    reviews = get_user_reviews(user_id)
    credit_score = get_user_credit_score(user_id)
    credit_level = get_credit_level(credit_score)

    return render_template('admin_user_detail.html', user=user, trips=user_trips,
                           reports=user_reports, initiated_reports=initiated_reports,
                           reviews=reviews, credit_score=credit_score, credit_level=credit_level)


@app.route('/my_trips')
def my_trips():
    """我的行程页面 - 显示当前登录用户创建的所有行程"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    data = load_data()
    my_trips_list = [t for t in data['trips'] if t.get('creator_id') == current_user['id']]
    my_trips_list = sorted(my_trips_list, key=lambda x: x['date'], reverse=True)

    for trip in my_trips_list:
        recalc_trip_people(trip)
        trip['status_info'] = get_status_info(trip['status'])
        trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
        ensure_trip_creator(trip)

    # 统计
    stats = {
        'total': len(my_trips_list),
        'recruiting': len([t for t in my_trips_list if t['status'] == 'recruiting']),
        'full': len([t for t in my_trips_list if t['status'] == 'full']),
        'ended': len([t for t in my_trips_list if t['status'] == 'ended']),
        'total_applications': sum(len(t.get('applications', [])) for t in my_trips_list),
        'pending_applications': sum(
            len([a for a in t.get('applications', []) if a.get('status') == 'pending'])
            for t in my_trips_list
        )
    }

    # 获取所有用户列表，用于匹配报名者
    all_users = data.get('users', [])

    return render_template('my_trips.html', trips=my_trips_list, stats=stats, all_users=all_users)


@app.route('/my_trips/<int:trip_id>/edit', methods=['GET', 'POST'])
def edit_trip(trip_id):
    """编辑我的行程"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    data = load_data()
    trip = None
    for t in data['trips']:
        if t['id'] == trip_id:
            trip = t
            break

    if not trip:
        flash('行程不存在', 'error')
        return redirect(url_for('my_trips'))

    if trip.get('creator_id') != current_user['id']:
        flash('无权编辑此行程', 'error')
        return redirect(url_for('my_trips'))

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        destination = request.form.get('destination', '').strip()
        date = request.form.get('date', '').strip()
        people_needed = request.form.get('people_needed', '').strip()
        description = request.form.get('description', '').strip()
        contact = request.form.get('contact', '').strip()
        image_prompt = request.form.get('image_prompt', '').strip()

        errors = []
        if not title:
            errors.append('请填写行程标题')
        if not destination:
            errors.append('请填写目的地')
        if not date:
            errors.append('请选择出发日期')
        if not people_needed:
            errors.append('请填写需要的人数')
        elif not people_needed.isdigit() or int(people_needed) < 1:
            errors.append('人数必须是大于0的数字')
        if not description:
            errors.append('请填写行程描述')
        if not contact:
            errors.append('请填写联系方式')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('edit_trip.html', trip=trip, form_data=request.form)

        trip['title'] = title
        trip['destination'] = destination
        trip['date'] = date
        trip['people_needed'] = int(people_needed)
        trip['description'] = description
        trip['contact'] = contact
        if image_prompt:
            trip['image_prompt'] = image_prompt

        save_data(data)
        flash('行程更新成功！', 'success')
        return redirect(url_for('my_trips'))

    return render_template('edit_trip.html', trip=trip, form_data={})


@app.route('/my_trips/<int:trip_id>/delete', methods=['POST'])
def delete_my_trip(trip_id):
    """删除自己发布的行程"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login'))

    data = load_data()
    trip = None
    for t in data['trips']:
        if t['id'] == trip_id:
            trip = t
            break

    if not trip:
        flash('行程不存在', 'error')
        return redirect(url_for('my_trips'))

    if trip.get('creator_id') != current_user['id']:
        flash('无权删除此行程', 'error')
        return redirect(url_for('my_trips'))

    data['trips'] = [t for t in data['trips'] if t['id'] != trip_id]
    save_data(data)
    flash('行程已删除', 'success')
    return redirect(url_for('my_trips'))


@app.route('/check_application', methods=['GET', 'POST'])
def check_application():
    """查询报名状态页面"""
    results = []
    query_name = ''
    if request.method == 'POST':
        query_name = request.form.get('name', '').strip()
        if query_name:
            data = load_data()
            for trip in data.get('trips', []):
                for app in trip.get('applications', []):
                    if app.get('name') == query_name:
                        trip_copy = dict(trip)
                        trip_copy['status_info'] = get_status_info(trip['status'])
                        app_copy = dict(app)
                        app_copy['trip_title'] = trip['title']
                        app_copy['trip_destination'] = trip['destination']
                        app_copy['trip_date'] = trip['date']
                        results.append({
                            'trip': trip_copy,
                            'application': app_copy
                        })

    return render_template('check_application.html',
                           results=results,
                           query_name=query_name)


@app.route('/profile', methods=['GET', 'POST'])
def profile():
    """个人中心页面 - 查看和编辑个人信息"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    data = load_data()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        gender = request.form.get('gender', '').strip()
        old_password = request.form.get('old_password', '').strip()
        new_password = request.form.get('new_password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()

        errors = []
        if not username:
            errors.append('请输入用户名')
        elif len(username) < 2:
            errors.append('用户名至少2个字符')
        if not email:
            errors.append('请输入邮箱')

        # 检查用户名是否已被其他用户使用
        for u in data.get('users', []):
            if u['id'] != current_user['id'] and u['username'] == username:
                errors.append('用户名已被使用')
                break

        # 如果填写了密码修改
        if old_password or new_password:
            user_in_db = None
            for u in data.get('users', []):
                if u['id'] == current_user['id']:
                    user_in_db = u
                    break

            if not user_in_db or user_in_db['password'] != old_password:
                errors.append('原密码错误')
            elif len(new_password) < 6:
                errors.append('新密码至少6位')
            elif new_password != confirm_password:
                errors.append('两次输入的新密码不一致')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('profile.html', user=current_user)

        # 更新用户信息
        for u in data.get('users', []):
            if u['id'] == current_user['id']:
                u['username'] = username
                u['email'] = email
                u['gender'] = gender
                if new_password:
                    u['password'] = new_password
                # 更新 session
                session['username'] = username
                current_user = u
                break

        # 同步更新所有行程的 creator_name
        for t in data.get('trips', []):
            if t.get('creator_id') == current_user['id']:
                t['creator_name'] = username

        save_data(data)
        flash('个人信息更新成功', 'success')
        return redirect(url_for('profile'))

    # 统计用户发布的行程数
    trip_count = len([t for t in data.get('trips', []) if t.get('creator_id') == current_user['id']])

    return render_template('profile.html', user=current_user, trip_count=trip_count)


def recalc_trip_people(trip):
    """重新计算行程的已确认人数"""
    # 检查行程是否过期
    today = datetime.now().strftime('%Y-%m-%d')
    if trip.get('date') and trip['date'] < today and trip.get('status') != 'ended':
        trip['status'] = 'ended'
    confirmed = len([a for a in trip.get('applications', []) if a.get('status') == 'confirmed'])
    trip['current_people'] = confirmed + 1
    if trip['current_people'] >= trip['people_needed']:
        trip['status'] = 'full'
    elif trip['status'] == 'full' and trip['current_people'] < trip['people_needed']:
        trip['status'] = 'recruiting'


@app.route('/trip/<int:trip_id>/applications/<int:app_index>/confirm', methods=['POST'])
def confirm_application(trip_id, app_index):
    """行程创建者确认报名申请"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    data = load_data()
    trip = None
    for t in data['trips']:
        if t['id'] == trip_id:
            trip = t
            break

    if not trip:
        return jsonify({'success': False, 'message': '行程不存在'}), 404

    if trip.get('creator_id') != current_user['id']:
        return jsonify({'success': False, 'message': '无权操作'}), 403

    apps = trip.get('applications', [])
    if app_index < 0 or app_index >= len(apps):
        return jsonify({'success': False, 'message': '报名记录不存在'}), 404

    app = apps[app_index]
    if app.get('status') != 'pending':
        return jsonify({'success': False, 'message': '该报名已处理'}), 400

    # 检查是否已满
    confirmed_count = len([a for a in apps if a.get('status') == 'confirmed'])
    if confirmed_count + 1 >= trip['people_needed']:
        # 可以确认，但会满员
        pass

    app['status'] = 'confirmed'
    recalc_trip_people(trip)
    became_full = trip['status'] == 'full'
    save_data(data)

    # 给报名者同步行程信息到紧急联系人
    data = load_data()
    applicant_user = None
    for u in data.get('users', []):
        if u['username'] == app.get('name'):
            applicant_user = u
            break
    if applicant_user:
        sync_trip_to_emergency_contacts(applicant_user['id'], trip)

    # 发送满员通知
    if became_full:
        create_notification(
            user_id=current_user['id'],
            type='trip_full',
            title='行程已满员',
            message=f'你的行程「{trip["title"]}」报名人数已达上限',
            trip_id=trip_id
        )

    return jsonify({
        'success': True,
        'message': '已确认报名',
        'current_people': trip['current_people'],
        'status': trip['status']
    })


@app.route('/trip/<int:trip_id>/applications/<int:app_index>/reject', methods=['POST'])
def reject_application(trip_id, app_index):
    """行程创建者拒绝报名申请"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    data = load_data()
    trip = None
    for t in data['trips']:
        if t['id'] == trip_id:
            trip = t
            break

    if not trip:
        return jsonify({'success': False, 'message': '行程不存在'}), 404

    if trip.get('creator_id') != current_user['id']:
        return jsonify({'success': False, 'message': '无权操作'}), 403

    apps = trip.get('applications', [])
    if app_index < 0 or app_index >= len(apps):
        return jsonify({'success': False, 'message': '报名记录不存在'}), 404

    app = apps[app_index]
    if app.get('status') != 'pending':
        return jsonify({'success': False, 'message': '该报名已处理'}), 400

    app['status'] = 'rejected'
    recalc_trip_people(trip)
    save_data(data)

    return jsonify({
        'success': True,
        'message': '已拒绝报名',
        'current_people': trip['current_people'],
        'status': trip['status']
    })


@app.route('/trip/<int:trip_id>/like', methods=['POST'])
def like_trip(trip_id):
    """点赞/取消点赞行程"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    trip = get_trip_by_id(trip_id)
    if not trip:
        return jsonify({'success': False, 'message': '行程不存在'}), 404

    is_liked = toggle_like(current_user['id'], trip_id)
    count = get_trip_likes_count(trip_id)
    return jsonify({'success': True, 'liked': is_liked, 'count': count})


@app.route('/trip/<int:trip_id>/favorite', methods=['POST'])
def favorite_trip(trip_id):
    """收藏/取消收藏行程"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    trip = get_trip_by_id(trip_id)
    if not trip:
        return jsonify({'success': False, 'message': '行程不存在'}), 404

    is_favorited = toggle_favorite(current_user['id'], trip_id)
    count = get_trip_favorites_count(trip_id)
    return jsonify({'success': True, 'favorited': is_favorited, 'count': count})


@app.route('/notifications')
def notifications():
    """通知中心页面"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    user_notifications = get_user_notifications(current_user['id'])
    unread_count = get_unread_count(current_user['id'])
    liked_trips = get_user_likes(current_user['id'])
    favorite_trips = get_user_favorites(current_user['id'])

    # 通知类型图标映射
    type_icons = {
        'application': '📝',
        'status_change': '🔄',
        'trip_full': '✅',
        'system': '📢',
        'application_confirmed': '✅',
        'application_rejected': '❌'
    }

    return render_template('notifications.html',
                           notifications=user_notifications,
                           unread_count=unread_count,
                           type_icons=type_icons,
                           liked_trips=liked_trips,
                           favorite_trips=favorite_trips)


@app.route('/notifications/<int:notification_id>/read', methods=['POST'])
def read_notification(notification_id):
    """标记单条通知为已读"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    if mark_notification_read(notification_id, current_user['id']):
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': '通知不存在'}), 404


@app.route('/notifications/read_all', methods=['POST'])
def read_all_notifications():
    """标记所有通知为已读"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    mark_all_notifications_read(current_user['id'])
    return jsonify({'success': True})


@app.route('/organizer/<int:user_id>')
def organizer(user_id):
    """组织者信息页面"""
    data = load_data()
    user = None
    for u in data.get('users', []):
        if u['id'] == user_id:
            user = u
            break

    if not user:
        flash('用户不存在', 'error')
        return redirect(url_for('index'))

    # 获取该用户发布的所有行程
    user_trips = [t for t in data['trips'] if t.get('creator_id') == user_id]
    user_trips = sorted(user_trips, key=lambda x: x['date'], reverse=True)

    for trip in user_trips:
        recalc_trip_people(trip)
        trip['status_info'] = get_status_info(trip['status'])
        trip['image_url'] = get_image_url(trip.get('image_prompt', ''), "landscape_16_9")
        ensure_trip_creator(trip)

    # 统计
    trip_count = len(user_trips)
    recruiting_count = len([t for t in user_trips if t['status'] == 'recruiting'])

    return render_template('organizer.html', organizer_user=user,
                           trips=user_trips, trip_count=trip_count,
                           recruiting_count=recruiting_count)


@app.route('/organizer/<int:user_id>/reviews')
def organizer_reviews(user_id):
    """查看用户的评价列表"""
    data = load_data()
    user = None
    for u in data.get('users', []):
        if u['id'] == user_id:
            user = u
            break
    if not user:
        flash('用户不存在', 'error')
        return redirect(url_for('index'))

    credit_score = get_user_credit_score(user_id)
    credit_level = get_credit_level(credit_score)
    reviews = get_user_reviews(user_id)

    return render_template('organizer_reviews.html',
                           organizer_user=user,
                           credit_score=credit_score,
                           credit_level=credit_level,
                           reviews=reviews)


@app.route('/trip/<int:trip_id>/review/<int:to_user_id>', methods=['GET', 'POST'])
def review_user(trip_id, to_user_id):
    """评价同行用户"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    trip = get_trip_by_id(trip_id)
    if not trip:
        flash('行程不存在', 'error')
        return redirect(url_for('trip_list'))

    if trip['status'] != 'ended':
        flash('只有已结束的行程才能评价', 'error')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    if not can_review(current_user['id'], to_user_id, trip_id):
        flash('只有参与该行程的用户才能互相评价', 'error')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    # 检查是否已评价过
    data = load_data()
    for r in data.get('reviews', []):
        if r['from_user_id'] == current_user['id'] and r['to_user_id'] == to_user_id and r['trip_id'] == trip_id:
            flash('您已经评价过该用户', 'error')
            return redirect(url_for('trip_detail', trip_id=trip_id))

    to_user = None
    for u in data.get('users', []):
        if u['id'] == to_user_id:
            to_user = u
            break
    if not to_user:
        flash('用户不存在', 'error')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    if request.method == 'POST':
        rating = request.form.get('rating', '').strip()
        comment = request.form.get('comment', '').strip()

        errors = []
        if not rating:
            errors.append('请选择评分')
        elif not rating.isdigit() or int(rating) < 1 or int(rating) > 5:
            errors.append('评分必须在1-5之间')
        if not comment:
            errors.append('请填写评价内容')

        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('review_form.html', trip=trip, to_user=to_user)

        create_review(current_user['id'], to_user_id, trip_id, int(rating), comment)
        flash('评价提交成功！', 'success')
        return redirect(url_for('trip_detail', trip_id=trip_id))

    return render_template('review_form.html', trip=trip, to_user=to_user)


@app.route('/report', methods=['GET', 'POST'])
def report_user():
    """举报用户页面"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    to_user_id = request.args.get('user_id', type=int)
    trip_id = request.args.get('trip_id', type=int, default=0)

    data = load_data()
    to_user = None
    for u in data.get('users', []):
        if u['id'] == to_user_id:
            to_user = u
            break

    if not to_user:
        flash('用户不存在', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        report_type = request.form.get('report_type', '').strip()
        description = request.form.get('description', '').strip()

        errors = []
        if not report_type:
            errors.append('请选择举报类型')
        if not description:
            errors.append('请填写举报描述')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            create_report(current_user['id'], to_user_id, trip_id, report_type, description)
            flash('举报已提交，我们会尽快处理', 'success')
            return redirect(url_for('index'))

    return render_template('report_form.html', to_user=to_user, trip_id=trip_id, report_types=REPORT_TYPES)


@app.route('/blacklist', methods=['GET', 'POST'])
def blacklist():
    """黑名单管理页面"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    if request.method == 'POST':
        blocked_user_id = request.form.get('blocked_user_id', type=int)
        action = request.form.get('action', '')

        if action == 'add':
            if add_to_blacklist(current_user['id'], blocked_user_id):
                flash('已将该用户加入黑名单', 'success')
            else:
                flash('该用户已在黑名单中', 'info')
        elif action == 'remove':
            if remove_from_blacklist(current_user['id'], blocked_user_id):
                flash('已将该用户移出黑名单', 'success')
            else:
                flash('操作失败', 'error')

        return redirect(url_for('blacklist'))

    blocked_users = get_blacklist(current_user['id'])
    reports = get_user_reports(current_user['id'])
    return render_template('blacklist.html', blocked_users=blocked_users, reports=reports, report_types=REPORT_TYPES)


@app.route('/safety_settings', methods=['GET', 'POST'])
def safety_settings():
    """女生专属安全设置页面"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    # 检查用户性别
    if current_user.get('gender') != '女':
        flash('仅女性用户可开启女生专属模式', 'error')
        return redirect(url_for('profile'))

    if request.method == 'POST':
        enabled = request.form.get('enabled') == 'on'
        hide_contact = request.form.get('hide_contact') == 'on'
        hide_name = request.form.get('hide_name') == 'on'

        update_safety_settings(current_user['id'], enabled, hide_contact, hide_name)
        flash('安全设置已更新', 'success')
        return redirect(url_for('safety_settings'))

    settings = get_user_safety_settings(current_user['id'])
    return render_template('safety_settings.html', settings=settings)


@app.route('/emergency_contacts', methods=['GET', 'POST'])
def emergency_contacts():
    """紧急联系人管理页面"""
    current_user = get_current_user()
    if not current_user:
        flash('请先登录', 'error')
        return redirect(url_for('login', next=request.url))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        relation = request.form.get('relation', '').strip()

        errors = []
        if not name:
            errors.append('请填写联系人姓名')
        if not phone:
            errors.append('请填写联系人电话')
        elif not phone.isdigit() or len(phone) != 11:
            errors.append('请输入11位手机号')
        if not relation:
            errors.append('请选择与联系人的关系')

        # 检查是否已有3个联系人
        existing = get_user_emergency_contacts(current_user['id'])
        if len(existing) >= 3:
            errors.append('最多只能绑定3位紧急联系人')

        if errors:
            for error in errors:
                flash(error, 'error')
        else:
            add_emergency_contact(current_user['id'], name, phone, relation)
            flash('紧急联系人添加成功', 'success')
            return redirect(url_for('emergency_contacts'))

    contacts = get_user_emergency_contacts(current_user['id'])
    syncs = get_emergency_syncs(current_user['id'])
    return render_template('emergency_contacts.html', contacts=contacts, syncs=syncs)


@app.route('/emergency_contacts/<int:contact_id>/delete', methods=['POST'])
def delete_emergency_contact_route(contact_id):
    """删除紧急联系人"""
    current_user = get_current_user()
    if not current_user:
        return jsonify({'success': False, 'message': '请先登录'}), 401

    if delete_emergency_contact(contact_id, current_user['id']):
        flash('紧急联系人已删除', 'success')
    else:
        flash('删除失败', 'error')
    return redirect(url_for('emergency_contacts'))


@app.context_processor
def inject_globals():
    """注入全局变量到模板"""
    user = get_current_user()
    unread_count = 0
    if user:
        unread_count = get_unread_count(user['id'])
    return {
        'site_name': 'TripPartner',
        'current_year': datetime.now().year,
        'current_user': user,
        'unread_count': unread_count
    }


# 启动说明：
# 1. 确保已安装 Flask：pip install flask
# 2. 在项目根目录下执行：python app.py
# 3. 打开浏览器访问：http://127.0.0.1:5000
# 4. 管理后台访问：http://127.0.0.1:5000/admin?key=admin123
# 5. 默认测试账号：admin / admin123
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
