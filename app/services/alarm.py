"""
告警服务
"""
from datetime import datetime
from loguru import logger
from app import db
from app.models import Alarm, AlarmRule, Station, PowerData, WeatherData, Prediction


class AlarmService:
    """告警服务"""
    
    def check_all_rules(self):
        """检查所有告警规则"""
        rules = AlarmRule.query.filter_by(enabled=True).all()
        
        for rule in rules:
            try:
                self.check_rule(rule)
            except Exception as e:
                logger.error(f"检查规则 {rule.name} 失败: {e}")
    
    def check_rule(self, rule):
        """检查单个规则"""
        # 获取关联场站
        if rule.station_id:
            station_ids = [rule.station_id]
        else:
            stations = Station.query.filter_by(status='active').all()
            station_ids = [s.id for s in stations]
        
        for station_id in station_ids:
            value = self.get_metric_value(rule.metric, station_id)
            
            if value is None:
                continue
            
            if self.evaluate_condition(value, rule.operator, float(rule.threshold)):
                self.create_alarm(rule, station_id, value)
    
    def get_metric_value(self, metric, station_id):
        """获取指标值"""
        # 解析指标
        parts = metric.split('.')
        
        if parts[0] == 'power':
            # 功率相关指标
            latest = PowerData.query.filter_by(
                station_id=station_id
            ).order_by(PowerData.timestamp.desc()).first()
            
            if latest:
                if len(parts) == 1:
                    return float(latest.power) if latest.power else None
                elif parts[1] == 'status':
                    return latest.status
        
        elif parts[0] == 'weather':
            # 气象相关指标
            latest = WeatherData.query.filter_by(
                station_id=station_id
            ).order_by(WeatherData.timestamp.desc()).first()
            
            if latest:
                if parts[1] == 'temperature':
                    return float(latest.temperature) if latest.temperature else None
                elif parts[1] == 'wind_speed':
                    return float(latest.wind_speed) if latest.wind_speed else None
                elif parts[1] == 'irradiance':
                    return float(latest.irradiance) if latest.irradiance else None
        
        elif parts[0] == 'prediction':
            # 预测相关指标
            latest = Prediction.query.filter_by(
                station_id=station_id,
                status='verified'
            ).order_by(Prediction.target_time.desc()).first()
            
            if latest:
                if parts[1] == 'error':
                    return float(latest.error_rel) if latest.error_rel else None
        
        return None
    
    def evaluate_condition(self, value, operator, threshold):
        """评估条件"""
        if operator == '>':
            return value > threshold
        elif operator == '>=':
            return value >= threshold
        elif operator == '<':
            return value < threshold
        elif operator == '<=':
            return value <= threshold
        elif operator == '==':
            return value == threshold
        elif operator == '!=':
            return value != threshold
        return False
    
    def create_alarm(self, rule, station_id, metric_value):
        """创建告警"""
        # 检查是否已有相同告警
        existing = Alarm.query.filter_by(
            rule_id=rule.id,
            station_id=station_id,
            status='active'
        ).first()
        
        if existing:
            return  # 已存在活跃告警
        
        station = Station.query.get(station_id)
        
        alarm = Alarm(
            rule_id=rule.id,
            station_id=station_id,
            alarm_type=rule.alarm_type,
            severity=rule.severity,
            title=f"{station.name} - {rule.name}",
            message=self._generate_message(rule, station, metric_value),
            metric_value=metric_value,
            threshold_value=rule.threshold,
            status='active'
        )
        
        db.session.add(alarm)
        db.session.commit()
        
        logger.warning(f"告警触发: {alarm.title}")
        
        # 发送通知
        if rule.notify_email or rule.notify_sms or rule.notify_webhook:
            self.send_notification(alarm, rule)
        
        return alarm
    
    def _generate_message(self, rule, station, value):
        """生成告警消息"""
        return (
            f"场站: {station.name}\n"
            f"规则: {rule.name}\n"
            f"指标: {rule.metric}\n"
            f"当前值: {value:.2f}\n"
            f"阈值: {float(rule.threshold):.2f}\n"
            f"条件: {rule.metric} {rule.operator} {float(rule.threshold):.2f}"
        )
    
    def send_notification(self, alarm, rule):
        """发送通知"""
        # TODO: 实现邮件、短信、Webhook通知
        logger.info(f"发送告警通知: {alarm.title}")
    
    def acknowledge_alarm(self, alarm_id, user_id):
        """确认告警"""
        alarm = Alarm.query.get(alarm_id)
        
        if alarm is None:
            raise ValueError("告警不存在")
        
        if alarm.status != 'active':
            raise ValueError("告警状态不允许确认")
        
        alarm.acknowledge(user_id)
        db.session.commit()
        
        logger.info(f"告警已确认: {alarm.title}")
        return alarm
    
    def resolve_alarm(self, alarm_id, user_id, note=None):
        """解决告警"""
        alarm = Alarm.query.get(alarm_id)
        
        if alarm is None:
            raise ValueError("告警不存在")
        
        if alarm.status == 'resolved':
            raise ValueError("告警已解决")
        
        alarm.resolve(user_id, note)
        db.session.commit()
        
        logger.info(f"告警已解决: {alarm.title}")
        return alarm
    
    def get_active_alarms(self, station_id=None):
        """获取活跃告警"""
        query = Alarm.query.filter_by(status='active')
        
        if station_id:
            query = query.filter_by(station_id=station_id)
        
        return query.order_by(Alarm.created_at.desc()).all()
    
    def get_alarm_statistics(self, station_id=None, days=7):
        """获取告警统计"""
        from datetime import timedelta
        
        since = datetime.utcnow() - timedelta(days=days)
        
        query = Alarm.query.filter(Alarm.created_at >= since)
        
        if station_id:
            query = query.filter_by(station_id=station_id)
        
        alarms = query.all()
        
        stats = {
            'total': len(alarms),
            'by_severity': {},
            'by_type': {},
            'by_status': {}
        }
        
        for alarm in alarms:
            # 按级别统计
            stats['by_severity'][alarm.severity] = \
                stats['by_severity'].get(alarm.severity, 0) + 1
            
            # 按类型统计
            stats['by_type'][alarm.alarm_type] = \
                stats['by_type'].get(alarm.alarm_type, 0) + 1
            
            # 按状态统计
            stats['by_status'][alarm.status] = \
                stats['by_status'].get(alarm.status, 0) + 1
        
        return stats


# Celery任务
from app import celery


@celery.task
def check_alarm_rules():
    """定时检查告警规则"""
    service = AlarmService()
    service.check_all_rules()