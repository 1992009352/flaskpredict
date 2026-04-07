"""
Authentication API
"""
from flask import request, jsonify
from flask_jwt_extended import (
    jwt_required, get_jwt_identity
)
from app.api import api_bp
from app import db
from app.models import User
import jwt
from datetime import datetime, timedelta, timezone


def create_token(user_id, secret_key, token_type='access', expires_delta=None):
    """Create JWT token manually to ensure string subject"""
    if expires_delta is None:
        if token_type == 'access':
            expires_delta = timedelta(hours=1)
        else:
            expires_delta = timedelta(days=30)
    
    now = datetime.now(timezone.utc)
    # Use 'user_' prefix (not 'u_' which PyJWT might interpret as number)
    payload = {
        'sub': f'user{user_id}',  # Ensure string, avoid numeric interpretation
        'type': token_type,
        'iat': now,
        'nbf': now,
        'exp': now + expires_delta,
        'jti': f'{user_id}-{int(now.timestamp())}'
    }
    
    return jwt.encode(payload, secret_key, algorithm='HS256')


@api_bp.route('/auth/login', methods=['POST'])
def login():
    """User login"""
    with open('/tmp/login_debug.log', 'a') as f:
        f.write('[DEBUG] login() called\n')
    data = request.get_json()
    
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({'error': 'Please provide username and password'}), 400
    
    user = User.query.filter_by(username=data['username']).first()
    
    if user is None or not user.check_password(data['password']):
        return jsonify({'error': 'Invalid username or password'}), 401
    
    if not user.is_active:
        return jsonify({'error': 'Account is disabled'}), 403
    
    # Update login info
    user.update_login()
    db.session.commit()
    
    # Get secret key from config
    from flask import current_app
    secret_key = current_app.config.get('JWT_SECRET_KEY', 'jwt-secret-key')
    
    # Generate Token manually (always string subject)
    with open('/tmp/login_debug.log', 'a') as f:
        f.write(f'[DEBUG] Creating token for user {user.id}\n')
    access_token = create_token(user.id, secret_key, 'access')
    refresh_token = create_token(user.id, secret_key, 'refresh')
    with open('/tmp/login_debug.log', 'a') as f:
        f.write(f'[DEBUG] Token created: {access_token[:50]}...\n')
    
    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200


@api_bp.route('/auth/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """Refresh token"""
    from flask import current_app
    secret_key = current_app.config.get('JWT_SECRET_KEY', 'jwt-secret-key')
    
    identity = get_jwt_identity()
    user_id = int(identity.split('_')[1]) if '_' in identity else int(identity)
    
    access_token = create_token(user_id, secret_key, 'access')
    return jsonify({'access_token': access_token}), 200


@api_bp.route('/auth/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get user profile"""
    identity = get_jwt_identity()
    # Parse 'user123' format
    import re
    match = re.search(r'(\d+)$', identity)
    user_id = int(match.group(1)) if match else int(identity)
    user = User.query.get(user_id)
    
    if user is None:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify({'user': user.to_dict(include_sensitive=True)}), 200


@api_bp.route('/auth/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update user profile"""
    identity = get_jwt_identity()
    user_id = int(identity.split('_')[1]) if '_' in identity else int(identity)
    user = User.query.get(user_id)
    
    if user is None:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    if data.get('full_name'):
        user.full_name = data['full_name']
    if data.get('phone'):
        user.phone = data['phone']
    if data.get('email'):
        existing = User.query.filter_by(email=data['email']).first()
        if existing and existing.id != user.id:
            return jsonify({'error': 'Email already in use'}), 400
        user.email = data['email']
    
    db.session.commit()
    
    return jsonify({
        'message': 'Update successful',
        'user': user.to_dict()
    }), 200


@api_bp.route('/auth/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change password"""
    identity = get_jwt_identity()
    user_id = int(identity.split('_')[1]) if '_' in identity else int(identity)
    user = User.query.get(user_id)
    
    if user is None:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    if not data.get('old_password') or not data.get('new_password'):
        return jsonify({'error': 'Please provide old and new password'}), 400
    
    if not user.check_password(data['old_password']):
        return jsonify({'error': 'Old password is incorrect'}), 401
    
    user.set_password(data['new_password'])
    db.session.commit()
    
    return jsonify({'message': 'Password changed successfully'}), 200


@api_bp.route('/auth/logout', methods=['POST'])
@jwt_required()
def logout():
    """Logout"""
    return jsonify({'message': 'Logout successful'}), 200
