# -*- coding: utf-8 -*-
"""
Prediction API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.api import api_bp
from app import db
from app.models import Prediction, Station
from datetime import datetime, timedelta
import random

def get_user_id_from_identity():
    """Extract user ID from JWT identity"""
    identity = str(get_jwt_identity())
    # Handle formats: "user1", "u_1", "1", etc.
    if identity.startswith('user'):
        return int(identity.replace('user', ''))
    elif '_' in identity:
        return int(identity.split('_')[1])
    return int(identity)


@api_bp.route('/predictions/<int:station_id>', methods=['GET'])
@jwt_required()
def get_predictions(station_id):
    """Get predictions for a station"""
    user_id = get_user_id_from_identity()
    
    time_scale = request.args.get('type', 'day_ahead')
    horizon = request.args.get('horizon', 24, type=int)
    
    predictions = Prediction.query.filter_by(
        station_id=station_id,
        time_scale=time_scale
    ).order_by(Prediction.target_time.asc()).limit(horizon).all()
    
    return jsonify({
        'items': [p.to_dict() for p in predictions],
        'total': len(predictions)
    }), 200


@api_bp.route('/predictions/<int:station_id>', methods=['POST'])
@jwt_required()
def create_prediction(station_id):
    """Create a new prediction"""
    user_id = get_user_id_from_identity()
    
    station = Station.query.get(station_id)
    if not station:
        return jsonify({'error': 'Station not found'}), 404
    
    data = request.get_json()
    time_scale = data.get('type', 'day_ahead')
    horizon = data.get('horizon', 24)
    
    # Mock prediction
    base_power = float(station.capacity) * 0.8
    predictions = []
    
    for h in range(1, horizon + 1):
        pred_time = datetime.utcnow() + timedelta(hours=h)
        predicted_power = base_power * (0.5 + 0.5 * (1 if 8 <= pred_time.hour <= 18 else 0))
        predicted_power *= (0.9 + 0.2 * random.random())
        
        prediction = Prediction(
            station_id=station_id,
            model_id=1,  # Default model ID
            target_time=pred_time,
            time_scale=time_scale,
            predicted_power=predicted_power,
            confidence_lower=predicted_power * 0.9,
            confidence_upper=predicted_power * 1.1,
            forecast_time=datetime.utcnow(),
            forecast_horizon=h,
            status='completed'
        )
        db.session.add(prediction)
        predictions.append(prediction)
    
    db.session.commit()
    
    return jsonify({
        'message': 'Predictions created',
        'count': len(predictions)
    }), 201


@api_bp.route('/predictions/accuracy/<int:station_id>', methods=['GET'])
@jwt_required()
def get_prediction_accuracy(station_id):
    """Get prediction accuracy metrics"""
    user_id = get_user_id_from_identity()
    
    # Mock accuracy metrics
    accuracy = {
        'mape': round(random.uniform(5, 15), 2),
        'rmse': round(random.uniform(0.05, 0.15), 4),
        'mae': round(random.uniform(0.03, 0.10), 4),
        'r2': round(random.uniform(0.85, 0.98), 4),
        'coverage_80': round(random.uniform(0.75, 0.95), 2),
        'coverage_95': round(random.uniform(0.70, 0.90), 2)
    }
    
    return jsonify({
        'station_id': station_id,
        'accuracy': accuracy,
        'period': 'last_30_days'
    }), 200


@api_bp.route('/predictions/compare/<int:station_id>', methods=['GET'])
@jwt_required()
def compare_predictions(station_id):
    """Compare predictions with actual values"""
    user_id = get_user_id_from_identity()
    
    # Mock comparison data
    comparisons = []
    for h in range(1, 25):
        actual = random.uniform(40, 100)
        predicted = actual * (0.9 + 0.2 * random.random())
        comparisons.append({
            'horizon': h,
            'actual': round(actual, 2),
            'predicted': round(predicted, 2),
            'error': round(actual - predicted, 2),
            'error_percent': round((actual - predicted) / actual * 100, 2)
        })
    
    return jsonify({
        'station_id': station_id,
        'comparisons': comparisons
    }), 200
