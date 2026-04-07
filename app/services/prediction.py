"""
预测服务
"""
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from loguru import logger
from app import db, celery
from app.models import Station, WeatherData, PowerData, Model, Prediction


class PredictionService:
    """预测服务"""
    
    # 时间尺度配置
    TIME_SCALES = {
        'ultra_short': {'hours': 4, 'resolution': 0.25},  # 15分钟
        'short': {'hours': 72, 'resolution': 1},  # 1小时
        'day_ahead': {'hours': 168, 'resolution': 1},  # 7天
        'medium': {'hours': 672, 'resolution': 24},  # 28天
        'long': {'hours': 8760, 'resolution': 24},  # 365天
    }
    
    def prepare_features(self, station_id, start_time, end_time, features=None):
        """准备特征数据"""
        # 获取气象数据
        weather_data = WeatherData.query.filter(
            WeatherData.station_id == station_id,
            WeatherData.timestamp >= start_time,
            WeatherData.timestamp <= end_time
        ).order_by(WeatherData.timestamp).all()
        
        # 获取功率数据
        power_data = PowerData.query.filter(
            PowerData.station_id == station_id,
            PowerData.timestamp >= start_time,
            PowerData.timestamp <= end_time
        ).order_by(PowerData.timestamp).all()
        
        # 转换为DataFrame
        weather_df = pd.DataFrame([{
            'timestamp': d.timestamp,
            'temperature': float(d.temperature) if d.temperature else None,
            'humidity': float(d.humidity) if d.humidity else None,
            'pressure': float(d.pressure) if d.pressure else None,
            'wind_speed': float(d.wind_speed) if d.wind_speed else None,
            'wind_direction': d.wind_direction,
            'irradiance': float(d.irradiance) if d.irradiance else None,
            'cloud_cover': float(d.cloud_cover) if d.cloud_cover else None
        } for d in weather_data])
        
        power_df = pd.DataFrame([{
            'timestamp': d.timestamp,
            'power': float(d.power) if d.power else None
        } for d in power_data])
        
        # 合并数据
        if weather_df.empty or power_df.empty:
            return None
        
        weather_df['timestamp'] = pd.to_datetime(weather_df['timestamp'])
        power_df['timestamp'] = pd.to_datetime(power_df['timestamp'])
        
        # 时间对齐
        weather_df.set_index('timestamp', inplace=True)
        power_df.set_index('timestamp', inplace=True)
        
        df = weather_df.join(power_df, how='inner')
        
        # 添加时间特征
        df['hour'] = df.index.hour
        df['day_of_week'] = df.index.dayofweek
        df['month'] = df.index.month
        df['day_of_year'] = df.index.dayofyear
        
        # 添加滞后特征
        df['power_lag1'] = df['power'].shift(1)
        df['power_lag2'] = df['power'].shift(2)
        df['power_lag3'] = df['power'].shift(3)
        
        # 添加滚动特征
        df['power_ma_1h'] = df['power'].rolling(window=4, min_periods=1).mean()
        df['power_ma_6h'] = df['power'].rolling(window=24, min_periods=1).mean()
        
        # 删除缺失值
        df.dropna(inplace=True)
        
        # 选择特征
        if features:
            available_features = [f for f in features if f in df.columns]
            return df[['power'] + available_features]
        
        return df
    
    def train_model(self, model_id):
        """训练模型"""
        model = Model.query.get(model_id)
        if model is None:
            raise ValueError("模型不存在")
        
        station = Station.query.get(model.station_id) if model.station_id else None
        
        # 获取训练数据时间范围
        train_end = datetime.utcnow()
        train_start = train_end - timedelta(days=365)  # 默认1年数据
        
        # 准备特征
        df = self.prepare_features(
            model.station_id,
            train_start,
            train_end,
            model.features
        )
        
        if df is None or len(df) < 100:
            raise ValueError("训练数据不足")
        
        # 分割特征和目标
        X = df.drop('power', axis=1).values
        y = df['power'].values
        
        # 训练模型
        trained_model = self._train_by_algorithm(
            model.algorithm,
            X, y,
            model.parameters or {}
        )
        
        # 评估指标
        y_pred = trained_model.predict(X)
        metrics = self._calculate_metrics(y, y_pred)
        
        # 保存模型
        import pickle
        import os
        
        model_dir = 'models'
        os.makedirs(model_dir, exist_ok=True)
        model_path = os.path.join(model_dir, f'model_{model.id}.pkl')
        
        with open(model_path, 'wb') as f:
            pickle.dump(trained_model, f)
        
        # 更新模型记录
        model.model_path = model_path
        model.metrics = metrics
        model.train_start = train_start
        model.train_end = train_end
        model.train_samples = len(df)
        model.status = 'trained'
        model.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        logger.info(f"模型 {model.name} 训练完成, 指标: {metrics}")
        return metrics
    
    def _train_by_algorithm(self, algorithm, X, y, params):
        """根据算法训练模型"""
        if algorithm == 'random_forest':
            from sklearn.ensemble import RandomForestRegressor
            model = RandomForestRegressor(
                n_estimators=params.get('n_estimators', 100),
                max_depth=params.get('max_depth'),
                random_state=42
            )
        elif algorithm == 'xgboost':
            from xgboost import XGBRegressor
            model = XGBRegressor(
                n_estimators=params.get('n_estimators', 100),
                max_depth=params.get('max_depth', 6),
                learning_rate=params.get('learning_rate', 0.1),
                random_state=42
            )
        elif algorithm == 'lightgbm':
            from lightgbm import LGBMRegressor
            model = LGBMRegressor(
                n_estimators=params.get('n_estimators', 100),
                max_depth=params.get('max_depth', 6),
                learning_rate=params.get('learning_rate', 0.1),
                random_state=42
            )
        elif algorithm == 'svr':
            from sklearn.svm import SVR
            model = SVR(
                kernel=params.get('kernel', 'rbf'),
                C=params.get('C', 1.0),
                epsilon=params.get('epsilon', 0.1)
            )
        elif algorithm == 'arima':
            # ARIMA特殊处理
            from statsmodels.tsa.arima.model import ARIMA
            order = params.get('order', (1, 1, 1))
            model = ARIMA(y, order=order)
            return model.fit()
        else:
            raise ValueError(f"不支持的算法: {algorithm}")
        
        model.fit(X, y)
        return model
    
    def _calculate_metrics(self, y_true, y_pred):
        """计算评估指标"""
        mae = np.mean(np.abs(y_true - y_pred))
        rmse = np.sqrt(np.mean((y_true - y_pred) ** 2))
        mape = np.mean(np.abs((y_true - y_pred) / (y_true + 1e-10))) * 100
        
        ss_res = np.sum((y_true - y_pred) ** 2)
        ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
        r2 = 1 - (ss_res / (ss_tot + 1e-10))
        
        return {
            'mae': round(float(mae), 4),
            'rmse': round(float(rmse), 4),
            'mape': round(float(mape), 2),
            'r2': round(float(r2), 4)
        }
    
    def predict(self, station_id, model_id, time_scale, horizon=24):
        """执行预测"""
        model = Model.query.get(model_id)
        if model is None or model.status != 'trained':
            raise ValueError("模型未训练")
        
        station = Station.query.get(station_id)
        if station is None:
            raise ValueError("场站不存在")
        
        # 获取最新数据
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)
        
        df = self.prepare_features(station_id, start_time, end_time)
        if df is None or df.empty:
            raise ValueError("无法获取数据")
        
        # 获取气象预报
        weather_collector = WeatherCollector()
        forecasts = weather_collector.get_forecast(station, horizon)
        
        # 加载模型
        import pickle
        with open(model.model_path, 'rb') as f:
            trained_model = pickle.load(f)
        
        # 执行预测
        predictions = []
        current_power = df['power'].iloc[-1]
        
        for i in range(horizon):
            target_time = end_time + timedelta(hours=i+1)
            
            # 构建特征向量 (简化示例)
            features = self._build_prediction_features(
                df, forecasts, i, current_power
            )
            
            pred_value = trained_model.predict([features])[0]
            
            # 置信区间 (简化计算)
            std = df['power'].std()
            confidence_upper = pred_value + 1.96 * std
            confidence_lower = max(0, pred_value - 1.96 * std)
            
            prediction = Prediction(
                station_id=station_id,
                model_id=model_id,
                target_time=target_time,
                time_scale=time_scale,
                predicted_power=pred_value,
                confidence_upper=confidence_upper,
                confidence_lower=confidence_lower,
                forecast_time=datetime.utcnow(),
                forecast_horizon=i+1,
                status='pending'
            )
            
            db.session.add(prediction)
            predictions.append(prediction)
        
        db.session.commit()
        
        logger.info(f"预测完成: 场站{station_id}, 模型{model_id}, {horizon}小时")
        return predictions
    
    def _build_prediction_features(self, df, forecasts, step, prev_power):
        """构建预测特征向量"""
        # 简化实现，实际需要更复杂的特征工程
        last_row = df.iloc[-1]
        
        features = [
            last_row.get('temperature', 0),
            last_row.get('humidity', 0),
            last_row.get('pressure', 0),
            last_row.get('wind_speed', 0),
            last_row.get('wind_direction', 0),
            last_row.get('irradiance', 0),
            last_row.get('cloud_cover', 0),
            datetime.utcnow().hour,
            datetime.utcnow().weekday(),
            datetime.utcnow().month,
            prev_power,
            df['power'].iloc[-1] if len(df) > 0 else 0,
            df['power'].iloc[-2] if len(df) > 1 else 0,
            df['power'].iloc[-3] if len(df) > 2 else 0,
            df['power'].tail(4).mean(),
            df['power'].tail(24).mean()
        ]
        
        return features


