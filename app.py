"""Flask Web 服务器 - 智能出行助手"""
import json
from flask import Flask, render_template, request, jsonify, session, Response, stream_with_context
import uuid

from agent import TravelAgent
from config import config

app = Flask(__name__)
app.secret_key = 'travel_assistant_secret_key_2026'

sessions = {}


def get_or_create_agent(session_id):
    """获取或创建 Agent 实例"""
    if session_id not in sessions:
        sessions[session_id] = TravelAgent()
    return sessions[session_id]


def get_session_id():
    session_id = session.get('session_id', str(uuid.uuid4()))
    session['session_id'] = session_id
    return session_id


@app.route('/')
def index():
    """首页"""
    get_session_id()
    return render_template('index.html')


@app.route('/api/settings', methods=['GET'])
def get_settings():
    """获取前端配置：城市列表、当前城市、收藏、地图密钥"""
    try:
        agent = get_or_create_agent(get_session_id())
        settings = agent.get_settings()
        return jsonify({
            'success': True,
            'city': settings['city'],
            'cities': settings['cities'],
            'favorites': settings['favorites'],
            'map_key': config.TIANDITU_API_KEY,
            'city_centers': {
                k: {'lat': v['center'][0], 'lng': v['center'][1]}
                for k, v in config.SUPPORTED_CITIES.items()
            },
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/city', methods=['GET', 'POST'])
def city():
    """获取或切换当前城市"""
    try:
        agent = get_or_create_agent(get_session_id())
        if request.method == 'GET':
            return jsonify({'success': True, 'city': agent.session_context.city})

        data = request.json or {}
        city_name = data.get('city', '').strip()
        if not city_name:
            return jsonify({'success': False, 'error': '城市不能为空'}), 400

        normalized = agent.set_city(city_name)
        center = config.get_city_center(normalized)
        return jsonify({
            'success': True,
            'city': normalized,
            'center': {'lat': center[0], 'lng': center[1]},
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/favorites', methods=['GET', 'POST'])
def favorites_api():
    """收藏路线列表 / 新增收藏"""
    try:
        agent = get_or_create_agent(get_session_id())

        if request.method == 'GET':
            return jsonify({'success': True, 'favorites': agent.favorites.list_all()})

        data = request.json or {}
        origin = data.get('origin', '').strip()
        destination = data.get('destination', '').strip()
        city = data.get('city') or agent.session_context.city
        name = data.get('name', '').strip() or None

        if not origin or not destination:
            origin = origin or agent.session_context.origin
            destination = destination or agent.session_context.destination
        if not origin or not destination:
            return jsonify({'success': False, 'error': '请提供起终点'}), 400

        route = agent.favorites.add(origin, destination, city, name)
        return jsonify({'success': True, 'favorite': route})
    except ValueError as e:
        return jsonify({'success': False, 'error': str(e)}), 400
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/favorites/<route_id>', methods=['DELETE'])
def delete_favorite(route_id):
    """删除收藏路线"""
    try:
        agent = get_or_create_agent(get_session_id())
        if agent.favorites.remove(route_id):
            return jsonify({'success': True})
        return jsonify({'success': False, 'error': '未找到该收藏'}), 404
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat():
    """聊天接口"""
    try:
        data = request.json or {}
        user_message = data.get('message', '').strip()

        if not user_message:
            return jsonify({'success': False, 'error': '消息不能为空'}), 400

        agent = get_or_create_agent(get_session_id())

        if data.get('city'):
            agent.set_city(data['city'])

        def generate():
            for event in agent.chat_stream(user_message):
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

        return Response(
            stream_with_context(generate()),
            mimetype='text/event-stream',
            headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'},
        )

    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/clear', methods=['POST'])
def clear_history():
    """清除对话历史"""
    try:
        session_id = session.get('session_id')
        if session_id and session_id in sessions:
            sessions[session_id].reset_memory()

        return jsonify({'success': True, 'message': '对话历史已清除'})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/status', methods=['GET'])
def status():
    """获取系统状态"""
    try:
        agent = get_or_create_agent(get_session_id())
        return jsonify({
            'success': True,
            'status': 'online',
            'services': {
                'llm': '智谱 AI GLM-4',
                'map': '天地图',
                'weather': '心知天气',
            },
            'session_id': session.get('session_id', 'none'),
            'city': agent.session_context.city,
            'favorites_count': len(agent.favorites.list_all()),
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == '__main__':
    try:
        config.validate()
        print("✓ 配置验证通过")
        print(f"✓ 智谱 AI: {config.ZHIPUAI_API_KEY[:10]}...")
        print(f"✓ 天地图: {config.TIANDITU_API_KEY[:10]}...")
        print(f"✓ 心知天气: {config.SENIVERSE_API_KEY}")
        print(f"✓ 支持城市: {', '.join(config.SUPPORTED_CITIES.keys())}")
        print("\n正在启动 Web 服务器...")
        print("访问地址: http://localhost:5000\n")
    except Exception as e:
        print(f"✗ 配置错误: {e}")
        exit(1)

    app.run(host='0.0.0.0', port=5000, debug=True)
