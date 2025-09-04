# 🤖 AI Agent for Intelligent Anomaly Detection

A robust AI-powered anomaly detection system with dynamic model selection capabilities. The system intelligently chooses between **Isolation Forest**, **XGBoost**, and **Rigmarole** (custom rule-based model) based on dataset characteristics and feature engineering details.

## 🚀 Features

### 🧠 Intelligent Model Selection
- **Automatic Model Selection**: Analyzes dataset properties to choose the optimal anomaly detection algorithm
- **Feature Engineering Aware**: Considers transformations, aggregations, and feature types
- **Dataset Characteristics Analysis**: Evaluates dimensionality, data types, sparsity, and correlation

### 📊 Supported Models

#### 1. **Isolation Forest** (Unsupervised)
- **Best For**: High-dimensional data, sparse datasets, numerical features
- **Strengths**: Handles outliers well, scales to high dimensions, no assumptions about data distribution
- **Use Case**: When you have mostly numerical data without clear labels

#### 2. **XGBoost** (Supervised/Semi-supervised)
- **Best For**: Mixed data types, labeled datasets, complex patterns
- **Strengths**: Handles categorical features, learns complex relationships, high accuracy
- **Use Case**: When you have target labels or want to leverage supervised learning

#### 3. **Rigmarole** (Rule-based/Custom)
- **Best For**: Small datasets, interpretable results, domain knowledge
- **Strengths**: Human-interpretable rules, works with limited data, statistical thresholds
- **Use Case**: When explainability is crucial or you have limited training data

## 🏗️ Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Dataset       │    │  AI Agent        │    │   Model         │
│   Analysis      │───▶│  Selection       │───▶│   Training      │
│                 │    │  Logic           │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Training      │    │   Model          │    │   Anomaly       │
│   Data Files    │    │   Persistence     │    │   Detection     │
│                 │    │                  │    │                 │
│ • statistical_  │    │ • Joblib dumps   │    │ • Real-time     │
│   features.csv  │    │ • Scalers        │    │   scoring       │
│ • supervised_   │    │ • Encoders       │    │ • Batch         │
│   features.csv  │    │ • Metadata       │    │   processing    │
│ • unsupervised_ │    │                  │    │                 │
│   features.csv  │    └──────────────────┘    └─────────────────┘
└─────────────────┘
```

## 📁 File Structure

```
backend/
├── ai_agent.py              # Core AI Agent implementation
├── main.py                  # FastAPI backend with AI endpoints
├── test_ai_agent.py         # Test script for AI Agent
└── models/                  # Trained model storage directory

frontend/
└── app/page.tsx             # React frontend with AI Agent UI

Training Data:
├── statistical_features.csv # Statistical aggregations
├── supervised_features.csv  # Labeled dataset for supervised learning
└── unsupervised_features.csv # Unlabeled dataset for unsupervised learning
```

## 🚀 Quick Start

### 1. **Prerequisites**
```bash
# Backend dependencies (already installed)
pip install scikit-learn xgboost joblib pandas numpy

# Frontend dependencies (already configured)
npm install
```

### 2. **Training Data Setup**
Ensure the following CSV files are in the project root:
- `statistical_features.csv`
- `supervised_features.csv`
- `unsupervised_features.csv`

### 3. **Start the System**
```bash
# Start backend
cd backend && source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Start frontend (in another terminal)
cd frontend && npm run dev
```

### 4. **Using the AI Agent**

#### **Web Interface**
1. **Navigate** to `http://localhost:3001`
2. **Go to AI Agent Section** in the right sidebar
3. **Click "Train AI Agent"** to train the model
4. **Upload CSV file** for anomaly detection
5. **Click "Detect Anomalies"** to analyze the data

#### **API Endpoints**

##### Train Model
```bash
POST /ai/train
```
Response:
```json
{
  "success": true,
  "message": "Successfully trained isolation_forest model for anomaly detection",
  "model_type": "isolation_forest",
  "training_samples": 500,
  "feature_count": 15,
  "selected_model": "isolation_forest"
}
```

##### Detect Anomalies (File-based)
```bash
POST /ai/detect
Content-Type: application/json

{
  "data_file": "path/to/data.csv"
}
```

##### Detect Anomalies (Upload)
```bash
POST /ai/detect-upload
Content-Type: multipart/form-data

file: data.csv
```

##### Get Agent Status
```bash
GET /ai/status
```

