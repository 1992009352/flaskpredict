from flask import Flask, render_template, jsonify, request
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')

# 首页
@app.route('/')
def index():
    return render_template('index.html')

# API 路由示例
@app.route('/api/hello')
def hello():
    return jsonify({'message': 'Hello from Flask!', 'status': 'ok'})

# 健康检查
@app.route('/api/health')
def health():
    return jsonify({'status': 'healthy'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