# Celery任务
@celery.task
def train_model_task(model_id):
    """训练模型任务"""
    service = PredictionService()
    try:
        metrics = service.train_model(model_id)
        return {'status': 'success', 'metrics': metrics}
    except Exception as e:
        model = Model.query.get(model_id)
        if model:
            model.status = 'failed'
            db.session.commit()
        logger.error(f"模型训练失败: {e}")
        return {'status': 'failed', 'error': str(e)}


@celery.task
def run_prediction_task(station_id, model_id, time_scale, horizon):
    """执行预测任务"""
    service = PredictionService()
    try:
        predictions = service.predict(station_id, model_id, time_scale, horizon)
        return {
            'status': 'success',
            'count': len(predictions)
        }
    except Exception as e:
        logger.error(f"预测失败: {e}")
        return {'status': 'failed', 'error': str(e)}


@celery.task
def run_backtest_task(station_id, model_id, start_time, end_time):
    """回测任务"""
    # TODO: 实现回测逻辑
    pass


@celery.task
def run_scheduled_predictions():
    """定时执行预测"""
    # 获取所有已训练的模型
    models = Model.query.filter_by(status='trained').all()
    
    for model in models:
        if model.station_id:
            try:
                run_prediction_task.delay(
                    model.station_id,
                    model.id,
                    model.time_scale,
                    24
                )
            except Exception as e:
                logger.error(f"定时预测失败: {e}")