## 🧪 Testing

Run the comprehensive test suite:
```bash
cd backend
python test_ai_agent.py
```

## 📊 Model Selection Criteria

The AI Agent automatically selects the best model based on:

### **Dataset Characteristics**
- **Dimensionality**: High (>50 features) → Isolation Forest
- **Sample Size**: Large (>10K) → XGBoost
- **Data Types**: Mixed categorical/numerical → XGBoost
- **Sparsity**: High sparsity → Isolation Forest
- **Correlation**: High correlation → Rigmarole

### **Feature Engineering**
- **Scaling Applied**: Prefers Isolation Forest
- **Encoding Applied**: Prefers XGBoost
- **Aggregations**: Considers statistical transformations

### **Target Variable**
- **Has Labels**: Prefers XGBoost for supervised learning
- **No Labels**: Prefers unsupervised models (Isolation Forest/Rigmarole)

## 🎯 Use Cases

### **E-commerce Order Processing**
```python
# Detect anomalous orders based on processing times, error rates, service usage
agent.detect_anomalies_in_data('order_processing_data.csv')
```

### **System Performance Monitoring**
```python
# Identify unusual system behavior patterns
agent.detect_anomalies_in_data('system_metrics.csv')
```

### **Financial Transaction Analysis**
```python
# Flag suspicious transaction patterns
agent.detect_anomalies_in_data('transaction_data.csv')
```

## 🔧 Configuration

### **Model Parameters**
```python
# Customize model selection in ai_agent.py
agent = AnomalyDetectionAgent(
    model_dir="./custom_models"  # Custom model storage directory
)
```

### **Feature Engineering Metadata**
```python
# Define your feature engineering pipeline
feature_engineering_info = {
    'transformations': ['scaling', 'encoding', 'pca'],
    'aggregations': ['mean', 'std', 'min', 'max'],
    'feature_types': ['numerical', 'categorical', 'temporal']
}
```

## 📈 Performance Metrics

The system provides comprehensive anomaly detection metrics:

- **Anomaly Percentage**: Ratio of detected anomalies
- **Model Confidence**: Prediction scores for each data point
- **Affected Records**: Specific anomalous data points
- **Processing Time**: Time taken for analysis

## 🔒 Security & Privacy

- **Data Isolation**: Models are trained and stored locally
- **No External APIs**: All processing happens offline
- **Configurable Persistence**: Models can be saved/loaded securely
- **Temporary File Handling**: Automatic cleanup of uploaded files

## 🚨 Troubleshooting

### **Common Issues**

#### Model Training Fails
```bash
# Check training files exist
ls -la *.csv

# Verify file permissions
chmod 644 *.csv

# Check file contents
head -5 statistical_features.csv
```

#### Memory Issues with Large Datasets
```python
# Process in chunks
chunk_size = 1000
for chunk in pd.read_csv('large_file.csv', chunksize=chunk_size):
    results = agent.detect_anomalies_in_data(chunk)
```

#### Model Persistence Issues
```python
# Clear old models
import shutil
shutil.rmtree('./models', ignore_errors=True)

# Retrain models
agent.train_from_files(...)
```

## 📝 API Reference

### **Core Classes**

#### `AnomalyDetectionAgent`
Main class for anomaly detection operations.

**Methods:**
- `analyze_dataset_characteristics(df)`: Analyze dataset properties
- `select_model(dataset_analysis, feature_engineering_info)`: Choose optimal model
- `train_model(model_type, X_train, y_train)`: Train specific model
- `predict_anomalies(X)`: Detect anomalies in new data
- `save_model(filepath)`: Persist trained model
- `load_model(filepath)`: Load saved model

#### `RigmaroleModel`
Custom rule-based anomaly detection model.

**Features:**
- Statistical threshold-based detection
- Categorical feature handling
- Interpretable rules
- Configurable contamination ratio

## 🤝 Contributing

1. **Fork** the repository
2. **Create** a feature branch
3. **Add** your enhancements
4. **Test** thoroughly
5. **Submit** a pull request

## 📄 License

This AI Agent system is part of the AI Log Analyzer project.

## 📞 Support

For issues and questions:
1. Check the troubleshooting section
2. Review the test scripts
3. Examine the API documentation
4. Create an issue with detailed information

---

**🎉 Ready to detect anomalies intelligently!** The AI Agent automatically selects the best model for your data and provides accurate, interpretable anomaly detection results.
