import os
from flask import Flask, render_template, request, jsonify, send_file
from werkzeug.utils import secure_filename
from base import audio_to_summary, transcribe_audio, summarize_text
from io import BytesIO
from datetime import datetime

app = Flask(__name__)

# Configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'mp3', 'wav', 'm4a', 'flac', 'ogg', 'wma', 'aac'}

# Store current report data
current_report = {}

# Create uploads folder if it doesn't exist
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def generate_report(filename, transcription, summary, statistics):
    """Generate a formatted text report"""
    report = f"""
================================================================================
                    AUDIO ANALYSIS & TRANSCRIPTION REPORT
================================================================================

Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
File: {filename}

================================================================================
                              TRANSCRIPTION
================================================================================
{transcription}

================================================================================
                                SUMMARY
================================================================================
{summary}

================================================================================
                          SPEECH ANALYTICS
================================================================================

CONFIDENCE & EMOTIONAL ANALYSIS:
  • Confidence Level: {statistics.get('confidence_score', 0)}%
  • Emotional Tone: {statistics.get('emotional_label', 'N/A')} ({statistics.get('emotional_tone', 'unknown')})
  • Emotional Intensity: {statistics.get('emotional_intensity', 0)}%

SPEECH PATTERNS:
  • Total Words: {statistics.get('word_count', 0)}
  • Total Sentences: {statistics.get('sentence_count', 0)}
  • Average Sentence Length: {statistics.get('avg_sentence_length', 0)} words

VOCABULARY ANALYSIS:
  • Unique Words: {statistics.get('unique_words', 0)}
  • Vocabulary Diversity: {statistics.get('vocabulary_diversity', 0)}%

FILLER WORDS ANALYSIS:
  • Filler Word Count: {statistics.get('filler_word_count', 0)}
  • Filler Word Percentage: {statistics.get('filler_percentage', 0)}%

================================================================================
                           END OF REPORT
================================================================================
"""
    return report

@app.route('/download-report', methods=['GET'])
def download_report():
    """Download the current analysis report as a text file"""
    global current_report
    
    if not current_report:
        return jsonify({'error': 'No report available. Please analyze an audio file first.'}), 400
    
    try:
        report_content = generate_report(
            current_report.get('filename', 'unknown'),
            current_report.get('transcription', ''),
            current_report.get('summary', ''),
            current_report.get('statistics', {})
        )
        
        # Create a BytesIO object and write the report
        report_file = BytesIO()
        report_file.write(report_content.encode('utf-8'))
        report_file.seek(0)
        
        # Generate filename with timestamp
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        
        return send_file(
            report_file,
            mimetype='text/plain',
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    global current_report
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(file.filename):
            return jsonify({'error': f'File type not allowed. Supported: {", ".join(ALLOWED_EXTENSIONS)}'}), 400
        
        # Save the file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        # Process the audio
        print(f"Processing {filename}...")
        result = audio_to_summary(filepath)
        
        # Store the report data for downloading
        current_report = {
            'filename': filename,
            'transcription': result['transcription'],
            'summary': result['summary'],
            'statistics': result['statistics']
        }
        
        # Clean up uploaded file
        os.remove(filepath)
        
        return jsonify({
            'success': True,
            'filename': filename,
            'transcription': result['transcription'],
            'summary': result['summary'],
            'statistics': result['statistics']
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)
