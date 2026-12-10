# 🌍 Aviora Travel — Smart Travel Planner

**Plan Smarter. Travel Better.**

Aviora Travel is a web-based travel planning application designed to make trip organization easier and more convenient. It helps users plan their journeys, estimate travel expenses, and explore attractions at their destinations through one platform.

🔗 **Live Application:** https://smart-ravel-planner-1.onrender.com

💻 **GitHub Repository:** https://github.com/aaronkr-2026-2/smart-ravel-planner

---

## 📌 Project Overview

Planning a trip often requires visiting multiple websites to find destinations, tourist attractions, and budget information.

Aviora Travel aims to simplify this process by bringing essential travel planning tools together in one application.

The project focuses on providing a simple, accessible, and user-friendly experience for independent travelers, students, and budget-conscious tourists.

## ✨ Current Features

- **Trip Planning:** Enter a destination and travel details to generate a travel plan.
- **Budget Estimation:** View estimated travel expenses and budget breakdowns.
- **Attraction Discovery:** Explore tourist attractions and interesting places at your destination.
- **Location Information:** Retrieve location-related information using an external API.
- **Web Interface:** Access the application through a responsive web-based interface.

## 🛠️ Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| FastAPI | Backend API framework |
| HTML | Web page structure |
| CSS | Styling and layout |
| JavaScript | Frontend functionality |
| SQLite | Database |
| Geoapify API | Location-related information |
| Render | Application hosting |
| Pytest | Automated testing |
| GitHub Actions | Continuous Integration (CI) |

## 🏗️ System Architecture

The application follows a simple client-server architecture.

1. **Frontend:** HTML, CSS, and JavaScript provide the user interface.
2. **Backend:** Python and FastAPI handle application logic and API requests.
3. **Database:** SQLite provides data storage.
4. **External API:** Geoapify provides location-related information.
5. **Deployment:** Render hosts the web application.

## 🧪 Testing and Quality Assurance

Automated testing is implemented using Pytest.

Current test coverage includes:

- Backend health endpoint.
- Trip planning API endpoint.

**Continuous Integration:**
- GitHub Actions is configured.
- Automated tests run on pushes and pull requests to the `main` branch.
- Latest workflow status: Successful.

The project currently includes two automated tests, with plans to expand test coverage.

## 📁 Project Structure

```text
smart-ravel-planner/
│
├── backend/
│   ├── main.py
│   └── database.py
│
├── fronted/
│   └── index.html
│
├── tests/
│   └── test_main.py
│
├── .github/
│   └── workflows/
│       └── tests.yml
│
├── requirements.txt
├── render.yaml
├── README.md
├── architecture.md
├── product-vision.md
└── roadmap.md
```

## 🚀 Running Locally

### 1. Clone the repository

```bash
git clone https://github.com/aaronkr-2026-2/smart-ravel-planner.git
```

### 2. Open the project directory

```bash
cd smart-ravel-planner
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Start the backend server

```bash
uvicorn backend.main:app --reload
```

### 5. Open the application

Visit:

```text
http://127.0.0.1:8000
```

## 🔮 Future Development

Planned improvements include:

- AI-powered personalized travel recommendations.
- Real-time flight search integration.
- Hotel search integration.
- Multilingual support: English, Korean, Uzbek, and Russian.
- Improved user interface and user experience.
- Expanded automated testing.

## 📊 Project Status

**Status:** Under Active Development

Aviora Travel is an evolving software project. Core trip-planning functionality is being developed and improved, with additional features planned for future releases.

## 👨‍💻 Developer

**Mustafo Buriev**

Individual Software Project

Responsibilities:
- Project planning and design
- Frontend development
- Backend development
- API integration
- Database management
- Testing and deployment

## 🎯 Project Goal

The long-term goal is to develop Aviora Travel into a smarter and more convenient travel platform that helps people plan trips, discover destinations, and manage travel budgets more efficiently.

---

**Aviora Travel — Plan Smarter. Travel Better.** 🌍
