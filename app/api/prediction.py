"""
预测 API
"""
from flask import request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime, timedelta
from app.api import api_bp
from app import db
from app.models import Station, Model, Prediction, User


@api_bp.route('/prediction/models', methods=['GET'])
@jwt_required()
def list_models():
    """获取模型列表"""
    # 过滤参数
    station_id = request.args.get('station_id', type=int)
    model_type = request.args.get('model_type')
    time_scale = request.args.get('time_scale')
    status = request.args.get('status')
    
    query = Model.query
    
    if station_id:
        query = query.filter_by(station_id=station_id)
    if model_type:
        query = query.filter_by(model_type=model_type)
    if time_scale:
        query = query.filter_by(time_scale=time_scale)
    if status:
        query = query.filter_by(status=status)
    
    models = query.order_by(Model.created_at.desc()).all()
    
    return jsonify({
        'models': [m.to_dict() for m in models],
        'total': len(models)
    }), 200


@api_bp.route('/prediction/models', methods=['POST'])
@jwt_required()
def create_model():
    """创建预测模型"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    data = request.get_json()
    
    # 必填字段
    required = ['name', 'model_type', 'algorithm', 'time_scale']
    for field in required:
        if not data.get(field):
            return jsonify({'error': f'缺少必填字段: {field}'}), 400
    
    model = Model(
        name=data['name'],
        description=data.get('description'),
        model_type=data['model_type'],
        algorithm=data['algorithm'],
        station_id=data.get('station_id'),
        station_type=data.get('station_type'),
        time_scale=data['time_scale'],
        parameters=data.get('parameters'),
        features=data.get('features'),
        status='created'
    )
    
    db.session.add(model)
    db.session.commit()
    
    return jsonify({
        'message': '模型创建成功',
        'model': model.to_dict()
    }), 201


@api_bp.route('/prediction/models/<int:model_id>', methods=['GET'])
@jwt_required()
def get_model(model_id):
    """获取模型详情"""
    model = Model.query.get(model_id)
    
    if model is None:
        return jsonify({'error': '模型不存在'}), 404
    
    return jsonify({'model': model.to_dict()}), 200


@api_bp.route('/prediction/models/<int:model_id>/train', methods=['POST'])
@jwt_required()
def train_model(model_id):
    """训练模型"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    model = Model.query.get(model_id)
    
    if model is None:
        return jsonify({'error': '模型不存在'}), 404
    
    if model.status == 'training':
        return jsonify({'error': '模型正在训练中'}), 400
    
    # 更新状态
    model.status = 'training'
    db.session.commit()
    
    # 异步训练任务
    from app.services.prediction import train_model_task
    train_model_task.delay(model_id)
    
    return jsonify({
        'message': '模型训练已启动',
        'model_id': model_id
    }), 200


