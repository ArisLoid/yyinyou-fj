import librosa
import numpy as np
from typing import List, Dict, Tuple
import traceback


class AudioAnalyzer:
    def __init__(self):
        self.sr = 22050
        self.hop_length = 512

    def analyze_audio(self, audio_path: str) -> Dict:
        try:
            print(f"开始分析音频文件: {audio_path}")
            
            y, sr = librosa.load(audio_path, sr=self.sr)
            print(f"音频加载成功, 采样率: {sr}, 长度: {len(y)} 样本")
            
            duration = librosa.get_duration(y=y, sr=sr)
            print(f"音频时长: {duration:.2f} 秒")
            
            onset_env = librosa.onset.onset_strength(
                y=y, 
                sr=sr, 
                hop_length=self.hop_length
            )
            print(f"Onset 强度计算完成, 长度: {len(onset_env)}")
            
            onset_frames = librosa.onset.onset_detect(
                onset_envelope=onset_env,
                sr=sr,
                hop_length=self.hop_length,
                backtrack=True,
                units='frames'
            )
            print(f"Onset 检测完成, 数量: {len(onset_frames)}")
            
            onset_times = librosa.frames_to_time(
                onset_frames, 
                sr=sr, 
                hop_length=self.hop_length
            )
            print(f"Onset 时间点: {onset_times[:5] if len(onset_times) > 5 else onset_times}...")
            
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
            print(f"节拍检测完成, BPM: {tempo:.2f}")
            
            beat_times = librosa.frames_to_time(
                beat_frames, 
                sr=sr, 
                hop_length=self.hop_length
            )
            print(f"Beat 时间点数量: {len(beat_times)}")
            print(f"Beat 时间点: {beat_times[:5] if len(beat_times) > 5 else beat_times}...")
            
            notes = self._generate_notes(onset_times, beat_times, tempo)
            print(f"生成音符数量: {len(notes)}")
            
            if len(notes) == 0:
                print("警告: 没有生成任何音符，使用备用策略...")
                notes = self._generate_backup_notes(duration, tempo)
                print(f"备用策略生成音符数量: {len(notes)}")
            
            return {
                'tempo': tempo,
                'onset_times': onset_times.tolist(),
                'beat_times': beat_times.tolist(),
                'notes': notes,
                'duration': float(duration)
            }
            
        except Exception as e:
            print(f"音频分析错误: {str(e)}")
            print(traceback.format_exc())
            raise

    def _generate_notes(self, onset_times: np.ndarray, beat_times: np.ndarray, tempo: float) -> List[Dict]:
        all_times_list = []
        
        if len(onset_times) > 0:
            all_times_list.extend(onset_times.tolist())
        
        if len(beat_times) > 0:
            all_times_list.extend(beat_times.tolist())
        
        if len(all_times_list) == 0:
            return []
        
        all_times = np.array(sorted(set(all_times_list)))
        
        notes = []
        for i, time in enumerate(all_times):
            track = self._assign_track(i, tempo)
            notes.append({
                'time': float(time),
                'track': track,
                'note_id': f'note_{i}'
            })
        
        return notes

    def _generate_backup_notes(self, duration: float, tempo: float) -> List[Dict]:
        notes = []
        beat_interval = 60.0 / tempo if tempo > 0 else 0.5
        
        num_beats = int(duration / beat_interval)
        print(f"备用策略: 预计节拍数: {num_beats}, 节拍间隔: {beat_interval:.3f}秒")
        
        for i in range(num_beats):
            time = i * beat_interval
            if time < duration:
                track = self._assign_track(i, tempo)
                notes.append({
                    'time': float(time),
                    'track': track,
                    'note_id': f'note_{i}'
                })
        
        return notes

    def _assign_track(self, index: int, tempo: float) -> int:
        return index % 2
