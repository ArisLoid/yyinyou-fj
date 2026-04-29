import os
import tempfile
import traceback
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

print("="*60)
print("FJ 双轨节奏游戏服务器 - 启动中")
print("="*60)

try:
    from audio_analyzer import AudioAnalyzer
    print("音频分析器模块加载成功")
    analyzer = AudioAnalyzer()
except Exception as e:
    print(f"音频分析器模块加载失败: {e}")
    print(traceback.format_exc())
    analyzer = None

app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = tempfile.gettempdir()
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

print(f"\n临时文件目录: {UPLOAD_FOLDER}")
print(f"音频分析器可用: {analyzer is not None}")

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/analyze', methods=['POST'])
def analyze_audio():
    print("\n" + "="*60)
    print("收到新的音频分析请求")
    print("="*60)
    
    if 'audio' not in request.files:
        print("错误: 请求中没有 'audio' 字段")
        return jsonify({
            'error': 'No audio file provided', 
            'details': '请求中没有音频文件，请检查上传表单'
        }), 400
    
    audio_file = request.files['audio']
    print(f"文件名: {audio_file.filename}")
    print(f"内容类型: {audio_file.content_type}")
    
    if audio_file.filename == '':
        print("错误: 文件名为空")
        return jsonify({
            'error': 'No selected file', 
            'details': '文件名为空，请选择一个有效的文件'
        }), 400
    
    filename = audio_file.filename
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    
    try:
        print(f"\n保存文件到: {filepath}")
        audio_file.save(filepath)
        
        file_size = os.path.getsize(filepath)
        print(f"文件保存成功，大小: {file_size} 字节")
        
        if file_size == 0:
            print("错误: 文件大小为 0")
            return jsonify({
                'error': 'Empty file', 
                'details': '文件大小为 0，请选择一个有效的音频文件'
            }), 400
        
        print("\n" + "-"*40)
        print("开始音频分析...")
        print("-"*40)
        
        if analyzer is None:
            print("错误: 音频分析器不可用")
            return jsonify({
                'error': 'Analyzer not available', 
                'details': '音频分析器模块加载失败，请检查服务器日志'
            }), 500
        
        result = analyzer.analyze_audio(filepath)
        
        print("\n" + "-"*40)
        print("分析完成!")
        print(f"BPM: {result.get('tempo', 'N/A')}")
        print(f"时长: {result.get('duration', 'N/A')} 秒")
        print(f"音符数: {len(result.get('notes', []))}")
        print("-"*40)
        
        if os.path.exists(filepath):
            os.remove(filepath)
            print(f"\n临时文件已删除: {filepath}")
        
        print("="*60 + "\n")
        return jsonify(result)
        
    except Exception as e:
        print(f"\n错误: {str(e)}")
        print(traceback.format_exc())
        
        if os.path.exists(filepath):
            os.remove(filepath)
            print(f"临时文件已清理: {filepath}")
        
        print("="*60 + "\n")
        
        return jsonify({
            'error': '音频分析失败', 
            'details': str(e)
        }), 500

if __name__ == '__main__':
    print("\n" + "="*60)
    print("FJ 双轨节奏游戏服务器已启动!")
    print("="*60)
    print("\n请在浏览器中打开: http://localhost:5000")
    print("\n提示:")
    print("  - 支持的音频格式: WAV, MP3, OGG 等")
    print("  - 如果 MP3 无法加载，请尝试安装 ffmpeg")
    print("  - 游戏操作: D 键 (左轨), K 键 (右轨)")
    print("\n" + "="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000, use_reloader=False)
