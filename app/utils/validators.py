"""
验证器
"""
import re


def validate_email(email):
    """验证邮箱格式"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def validate_phone(phone):
    """验证手机号格式"""
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))


def validate_station_code(code):
    """验证场站编码格式"""
    # 字母数字组合，长度4-20
    pattern = r'^[A-Za-z0-9]{4,20}$'
    return bool(re.match(pattern, code))


def validate_latitude(lat):
    """验证纬度"""
    if lat is None:
        return True
    return -90 <= lat <= 90


def validate_longitude(lng):
    """验证经度"""
    if lng is None:
        return True
    return -180 <= lng <= 180


def validate_capacity(capacity):
    """验证装机容量"""
    if capacity is None:
        return False
    return capacity > 0


def validate_power(power):
    """验证功率值"""
    if power is None:
        return True
    return power >= 0


def validate_temperature(temp):
    """验证温度值"""
    if temp is None:
        return True
    return -100 <= temp <= 100


def validate_wind_speed(speed):
    """验证风速值"""
    if speed is None:
        return True
    return 0 <= speed <= 100


def validate_irradiance(irradiance):
    """验证辐照度值"""
    if irradiance is None:
        return True
    return 0 <= irradiance <= 2000


def validate_time_scale(time_scale):
    """验证时间尺度"""
    valid_scales = ['ultra_short', 'short', 'day_ahead', 'medium', 'long']
    return time_scale in valid_scales


def validate_model_type(model_type):
    """验证模型类型"""
    valid_types = ['statistical', 'ml', 'dl', 'ensemble']
    return model_type in valid_types


def validate_algorithm(algorithm):
    """验证算法"""
    valid_algorithms = [
        'arima', 'exponential', 'persistence',  # 统计方法
        'random_forest', 'xgboost', 'lightgbm', 'svr',  # 机器学习
        'lstm', 'gru', 'transformer', 'cnn_lstm',  # 深度学习
        'voting', 'stacking', 'weighted'  # 融合方法
    ]
    return algorithm in valid_algorithms


def validate_severity(severity):
    """验证告警级别"""
    valid_severities = ['critical', 'warning', 'info']
    return severity in valid_severities


def validate_operator(operator):
    """验证比较运算符"""
    valid_operators = ['>', '>=', '<', '<=', '==', '!=']
    return operator in valid_operators


def validate_json(data):
    """验证JSON数据"""
    import json
    try:
        json.dumps(data)
        return True
    except (TypeError, ValueError):
        return False


def sanitize_string(s, max_length=255):
    """清理字符串"""
    if s is None:
        return None
    s = s.strip()
    if len(s) > max_length:
        s = s[:max_length]
    return s