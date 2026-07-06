# QuensultingAI Dental Clinic - AI Receptionist Voice Agent

> Built for the QuensultingAI Voice Agent Internship Assignment

## 🏥 Overview

An AI-powered receptionist voice agent for **QuensultingAI Dental Clinic** built using **RetellAI Conversational Flow** with a **FastAPI** backend for automation, Google Sheets integration, and email confirmations.

---

## 🎥 Walkthrough & Demo

### 📹 Loom Video Walkthrough
Click the link below to watch the video demonstration showcasing the conversational design, state machine, custom tool calling, backend validation, and static ngrok domain setup:

👉 **[Watch the Loom Video Walkthrough](https://www.loom.com/share/9c185af28f084cdbb55cd694623934f5)**

### 📊 Successful Integrations Showcase

#### 1. Google Sheets Live Update
The agent logs all successfully booked appointments with the validated caller name, phone number, compulsory email, chosen service, date, time, and status:
![Google Sheets Appointment Logs](assets/google_sheets_screenshot.png)

#### 2. HTML Email Confirmation in the Inbox
Immediately after a booking, the backend triggers and delivers a rich HTML email confirmation (complete with our anti-spam plain-text fallback):
![HTML Email Confirmation Inbox](assets/email_confirmation_screenshot.png)

---

## 📁 Project Structure

```
quensulting-voice-agent/
├── retellai/
│   └── conversational_flow.json    # RetellAI agent configuration source
├── credentials/
│   └── service_account.json        # Google Cloud Service Account JSON (ignored by git)
├── backend/
│   ├── main.py                     # FastAPI application entry point
│   ├── config.py                   # Environment & configuration parser
│   ├── models.py                   # Pydantic data models
│   ├── create_agent.py             # Automator script to register LLM & Agent on Retell
│   ├── services/
│   │   ├── google_sheets.py        # Google Sheets integration (gspread)
│   │   ├── email_service.py        # Email confirmation service (SMTP)
│   │   └── webhook_handler.py      # Webhook processing logic
│   └── routers/
│       ├── retell_webhook.py       # RetellAI webhook & book-appointment endpoints
│       └── health.py               # Health check endpoints
├── requirements.txt                # Python dependencies
├── .env.example                    # Env template
└── README.md                       # Documentation
```

---

## 🔧 Technical Stack

| Component | Technology |
|-----------|-----------|
| **Voice Agent** | RetellAI Conversational Flow (GPT-4o) |
| **Backend** | Python + FastAPI + Uvicorn |
| **Data Storage** | Google Sheets API (gspread) |
| **Email Service** | SMTP (Gmail App Passwords) |
| **Tunneling** | ngrok (for local testing webhook) |

---

## 🚀 Setup & Running Instructions

Follow these step-by-step instructions to get your voice agent backend up and running locally and connected to Retell AI.

### 1. Clone & Install Dependencies
Ensure you have Python 3.8+ installed, then run:
```powershell
# Navigate into the project folder
cd quensulting-voice-agent

# Create and activate virtual environment
python -m venv venv
# On Windows PowerShell:
.\venv\Scripts\Activate.ps1
# On macOS/Linux:
source venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables (`.env`)
Create a `.env` file in the root of the project using the template below:

```env
# RetellAI Credentials
RETELL_API_KEY=your_retell_api_key_here

# Google Sheets Configuration
GOOGLE_SHEETS_CREDENTIALS_FILE=credentials/dental-clinic-2-501407-2fa512ce3318.json
GOOGLE_SHEET_ID=1miKM_PRKZTCUyyAM6qqeuazE6IGhj7u32LVGNBynXlE

# SMTP Email Configuration (Gmail)
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_EMAIL=your_email@gmail.com
SMTP_PASSWORD=xxxx xxxx xxxx xxxx  # Gmail App Password (NOT your regular password)

# Server Configuration
HOST=0.0.0.0
PORT=8000
```

> [!WARNING]
> Keep your `.env` and `credentials/` folder private. They are already excluded in `.gitignore` to prevent version control leakage.

---

### 3. Google Sheets Setup

1. **Create a Google Cloud Project** on [Google Cloud Console](https://console.cloud.google.com).
2. Go to **APIs & Services → Library**, then search and **Enable** both:
   * **Google Sheets API**
   * **Google Drive API**
3. Create a **Service Account** under **APIs & Services → Credentials**.
   * Role: Set as **Editor**.
4. Create and download a **JSON Key** for the Service Account. Place the downloaded JSON file in the `credentials/` directory.
5. Create a **Google Sheet** with the following column headers in Row 1:
   * `Timestamp`, `Caller Name`, `Phone Number`, `Email`, `Service Requested`, `Preferred Date`, `Preferred Time`, `Status`, `Notes`
6. Click **Share** on your Google Sheet and add the service account's client email (e.g., `xxx@xxx.iam.gserviceaccount.com`) as an **Editor**.
7. Copy the **Google Sheet ID** from the sheet URL:
   `https://docs.google.com/spreadsheets/d/[SHEET_ID]/edit` and paste it into your `.env` file.

---

### 4. Run the Local Backend Server
Start the FastAPI server:
```powershell
python -m backend.main
```
The server will boot up locally at `http://localhost:8000`. You can visit:
* Health Check: `http://localhost:8000/health`
* Interactive API Documentation (Swagger): `http://localhost:8000/docs`

---

### 5. Expose Your Server (ngrok Tunneling)
Because Retell AI resides in the cloud, it needs to send requests to your local machine.

1. Download and authenticate ngrok (if not already installed):
   ```powershell
   winget install ngrok.ngrok
   ngrok config add-authtoken YOUR_AUTH_TOKEN
   ```
2. Start the tunnel:
   ```powershell
   ngrok http 8000
   ```
3. Copy the secure forwarding URL (e.g., `https://e218-2409-408c-ad1d-27ed-b52f-815d-9a26-99413.ngrok-free.app`).

---

### 6. Register the Voice Agent on Retell AI
Instead of creating the agent manually, you can use the automated migration script:

```powershell
python backend/create_agent.py
```
* **How it works**: The script reads the `retellai/conversational_flow.json` file, registers the state-based LLM, configures the `book_appointment` custom function pointing dynamically to your ngrok URL, and provisions a new Voice Agent (`retell-Cimo` voice).

---

## 🗣️ Conversation Flow Design

The receptionist (Aria) features a structured node-based branching model:

```
Greeting
  ├── Book Appointment
  │   ├── Collect Name
  │   ├── Collect Phone
  │   ├── Collect Email
  │   ├── Select Service
  │   ├── Select Date/Time
  │   ├── Confirm Booking
  │   │   ├── ✅ Success → Save to Sheets + Send Email
  │   │   └── ❌ Cancel → Return to Menu
  │   └── Anything Else?
  ├── FAQ Router
  │   ├── Clinic Timings
  │   ├── Walk-in Policy
  │   ├── Consultation Fee
  │   ├── Location
  │   ├── Emergency Appointments
  │   ├── Payment Methods
  │   └── Return to Menu
  ├── Transfer to Human
  │   └── Call Transfer
  └── End Call
      └── Goodbye
```

### Key Conversational Features
1. **Warm Greeting**: Builds instant trust and frames the agent's capabilities.
2. **Intent Routing**: Seamlessly jumps from any state (e.g. Booking) to FAQs and returns back.
3. **Robust Input Parsing**: Handles voice dates (e.g., "tenth of July") and formats them correctly.
4. **Graceful Fallbacks**: Includes fallback states for low-confidence transcription inputs.
5. **Real-time Custom Functions**: Safely triggers `book_appointment` on your FastAPI server using Retell's tools engine immediately after user confirmation.

---

## 📊 Automated Integrations

### Google Sheets API
When an appointment is confirmed, details are appended to the sheet:
* Automated timestamping
* Patient contact particulars (Name, Phone, Email)
* Treatment details, date, time, and additional receptionist notes

### SMTP Email Dispatch
Sends an HTML-styled confirmation to the patient's email.
* Highlights clinic address, contact details, and date/time of the appointment.
* Prompts the patient to arrive 10 minutes early.

---

## 📝 Assumptions & Business Logic

1. **Clinic Timings**: Mon-Sat, 9:00 AM – 6:00 PM. Closed on Sundays.
2. **Walk-ins**: Welcome, but appointments are highly prioritized.
3. **Payment Modes**: Cash, UPI, and major Credit/Debit cards.
4. **Lead Time**: Bookings allowed up to 30 days in advance.
5. **Human Transfer**: Handled via standard SIP/Tel redirection to the clinic line.

---

## 📧 Contact

**Submitted by**: Poojit Jagadeesh Nagaloti  
**Email**: poojitnagaloti611@gmail.com  
**Date**: July 2026  
