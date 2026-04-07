"""
数据采集服务
"""
import requests
from datetime import datetime, timedelta
from loguru import logger
from app import db
from app.models import Station, WeatherData, PowerData


class WeatherCollector:
    """气象数据采集器"""
    
    def __init__(self):
        self.owm_api_key = 'da8bfe48152e59fbe49e39d001100021'
        self.owm_base_url = 'https://api.openweathermap.org/data/2.5'
    
    def collect_all_stations(self):
        """采集所有场站的气象数据"""
        stations = Station.query.filter_by(status='active').all()
        
        for station in stations:
            try:
                if station.weather_source == 'openweathermap':
                    self.collect_openweathermap(station)
                elif station.weather_source == 'custom' and station.weather_api_url:
                    self.collect_custom_api(station)
                else:
                    logger.warning(f"场站 {station.name} 未配置气象数据源")
            except Exception as e:
                logger.error(f"采集场站 {station.name} 气象数据失败: {e}")
    
    def collect_openweathermap(self, station):
        """从OpenWeatherMap采集数据"""
        if not station.location_lat or not station.location_lng:
            logger.warning(f"场站 {station.name} 未配置经纬度")
            return
        
        # 当前天气
        current_url = f"{self.owm_base_url}/weather"
        params = {
            'lat': float(station.location_lat),
            'lon': float(station.location_lng),
            'appid': self.owm_api_key,
            'units': 'metric',
            'lang': 'zh_cn'
        }
        
        response = requests.get(current_url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        # 解析数据
        weather_data = WeatherData(
            station_id=station.id,
            timestamp=datetime.utcnow(),
            temperature=data.get('main', {}).get('temp'),
            humidity=data.get('main', {}).get('humidity'),
            pressure=data.get('main', {}).get('pressure'),
            wind_speed=data.get('wind', {}).get('speed'),
            wind_direction=data.get('wind', {}).get('deg'),
            visibility=data.get('visibility'),
            cloud_cover=data.get('clouds', {}).get('all'),
            weather_code=data.get('weather', [{}])[0].get('id'),
            weather_desc=data.get('weather', [{}])[0].get('description'),
            source='openweathermap'
        )
        
        db.session.add(weather_data)
        db.session.commit()
        
        logger.info(f"成功采集场站 {station.name} 气象数据")
    
    def collect_custom_api(self, station):
        """从自定义API采集数据"""
        headers = {}
        if station.weather_api_key:
            headers['Authorization'] = f"Bearer {station.weather_api_key}"
        
        response = requests.get(
            station.weather_api_url,
            headers=headers,
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        
        # 根据实际API响应结构调整
        weather_data = WeatherData(
            station_id=station.id,
            timestamp=datetime.utcnow(),
            temperature=data.get('temperature'),
            humidity=data.get('humidity'),
            pressure=data.get('pressure'),
            wind_speed=data.get('wind_speed'),
            wind_direction=data.get('wind_direction'),
            irradiance=data.get('irradiance'),
            source='custom'
        )
        
        db.session.add(weather_data)
        db.session.commit()
        
        logger.info(f"成功采集场站 {station.name} 气象数据(自定义API)")
    
    def get_forecast(self, station, hours=48):
        """获取气象预报数据"""
        if not station.location_lat or not station.location_lng:
            return None
        
        url = f"{self.owm_base_url}/forecast"
        params = {
            'lat': float(station.location_lat),
            'lon': float(station.location_lng),
            'appid': self.owm_api_key,
            'units': 'metric',
            'cnt': hours // 3  # OWM每3小时一个点
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        forecasts = []
        for item in data.get('list', []):
            forecast = {
                'timestamp': datetime.fromtimestamp(item['dt']),
                'temperature': item['main']['temp'],
                'humidity': item['main']['humidity'],
                'pressure': item['main']['pressure'],
                'wind_speed': item['wind']['speed'],
                'wind_direction': item['wind']['deg'],
                'cloud_cover': item['clouds']['all'],
                'weather_desc': item['weather'][0]['description']
            }
            forecasts.append(forecast)
        
        return forecasts


class PowerCollector:
    """功率数据采集器"""
    
    def collect_all_stations(self):
        """采集所有场站的功率数据"""
        stations = Station.query.filter_by(
            status='active',
            scada_enabled=True
        ).all()
        
        for station in stations:
            try:
                if station.scada_protocol == 'modbus':
                    self.collect_modbus(station)
                elif station.scada_protocol == 'opcua':
                    self.collect_opcua(station)
                elif station.scada_protocol == 'mqtt':
                    self.collect_mqtt(station)
                elif station.scada_protocol == 'rest':
                    self.collect_rest(station)
                else:
                    logger.warning(f"场站 {station.name} SCADA协议未配置")
            except Exception as e:
                logger.error(f"采集场站 {station.name} 功率数据失败: {e}")
    
    def collect_modbus(self, station):
        """从Modbus采集数据"""
        # TODO: 实现Modbus采集
        logger.info(f"Modbus采集未实现: {station.name}")
    
    def collect_opcua(self, station):
        """从OPC UA采集数据"""
        # TODO: 实现OPC UA采集
        logger.info(f"OPC UA采集未实现: {station.name}")
    
    def collect_mqtt(self, station):
        """从MQTT采集数据"""
        # TODO: 实现MQTT采集
        logger.info(f"MQTT采集未实现: {station.name}")
    
    def collect_rest(self, station):
        """从REST API采集数据"""
        config = station.scada_config or {}
        url = config.get('url')
        
        if not url:
            logger.warning(f"场站 {station.name} REST API URL未配置")
            return
        
        headers = config.get('headers', {})
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        
        power_data = PowerData(
            station_id=station.id,
            timestamp=datetime.utcnow(),
            power=data.get('power'),
            reactive_power=data.get('reactive_power'),
            voltage=data.get('voltage'),
            current=data.get('current'),
            frequency=data.get('frequency'),
            status=data.get('status', 'running'),
            source='rest',
            raw_data=data
        )
        
        db.session.add(power_data)
        db.session.commit()
        
        logger.info(f"成功采集场站 {station.name} 功率数据(REST)")


# Celery任务
from app import celery


@celery.task
def collect_weather_data():
    """定时采集气象数据"""
    collector = WeatherCollector()
    collector.collect_all_stations()


@celery.task
def collect_power_data():
    """定时采集功率数据"""
    collector = PowerCollector()
    collector.collect_all_stations()