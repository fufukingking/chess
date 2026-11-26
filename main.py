import io
import os
from urllib.parse import quote
from flask import Flask, render_template, request, jsonify
from PIL import Image
from google import genai

app = Flask(__name__)

# Initialisiert den Gemini-Client (liest automatisch GEMINI_API_KEY aus der Umgebung)
client = genai.Client()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    if 'bild' not in request.files:
        return jsonify({'status': 'error', 'message': 'Kein Bild empfangen'}), 400

    file = request.files['bild']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'Leere Datei'}), 400

    try:
        # Bild direkt im Arbeitsspeicher öffnen (muss nicht auf Festplatte gespeichert werden)
        image = Image.open(io.BytesIO(file.read()))

        prompt = (
            "Analysiere dieses Bild eines Schachbretts. "
            "Gib ausschließlich den exakten FEN-String (Forsyth-Edwards Notation) der Stellung zurück. "
            "Kein Markdown, keine Backticks, keine Erklärungen, nur die reine FEN-Zeile. "
            "Falls unklar ist, wer am Zug ist, setze 'w KQkq - 0 1' ans Ende. "
            "Falls kein Schachbrett erkennbar ist, antworte exakt mit: ERROR"
        )

        response = client.models.generate_content(
            model='gemini-3.5-flash',
            contents=[prompt, image]
        )

        fen = response.text.strip()

        if fen == "ERROR" or "/" not in fen:
            return jsonify({
                'status': 'error',
                'message': 'Es konnte kein Schachbrett erkannt werden. Bitte näher herangehen.'
            }), 400

        # Leerzeichen in der FEN werden für Lichess-URLs durch Unterstriche ersetzt
        fen_url_safe = quote(fen.replace(" ", "_"), safe="/_")
        lichess_url = f"https://lichess.org/analysis/{fen_url_safe}"

        return jsonify({
            'status': 'success',
            'fen': fen,
            'lichess_url': lichess_url
        })

    except Exception as e:
        return jsonify({'status': 'error', 'message': f'API-Fehler: {str(e)}'}), 500

if __name__ == '__main__':
    app.run(debug=True)
