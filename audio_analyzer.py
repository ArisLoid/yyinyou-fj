import numpy as np
from typing import List, Dict
import traceback

try:
    import librosa
    LIBROSA_AVAILABLE = True
    print("librosa 已成功加载")
except ImportError as e:
    LIBROSA_AVAILABLE = False
    print(f"librosa 加载失败: {e}")


class AudioAnalyzer:
    def __init__(self):
        self.sr = 22050
        self.hop_length = 512

    def analyze_audio(self, audio_path: str) -> Dict:
        print(f"\n{'='*60}")
        print(f"开始分析音频文件: {audio_path}")
        print(f"{'='*60}")
        
        if LIBROSA_AVAILABLE:
            try:
                result = self._analyze_with_librosa(audio_path)
                if result and len(result.get('notes', [])) > 0:
                    print("librosa 分析成功!")
                    return result
            except Exception as e:
                print(f"librosa 分析失败: {e}")
                print(traceback.format_exc())
        
        print("\n尝试使用备用分析方法...")
        return self._analyze_with_backup(audio_path)

    def _analyze_with_librosa(self, audio_path: str) -> Dict:
        print("\n--- 使用 librosa 分析 ---")
        
        try:
            print(f"尝试加载音频: {audio_path}")
            y, sr = librosa.load(audio_path, sr=self.sr)
            print(f"音频加载成功! 采样率: {sr}, 样本数: {len(y)}")
        except Exception as e:
            print(f"音频加载失败: {e}")
            raise
        
        duration = librosa.get_duration(y=y, sr=sr)
        print(f"音频时长: {duration:.2f} 秒")
        
        if len(y) == 0:
            raise ValueError("音频数据为空")
        
        tempo = 120.0
        beat_times = np.array([])
        onset_times = np.array([])
        
        try:
            print("\n尝试检测节拍...")
            tempo, beat_frames = librosa.beat.beat_track(
                y=y, 
                sr=sr, 
                hop_length=self.hop_length,
                units='frames'
            )
            
            if isinstance(tempo, np.ndarray):
                tempo = float(tempo[0]) if len(tempo) > 0 else 120.0
            else:
                tempo = float(tempo)
            print(f"检测到的 BPM: {tempo:.2f}")
            
            beat_times = librosa.frames_to_time(
                beat_frames, 
                sr=sr, 
                hop_length=self.hop_length
            )
            print(f"检测到的节拍数: {len(beat_times)}")
        except Exception as e:
            print(f"节拍检测失败: {e}")
            tempo = 120.0
            beat_times = np.array([])
        
        try:
            print("\n尝试检测 onset...")
            onset_env = librosa.onset.onset_strength(
                y=y, 
                sr=sr, 
                hop_length=self.hop_length
            )
            
            onset_frames = librosa.onset.onset_detect(
                onset_envelope=onset_env,
                sr=sr,
                hop_length=self.hop_length,
                backtrack=True,
                units='frames'
            )
            
            onset_times = librosa.frames_to_time(
                onset_frames, 
                sr=sr, 
                hop_length=self.hop_length
            )
            print(f"检测到的 onset 数: {len(onset_times)}")
        except Exception as e:
            print(f"Onset 检测失败: {e}")
            onset_times = np.array([])
        
        notes = self._generate_notes(onset_times, beat_times, tempo, duration)
        
        if len(notes) == 0:
            print("\n警告: 没有生成任何音符，使用备用策略...")
            notes = self._generate_backup_notes(duration, tempo)
        
        print(f"\n最终生成音符数: {len(notes)}")
        
        return {
            'tempo': tempo,
            'onset_times': onset_times.tolist(),
            'beat_times': beat_times.tolist(),
            'notes': notes,
            'duration': float(duration)
        }

    def _generate_notes(self, onset_times: np.ndarray, beat_times: np.ndarray, 
                        tempo: float, duration: float) -> List[Dict]:
        all_times_list = []
        
        if len(onset_times) > 0:
            all_times_list.extend(onset_times.tolist())
            print(f"添加 onset 时间点: {len(onset_times)} 个")
        
        if len(beat_times) > 0:
            all_times_list.extend(beat_times.tolist())
            print(f"添加 beat 时间点: {len(beat_times)} 个")
        
        if len(all_times_list) == 0:
            return []
        
        all_times = sorted(set(all_times_list))
        print(f"合并后时间点数量: {len(all_times)}")
        
        notes = []
        for i, time in enumerate(all_times):
            if 0 <= time < duration:
                track = self._assign_track(i, tempo)
                notes.append({
                    'time': float(time),
                    'track': track,
                    'note_id': f'note_{i}'
                })
        
        return notes

    def _generate_backup_notes(self, duration: float, tempo: float) -> List[Dict]:
        print(f"\n--- 使用备用音符生成策略 ---")
        print(f"音频时长: {duration:.2f} 秒")
        print(f"使用 BPM: {tempo:.2f}")
        
        notes = []
        
        if tempo <= 0:
            tempo = 120.0
        
        beat_interval = 60.0 / tempo
        print(f"节拍间隔: {beat_interval:.3f} 秒")
        
        num_beats = int(duration / beat_interval) + 1
        print(f"预计生成节拍数: {num_beats}")
        
        for i in range(num_beats):
            time = i * beat_interval
            if 0 <= time < duration:
                track = self._assign_track(i, tempo)
                notes.append({
                    'time': float(time),
                    'track': track,
                    'note_id': f'note_{i}'
                })
        
        print(f"实际生成音符数: {len(notes)}")
        
        if len(notes) == 0:
            print("警告: 备用策略也没有生成音符，使用固定间隔...")
            for i in range(int(duration) * 2):
                time = i * 0.5
                if 0 <= time < duration:
                    notes.append({
                        'time': float(time),
                        'track': i % 2,
                        'note_id': f'note_{i}'
                    })
            print(f"固定间隔生成音符数: {len(notes)}")
        
        return notes

    def _analyze_with_backup(self, audio_path: str) -> Dict:
        print("\n--- 使用完全备用分析方法 ---")
        
        try:
            import wave
            with wave.open(audio_path, 'rb') as wav_file:
                n_channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
                frame_rate = wav_file.getframerate()
                n_frames = wav_file.getnframes()
                
                duration = n_frames / float(frame_rate)
                print(f"WAV 文件信息:")
                print(f"  通道数: {n_channels}")
                print(f"  采样宽度: {sample_width} 字节")
                print(f"  采样率: {frame_rate} Hz")
                print(f"  帧数: {n_frames}")
                print(f"  时长: {duration:.2f} 秒")
        except Exception as e:
            print(f"无法读取 WAV 文件信息: {e}")
            duration = 10.0
        
        tempo = 120.0
        notes = self._generate_backup_notes(duration, tempo)
        
        return {
            'tempo': tempo,
            'onset_times': [],
            'beat_times': [],
            'notes': notes,
            'duration': float(duration)
        }

    def _assign_track(self, index: int, tempo: float) -> int:
        return index % 2
