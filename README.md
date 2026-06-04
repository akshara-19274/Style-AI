# Outfit Recommendation Using Agent-Based Systems

An intelligent web-based outfit recommendation platform that combines **Machine Learning**, **Agent-Based Architecture**, **Virtual Try-On**, **Inventory Validation**, and **Price Comparison** to provide personalized fashion recommendations.

Developed as a Mini Project for the Department of Computer Science and Engineering (AI & ML), Gokaraju Rangaraju Institute of Engineering and Technology (GRIET).

---

## Project Overview

Online fashion shopping often suffers from:

* Incorrect size selection
* Lack of personalization
* High product return rates
* Limited recommendation explainability
* No visualization before purchase

To address these challenges, this project introduces an **Agent-Based Outfit Recommendation System** that uses a **Decision Tree Machine Learning model** for size prediction and a coordinated **5-Agent Architecture** for recommendation processing.

The system provides:

* Personalized outfit recommendations
* ML-based size prediction
* Inventory validation
* Price comparison across platforms
* Explainable recommendations
* Virtual Try-On functionality
* Wishlist and order management

---

## Key Features

### 5-Agent Architecture

The recommendation workflow is divided into specialized agents:

#### Sales Agent

* Collects user profile information
* Collects occasion, budget, and preferences

#### Recommendation Agent

* Filters outfits based on user inputs
* Generates personalized recommendations

#### Inventory Agent

* Verifies availability of the predicted size
* Removes unavailable outfit options

#### Fulfillment Agent

* Retrieves pricing from multiple platforms
* Performs price comparison

#### Post-Purchase Agent

* Handles feedback and ratings
* Supports order and wishlist management

---

## Machine Learning Size Prediction

The system uses a **Decision Tree Classifier** trained on body measurements:

Input Features:

* Gender
* Height
* Weight
* Body Type
* Usual Size

Output:

* Recommended clothing size

### Performance

* Accuracy: ~94%
* Precision: High
* Recall: High
* F1-Score: High

The model was evaluated using cross-validation and confusion matrix analysis.

---

## Virtual Try-On

The platform integrates **IDM-VTON** through Hugging Face to provide:

* AI-based outfit visualization
* Before/After comparison
* Personalized try-on results

Users can upload their photo and preview selected outfits before purchasing.

---

## Technology Stack

### Backend

* Python
* Flask

### Frontend

* HTML
* CSS
* JavaScript
* Jinja2 Templates

### Authentication

* Firebase Authentication

### Database

* SQLite

### Machine Learning

* Scikit-Learn
* Decision Tree Classifier

### Virtual Try-On

* Hugging Face IDM-VTON

---

## System Architecture

The workflow follows an Agent-Based Architecture:

User Input
↓
Sales Agent
↓
Size Prediction Module (Decision Tree)
↓
Recommendation Agent
↓
Inventory Agent
↓
Fulfillment Agent
↓
Post-Purchase Agent
↓
Final Outfit Recommendations

---

## Screenshots

### Login Page

![Login Page](screenshots/login_page.png)

### Registration Page

![Registration Page](screenshots/signup_page.png)

### 5-Agent Pipeline

![Agent Pipeline](screenshots/agent_pipeline.png)

### Assistant Dashboard

![Assistant Dashboard](screenshots/assistant_dashboard.png)

### Outfit Recommendations

![Recommendations](screenshots/recommendations_page.png)

### Outfit Details & Price Comparison

![Outfit Details](screenshots/outfit_card_details.png)

### Virtual Try-On Upload

![Try-On Upload](screenshots/virtual_tryon_upload.png)

### Virtual Try-On Result

![Try-On Result](screenshots/virtual_tryon_result.png)

### Before / After Comparison

![Before After](screenshots/virtual_tryon_comparison.png)

### Wishlist

![Wishlist](screenshots/wishlist_page.png)

### Orders

![Orders](screenshots/orders_page.png)

### ML Size Prediction

![Profile](screenshots/profile_ml_prediction.png)

---

## Setup Instructions

### 1. Clone Repository

```bash
git clone https://github.com/your-username/styleai.git
cd styleai
```

### 2. Create Virtual Environment

```bash
python -m venv env
env\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

```bash
copy .env.example .env
```

Fill in your Firebase and Hugging Face credentials.

### 5. Add Firebase Credentials

Download the Firebase Service Account JSON and save it as:

```text
firebase_credentials.json
```

Use:

```text
firebase_credentials.example.json
```

as a reference.

### 6. Train the Model

```bash
python train_model.py
```

### 7. Run Application

```bash
python app.py
```

Open:

```text
http://localhost:5000
```

---

## Project Structure

```text
styleai/
│
├── agents/
│   ├── sales_agent.py
│   ├── recommendation_agent.py
│   ├── inventory_agent.py
│   ├── fulfillment_agent.py
│   └── post_purchase_agent.py
│
├── data/
├── models/
├── static/
├── templates/
│
├── app.py
├── config.py
├── database.py
├── train_model.py
├── generate_performance_graphs.py
│
├── requirements.txt
├── README.md
├── .env.example
└── firebase_credentials.example.json
```

---

## Future Enhancements

* Real-time e-commerce platform integration
* Collaborative filtering recommendations
* Mobile application support
* Advanced deep learning recommendation models
* Real-time inventory synchronization
* Multi-language support

---

## Authors

* Mamilla John Joni Jessica
* Gali Akshara
* Dundigala Sai Sri

Department of Computer Science and Engineering (AI & ML)

Gokaraju Rangaraju Institute of Engineering and Technology (GRIET)
