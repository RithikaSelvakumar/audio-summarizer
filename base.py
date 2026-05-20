import whisper
import google.generativeai as genai
import os
import sys
import re
from collections import Counter

genai.configure(api_key="AIzaSyDfnKFaGq3zLqAXTlONJ8Bf80bmwUk8s0o")

# Load models once at startup for faster performance
model_gemini = genai.GenerativeModel("gemini-2.5-flash")
whisper_model = None

def get_whisper_model():
    global whisper_model
    if whisper_model is None:
        whisper_model = whisper.load_model("small")  # Good balance: quality + speed, captures filler words
    return whisper_model

def transcribe_audio(input_file):
    model = get_whisper_model()
    result = model.transcribe(input_file, verbose=False)
    transcription = result["text"]
    print(transcription)
    return transcription

def summarize_text(text):
    prompt = f"""
    Summarize the following transcription into a short clear summary (5-6 lines):

    {text}
    """

    response = model_gemini.generate_content(prompt)
    return response.text

def analyze_speech(transcription):
    """Analyze speaking patterns and provide statistics"""
    
    # Basic metrics
    words = transcription.split()
    word_count = len(words)
    sentences = re.split(r'[.!?]+', transcription)
    sentence_count = len([s for s in sentences if s.strip()])
    
    # Filler words
    filler_words = ['um', 'uh', 'like', 'you know', 'basically', 'actually', 'so', 'right', 'okay', 'well']
    filler_count = sum(transcription.lower().count(filler) for filler in filler_words)
    filler_percentage = (filler_count / word_count * 100) if word_count > 0 else 0
    
    # Unique words (vocabulary diversity)
    unique_words = len(set(words))
    vocabulary_diversity = (unique_words / word_count * 100) if word_count > 0 else 0
    
    # Average sentence length
    avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
    
    
    # Get emotional tone using Gemini
    emotion_prompt = f"""Analyze the emotional tone of this text and rate it on a scale.
    Respond ONLY in this exact format (no extra text):
    tone:positive,neutral,or negative
    intensity:0-100
    tone_label:One word description
    
    Text: {transcription}"""
    
    emotion_response = model_gemini.generate_content(emotion_prompt)
    emotion_text = emotion_response.text.strip()
    
    # Parse emotion response
    emotion_data = {
        'tone': 'neutral',
        'intensity': 50,
        'label': 'Neutral'
    }
    
    try:
        for line in emotion_text.split('\n'):
            if line.startswith('tone:'):
                tone = line.replace('tone:', '').strip().lower()
                emotion_data['tone'] = tone
            elif line.startswith('intensity:'):
                intensity = int(line.replace('intensity:', '').strip())
                emotion_data['intensity'] = min(100, max(0, intensity))
            elif line.startswith('tone_label:'):
                emotion_data['label'] = line.replace('tone_label:', '').strip()
    except:
        pass
    
    # Confidence score based on emotional tone
    # Positive tone = higher confidence, Negative tone = lower confidence
    if emotion_data['tone'] == 'positive':
        confidence_score = 70 + (emotion_data['intensity'] * 0.3)  # 70-100
    elif emotion_data['tone'] == 'negative':
        confidence_score = max(20, 50 - (emotion_data['intensity'] * 0.3))  # 20-50
    else:  # neutral
        confidence_score = 50 + (emotion_data['intensity'] * 0.1)  # 50-60
    
    confidence_score = min(100, max(0, confidence_score))
    
    return {
        'word_count': word_count,
        'sentence_count': sentence_count,
        'avg_sentence_length': round(avg_sentence_length, 2),
        'filler_word_count': filler_count,
        'filler_percentage': round(filler_percentage, 2),
        'confidence_score': round(confidence_score, 1),
        'vocabulary_diversity': round(vocabulary_diversity, 2),
        'unique_words': unique_words,
        'emotional_tone': emotion_data['tone'],
        'emotional_intensity': emotion_data['intensity'],
        'emotional_label': emotion_data['label']
    }

def audio_to_summary(input_file):
    print("Transcribing audio...")
    transcription = transcribe_audio(input_file)

    print("\nGenerating summary using Gemini 2.5 Flash...")
    summary = summarize_text(transcription)
    
    print("\nAnalyzing speech patterns...")
    statistics = analyze_speech(transcription)

    print("\n===== FINAL SUMMARY =====")
    print(summary)

    return {
        'transcription': transcription,
        'summary': summary,
        'statistics': statistics
    }

if __name__ == "__main__":
    if len(sys.argv) > 1:
        audio_file = sys.argv[1]
    else:
        audio_file = input("Enter the path to your audio file (mp3, wav, m4a, flac, etc.): ")
    
    if not os.path.exists(audio_file):
        print(f"❌ Error: File '{audio_file}' not found.")
    else:
        audio_to_summary(audio_file)
