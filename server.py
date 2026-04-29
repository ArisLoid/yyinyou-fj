import os
import tempfile
import traceback
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from audio_analyzer import AudioAnalyzer

app = Flask(__name__)
CORS(app)

analyzer = AudioAnalyzer()

UPLOAD_FOLDER = tempfile.gettempdir()
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/analyze', methods=['POST'])
def analyze_audio():
    print("\n" + "="*50)
    print("收到音频分析请求")
    
    if 'audio' not in request.files:
        print("错误: 没有音频文件")
        return jsonify({'error': 'No audio file provided', 'details': '请选择一个音频文件'}), 400
    
    audio_file = request.files['audio']
    print(f"文件名: {audio_file.filename}")
    print(f"内容类型: {audio_file.content_type}")
    
    if audio_file.filename == '':
        print("错误: 文件名为空")
        return jsonify({'error': 'No selected file', 'details': '请选择一个有效的音频文件'}), 400
    
    if audio_file:
        filename = audio_file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        try:
            print(f"保存文件到: {filepath}")
            audio_file.save(filepath)
            print(f"文件保存成功, 大小: {os.path.getsize(filepath)} 字节")
            
            print("开始音频分析...")
            result = analyzer.analyze_audio(filepath)
            print("音频分析成功!")
            print(f"生成音符数量: {len(result.get('notes', []))}")
            
            if os.path.exists(filepath):
                os.remove(filepath)
                print(f"临时文件已删除: {filepath}")
            
            print("="*50 + "\n")
            return jsonify(result)
            
        except Exception as e:
            print(f"错误: {str(e)}")
            print(traceback.format_exc())
            
            if os.path.exists(filepath):
                os.remove(filepath)
            
            error_details = str(e)
            
            if 'ffmpeg' in error_details.lower() or 'audioread' in error_details.lower():
                error_msg = "音频解码失败，请确保安装了 ffmpeg。\n\n"
                error_msg += "安装方法:\n"
                error_msg += "- Windows: 下载 ffmpeg 并添加到系统 PATH\n"
                error_msg += "- 或者使用: pip install ffmpeg-python"
            elif ' librosa' in error_details.lower() or 'numba' in error_details.lower():
                error_msg = "音频分析库错误，请检查 librosa 版本兼容性"
            else:
                error_msg = error_details
            
            print("="*50 + "\n")
            return jsonify({
                'error': '音频分析失败', 
                'details': error_msg
            }), 500
    
    return jsonify({'error': 'Invalid request'}), 400

if __name__ == '__main__':
    print("="*50)
    print("FJ 双轨节奏游戏服务器")
    print("="*50)
    print("\n请确保已安装 ffmpeg 用于音频解码:")
    print("- Windows: 从 https://ffmpeg.org/download.html 下载并添加到 PATH")
    print("- 或者使用: pip install ffmpeg-python")
    print("\n" + "="*50)
    print("Starting FJ Rhythm Game Server...")
    print("Open http://localhost:5000 in your browser")
    print("="*50 + "\n")
    app.run(debug=True, host='0.0.0.0', port=5000)
