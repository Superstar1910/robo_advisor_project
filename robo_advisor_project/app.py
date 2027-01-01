import os
import json
from flask import Flask, render_template, request, jsonify
from financial_engine.core_logic import analyze_plan

app = Flask(__name__)

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "user_data.json")

@app.route('/')
def home():
    """Serves the frontend interface."""
    return render_template('index.html')

@app.route('/api/save_and_analyze', methods=['POST'])
def save_and_analyze():
    """
    Receives user data, runs the financial engine analysis, 
    saves to disk (mock DB), and returns the results.
    """
    user_data = request.get_json(silent=True)
    if not isinstance(user_data, dict):
        return jsonify({"status": "error", "message": "Expected a JSON object."}), 400
    
    # Run the Python Financial Engine
    try:
        analyzed_data = analyze_plan(user_data)
    except (ValueError, TypeError, AttributeError) as exc:
        return jsonify({"status": "error", "message": f"Invalid plan data: {exc}"}), 400
    
    # Save to JSON file (Mock Database persistence)
    with open(DATA_FILE, 'w') as f:
        json.dump(analyzed_data, f, indent=4)
        
    return jsonify({
        "status": "success", 
        "data": analyzed_data,
        "message": "Plan saved and analyzed successfully."
    })

@app.route('/api/load', methods=['GET'])
def load_data():
    """Loads previous session data if available."""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r') as f:
            return jsonify(json.load(f))
    return jsonify({})

if __name__ == '__main__':
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1', port=5000)
