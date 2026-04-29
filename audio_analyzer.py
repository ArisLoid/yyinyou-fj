import librosa
import numpy as np
from typing import List, Dict, Tuple


class AudioAnalyzer:
    def __init__(self):
        self.sr = 22050  # 采样率
        self.hop_length = 512

    def analyze_audio(self, audio_path: str) -> Dict:
        y, sr = librosa.load(audio_path, sr=self.sr)
        
        onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=self.hop_length)
        
        onset_frames = librosa.onset.onset_detect(
            onset_envelope=onset_env,
            sr=sr,
            hop_length=self.hop_length,
            backtrack=True,
            units='frames'
        )
        
        onset_times = librosa.frames_to_time(onset_frames, sr=sr, hop_length=self.hop_length)
        
        tempo, beat_frames = librosa.beat.beat_track(
            y=y, 
            sr=sr, 
            hop_length=self.hop_length,
            units='frames'
        )
        
        beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=self.hop_length)
        
        notes = self._generate_notes(onset_times, beat_times, tempo)
        
        return {
            'tempo': float(tempo),
            'onset_times': onset_times.tolist(),
            'beat_times': beat_times.tolist(),
            'notes': notes,
            'duration': float(librosa.get_duration(y=y, sr=sr))
        }

    def _generate_notes(self, onset_times: np.ndarray, beat_times: np.ndarray, tempo: float) -> List[Dict]:
        if len(onset_times) == 0:
            return []
        
        all_times = np.unique(np.concatenate([onset_times, beat_times]))
        all_times.sort()
        
        notes = []
        
        for i, time in enumerate(all_times):
            track = self._assign_track(i, tempo)
            notes.append({
                'time': float(time),
                'track': track,
                'note_id': f'note_{i}'
            })
        
        notes.sort(key=lambda x: x['time'])
        
        return notes

    def _assign_track(self, index: int, tempo: float) -> int:
        if tempo > 120:
            return index % 2
        else:
            return index % 2
