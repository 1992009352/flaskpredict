"""
辅助函数
"""
from datetime import datetime, timedelta
import pandas as pd


def datetime_to_timestamp(dt):
    """datetime转时间戳"""
    return dt.timestamp()


def timestamp_to_datetime(ts):
    """时间戳转datetime"""
    return datetime.fromtimestamp(ts)


def format_datetime(dt, fmt='%Y-%m-%d %H:%M:%S'):
    """格式化datetime"""
    if dt is None:
        return None
    return dt.strftime(fmt)


def parse_datetime(s, fmt='%Y-%m-%d %H:%M:%S'):
    """解析datetime字符串"""
    if s is None:
        return None
    return datetime.strptime(s, fmt)


def get_time_range(period):
    """获取时间范围"""
    now = datetime.utcnow()
    
    if period == '1h':
        start = now - timedelta(hours=1)
    elif period == '6h':
        start = now - timedelta(hours=6)
    elif period == '24h':
        start = now - timedelta(hours=24)
    elif period == '7d':
        start = now - timedelta(days=7)
    elif period == '30d':
        start = now - timedelta(days=30)
    elif period == '90d':
        start = now - timedelta(days=90)
    elif period == '1y':
        start = now - timedelta(days=365)
    else:
        start = now - timedelta(hours=24)
    
    return start, now


def resample_timeseries(df, freq='1h', agg='mean'):
    """重采样时间序列"""
    if df.empty:
        return df
    
    if agg == 'mean':
        return df.resample(freq).mean()
    elif agg == 'sum':
        return df.resample(freq).sum()
    elif agg == 'max':
        return df.resample(freq).max()
    elif agg == 'min':
        return df.resample(freq).min()
    else:
        return df.resample(freq).mean()


def interpolate_missing(df, method='linear'):
    """插值填补缺失值"""
    if df.empty:
        return df
    
    return df.interpolate(method=method)


def calculate_capacity_factor(power, capacity):
    """计算容量因子"""
    if capacity is None or capacity == 0:
        return None
    
    if power is None:
        return None
    
    return (power / capacity) * 100


def calculate_availability(running_time, total_time):
    """计算可用率"""
    if total_time is None or total_time == 0:
        return None
    
    if running_time is None:
        return None
    
    return (running_time / total_time) * 100


def generate_time_series(start, end, freq='1h'):
    """生成时间序列"""
    return pd.date_range(start=start, end=end, freq=freq)


def flatten_dict(d, parent_key='', sep='.'):
    """展平字典"""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)


def safe_divide(a, b, default=0):
    """安全除法"""
    if b is None or b == 0:
        return default
    return a / b


def percent_change(old, new):
    """计算百分比变化"""
    if old is None or old == 0:
        return None
    return ((new - old) / old) * 100