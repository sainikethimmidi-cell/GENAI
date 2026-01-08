import os
import json
from flask import Flask, request, jsonify, render_template
from google import genai
from google.genai import types
import PyPDF2
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

# Settings
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# API Configuration - Note: Keep your keys in environment variables for production
API_KEY = "AIzaSyAllbqU5C04BRsijWQCFKx7p6z5APWMRd0" 
client = genai.Client(api_key=API_KEY)

def extract_text_from_pdf(pdf_path):
    text = ""
    try:
        with open(pdf_path, "rb") as file:
            reader = PyPDF2.PdfReader(file)
            for page in reader.pages:
                extracted = page.extract_text()
                if extracted: text += extracted + "\n"
    except Exception as e:
        print(f"PDF Error: {e}")
    return text

# --- Routes ---

@app.route("/")
def home():
    # Flask looks inside the /templates folder for this file
    return render_template("index.html")

@app.route("/analyze", methods=["POST"])
def analyze():
    try:
        if "resume" not in request.files:
            return jsonify({"error": "No resume file uploaded"}), 400
        
        resume_file = request.files["resume"]
        jd_text = request.form.get("job_description")

        if not jd_text:
            return jsonify({"error": "Job description is missing"}), 400

        # Save and Process PDF
        pdf_path = os.path.join(app.config["UPLOAD_FOLDER"], resume_file.filename)
        resume_file.save(pdf_path)
        resume_text = extract_text_from_pdf(pdf_path)
        
        # Cleanup file after extraction
        if os.path.exists(pdf_path):
            os.remove(pdf_path) 

        if not resume_text.strip():
            return jsonify({"error": "PDF is empty or unreadable"}), 400

        # Gemini AI Analysis
        prompt = f"""
        Analyze this Resume against the Job Description. 
        JD: {jd_text}
        Resume: {resume_text}
        Return JSON with these keys: match_percentage (number), summary, matching_skills, missing_skills, strengths, improvement_suggestions.
        """

        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.2
            )
        )

        return jsonify(json.loads(response.text)), 200

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=8080)