@api_bp.route('/prediction/predict', methods=['POST'])
@jwt_required()
def run_prediction():
    """执行预测"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    data = request.get_json()
    
    # 必填字段
    station_id = data.get('station_id')
    model_id = data.get('model_id')
    time_scale = data.get('time_scale')
    
    if not station_id:
        return jsonify({'error': '请指定场站ID'}), 400
    
    station = Station.query.get(station_id)
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    # 查找可用模型
    if model_id:
        model = Model.query.get(model_id)
    else:
        # 自动选择最佳模型
        model = Model.query.filter_by(
            station_id=station_id,
            time_scale=time_scale,
            status='trained'
        ).order_by(Model.updated_at.desc()).first()
    
    if model is None:
        return jsonify({'error': '没有可用的预测模型'}), 404
    
    # 执行预测
    from app.services.prediction import run_prediction_task
    result = run_prediction_task.delay(
        station_id=station_id,
        model_id=model.id,
        time_scale=time_scale,
        horizon=data.get('horizon', 24)
    )
    
    return jsonify({
        'message': '预测任务已启动',
        'task_id': result.id,
        'model_id': model.id
    }), 200


@api_bp.route('/prediction/results/<int:station_id>', methods=['GET'])
@jwt_required()
def get_predictions(station_id):
    """获取预测结果"""
    station = Station.query.get(station_id)
    
    if station is None:
        return jsonify({'error': '场站不存在'}), 404
    
    # 过滤参数
    time_scale = request.args.get('time_scale')
    model_id = request.args.get('model_id', type=int)
    start_time = request.args.get('start_time')
    end_time = request.args.get('end_time')
    limit = request.args.get('limit', 100, type=int)
    
    query = Prediction.query.filter_by(station_id=station_id)
    
    if time_scale:
        query = query.filter_by(time_scale=time_scale)
    if model_id:
        query = query.filter_by(model_id=model_id)
    if start_time:
        query = query.filter(Prediction.target_time >= datetime.fromisoformat(start_time))
    if end_time:
        query = query.filter(Prediction.target_time <= datetime.fromisoformat(end_time))
    
    predictions = query.order_by(Prediction.target_time.desc()).limit(limit).all()
    
    return jsonify({
        'station_id': station_id,
        'predictions': [p.to_dict() for p in predictions],
        'count': len(predictions)
    }), 200


@api_bp.route('/prediction/backtest', methods=['POST'])
@jwt_required()
def run_backtest():
    """执行回测"""
    user_id = get_jwt_identity()
    user = User.query.get(user_id)
    
    if user.role not in ['admin', 'operator']:
        return jsonify({'error': '权限不足'}), 403
    
    data = request.get_json()
    
    station_id = data.get('station_id')
    model_id = data.get('model_id')
    start_time = data.get('start_time')
    end_time = data.get('end_time')
    
    if not all([station_id, model_id, start_time, end_time]):
        return jsonify({'error': '请提供完整参数'}), 400
    
    # 异步回测任务
    from app.services.prediction import run_backtest_task
    result = run_backtest_task.delay(
        station_id=station_id,
        model_id=model_id,
        start_time=start_time,
        end_time=end_time
    )
    
    return jsonify({
        'message': '回测任务已启动',
        'task_id': result.id
    }), 200


@api_bp.route('/prediction/evaluate', methods=['POST'])
@jwt_required()
def evaluate_model():
    """评估模型"""
    data = request.get_json()
    
    model_id = data.get('model_id')
    station_id = data.get('station_id')
    start_time = data.get('start_time')
    end_time = data.get('end_time')
    
    if not model_id:
        return jsonify({'error': '请指定模型ID'}), 400
    
    model = Model.query.get(model_id)
    if model is None:
        return jsonify({'error': '模型不存在'}), 404
    
    # 获取预测结果
    query = Prediction.query.filter_by(model_id=model_id)
    
    if station_id:
        query = query.filter_by(station_id=station_id)
    if start_time:
        query = query.filter(Prediction.target_time >= datetime.fromisoformat(start_time))
    if end_time:
        query = query.filter(Prediction.target_time <= datetime.fromisoformat(end_time))
    
    predictions = query.filter(Prediction.status == 'verified').all()
    
    if not predictions:
        return jsonify({'error': '没有已验证的预测数据'}), 404
    
    # 计算评估指标
    import numpy as np
    
    actual = [float(p.actual_power) for p in predictions if p.actual_power is not None]
    predicted = [float(p.predicted_power) for p in predictions if p.actual_power is not None]
    
    actual = np.array(actual)
    predicted = np.array(predicted)
    
    # MAE
    mae = np.mean(np.abs(actual - predicted))
    
    # RMSE
    rmse = np.sqrt(np.mean((actual - predicted) ** 2))
    
    # MAPE
    mape = np.mean(np.abs((actual - predicted) / actual)) * 100
    
    # R²
    ss_res = np.sum((actual - predicted) ** 2)
    ss_tot = np.sum((actual - np.mean(actual)) ** 2)
    r2 = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0
    
    # 相关系数
    correlation = np.corrcoef(actual, predicted)[0, 1]
    
    metrics = {
        'mae': round(float(mae), 4),
        'rmse': round(float(rmse), 4),
        'mape': round(float(mape), 2),
        'r2': round(float(r2), 4),
        'correlation': round(float(correlation), 4),
        'sample_count': len(actual)
    }
    
    return jsonify({
        'model_id': model_id,
        'metrics': metrics,
        'period': {
            'start': start_time,
            'end': end_time
        }
    }), 200


@api_bp.route('/prediction/compare', methods=['POST'])
@jwt_required()
def compare_models():
    """对比模型"""
    data = request.get_json()
    
    model_ids = data.get('model_ids', [])
    station_id = data.get('station_id')
    
    if len(model_ids) < 2:
        return jsonify({'error': '至少需要2个模型进行对比'}), 400
    
    results = []
    
    for model_id in model_ids:
        model = Model.query.get(model_id)
        if model is None:
            continue
        
        results.append({
            'model_id': model.id,
            'name': model.name,
            'algorithm': model.algorithm,
            'time_scale': model.time_scale,
            'metrics': model.metrics
        })
    
    return jsonify({
        'comparison': results,
        'count': len(results)
    }), 200