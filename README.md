# AI Mental Health Support System 🛡️😌🦾

An intelligent, 24/7 mental health support platform designed to provide instant, personalized, and confidential assistance through an AI chatbot interface.

## 🚀 Key Features

### For Users
- **AI Chat Support**: Real-time interaction with a Gemini-powered chatbot for emotional support.
- **Mood Tracking**: Interactive logging and visualization of daily emotional states.
- **Care Advice**: Personalized recommendations (relaxation techniques, exercises) based on mood trends.
- **Emergency Help**: Quick access to global helplines and crisis intervention resources.
- **Secure Auth**: Private account management with unique usernames.

### For Professionals & Admins
- **Professional Dashboard**: Detailed patient analytics, mood charts, and behavioral trend reports.
- **Crisis Detection**: Automated "Red Flag" system that detects suicidal intent or high-risk behavior in real-time.
- **Admin Management**: Full control over user accounts, system stats, and audit logs for compliance.
- **Audit Logging**: Secure tracking of data access and administrative actions.

## 🛠️ Technology Stack
- **Backend**: Python 3.x, Flask
- **AI/NLP**: Google Gemini Pro (via `google-genai` SDK)
- **Database**: SQLite (local, encrypted-ready storage)
- **Frontend**: HTML5, Vanilla CSS3 (Glassmorphism design), JavaScript, Chart.js
- **Icons**: Lucide Icons

## ⚙️ Installation & Setup

1. **Clone the project** and navigate to the flask directory:
   ```powershell
   cd flask-app
   ```

2. **Create a virtual environment** (recommended):
   ```powershell
   python -m venv venv
   .\venv\Scripts\activate
   ```

3. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```

4. **Configure Environment**:
   Create a `.env` file in the `flask-app` directory and add your API key:
   ```env
   GEMINI_API_KEY=your_actual_api_key_here
   SECRET_KEY=your_secure_session_key
   ```

5. **Initialize Database**:
   The system automatically initializes `healthcare.db` on the first run.

6. **Start the Server**:
   ```powershell
   python app.py
   ```
   Visit `http://localhost:5000` in your browser.

## 📊 System Architecture
The system follows a modular 3-tier architecture:
- **Presentation Layer**: Responsive web interface with glassmorphism aesthetics.
- **Application Layer**: Flask backend orchestrating AI evaluations and role-based logic.
- **Data Layer**: Secure SQLite database storing encrypted-ready PHI (Protected Health Information).

---
*Developed for research and educational purposes to enhance mental health accessibility.*
