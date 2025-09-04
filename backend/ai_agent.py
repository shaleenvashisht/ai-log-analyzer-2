"""
AI Agent for Intelligent Anomaly Detection
Supports dynamic model selection between Isolation Forest, XGBoost, and Rigmarole
"""

import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
import xgboost as xgb
from typing import Dict, List, Any, Optional, Tuple
import joblib
import os
import json
from datetime import datetime


class RigmaroleModel:
    """
    Custom rule-based anomaly detection model (Rigmarole)
    Uses statistical rules and domain knowledge for anomaly detection
    """

    def __init__(self, contamination: float = 0.1):
        self.contamination = contamination
        self.rules = []
        self.thresholds = {}

    def fit(self, X: pd.DataFrame, y: Optional[pd.Series] = None):
        """
        Train the rule-based model using statistical analysis
        """
        # Calculate statistical thresholds for each feature
        for column in X.select_dtypes(include=[np.number]).columns:
            mean = X[column].mean()
            std = X[column].std()
            # Use statistical rules for anomaly detection
            self.thresholds[column] = {
                'mean': mean,
                'std': std,
                'upper_bound': mean + 3 * std,
                'lower_bound': mean - 3 * std,
                'q95': X[column].quantile(0.95),
                'q05': X[column].quantile(0.05)
            }

        # Additional rules for categorical features
        for column in X.select_dtypes(include=['object']).columns:
            if column in X.columns:
                value_counts = X[column].value_counts()
                # Flag rare categories as potential anomalies
                common_categories = value_counts[value_counts > len(X) * 0.01].index
                self.thresholds[column] = {
                    'common_categories': list(common_categories),
                    'rare_threshold': len(X) * 0.01
                }

        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict anomalies using rule-based approach
        """
        anomaly_scores = []

        for _, row in X.iterrows():
            score = 0
            total_checks = 0

            # Check numerical features
            for column, thresholds in self.thresholds.items():
                if column in row.index and isinstance(thresholds, dict):
                    if 'upper_bound' in thresholds:
                        value = row[column]
                        total_checks += 1

                        # Statistical outlier check
                        if value > thresholds['upper_bound'] or value < thresholds['lower_bound']:
                            score += 1

                        # Percentile-based check
                        if value > thresholds['q95'] or value < thresholds['q05']:
                            score += 0.5

            # Check categorical features
            for column, thresholds in self.thresholds.items():
                if column in row.index and 'common_categories' in thresholds:
                    value = row[column]
                    if value not in thresholds['common_categories']:
                        score += 1
                        total_checks += 1

            # Normalize score
            anomaly_score = score / max(total_checks, 1)
            anomaly_scores.append(anomaly_score)

        # Convert to binary predictions (-1 for anomalies, 1 for normal)
        predictions = np.where(np.array(anomaly_scores) > self.contamination, -1, 1)
        return predictions

    def decision_function(self, X: pd.DataFrame) -> np.ndarray:
        """
        Return anomaly scores
        """
        scores = []
        for _, row in X.iterrows():
            score = 0
            total_checks = 0

            for column, thresholds in self.thresholds.items():
                if column in row.index and isinstance(thresholds, dict):
                    if 'upper_bound' in thresholds:
                        value = row[column]
                        total_checks += 1
                        if value > thresholds['upper_bound'] or value < thresholds['lower_bound']:
                            score += 1

            scores.append(score / max(total_checks, 1))

        return np.array(scores)


class AnomalyDetectionAgent:
    """
    AI Agent for intelligent anomaly detection with dynamic model selection
    """

    def __init__(self, model_dir: str = "./models"):
        self.model_dir = model_dir
        self.current_model = None
        self.model_type = None
        self.scaler = StandardScaler()
        self.label_encoders = {}
        self.feature_engineering_metadata = {}

        # Create model directory if it doesn't exist
        os.makedirs(model_dir, exist_ok=True)

    def analyze_dataset_characteristics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze dataset characteristics to inform model selection
        """
        analysis = {
            'num_samples': len(df),
            'num_features': len(df.columns),
            'feature_types': {},
            'dimensionality': 'high' if len(df.columns) > 50 else 'medium' if len(df.columns) > 20 else 'low',
            'has_categorical': False,
            'categorical_features': [],
            'numerical_features': [],
            'missing_values_ratio': df.isnull().sum().sum() / (len(df) * len(df.columns)),
            'sparsity': self._calculate_sparsity(df),
            'feature_correlation': self._calculate_feature_correlation(df),
            'data_distribution': self._analyze_data_distribution(df)
        }

        # Analyze feature types
        for column in df.columns:
            if df[column].dtype == 'object' or df[column].dtype.name == 'category':
                analysis['feature_types'][column] = 'categorical'
                analysis['categorical_features'].append(column)
                analysis['has_categorical'] = True
            else:
                analysis['feature_types'][column] = 'numerical'
                analysis['numerical_features'].append(column)

        return analysis

    def _calculate_sparsity(self, df: pd.DataFrame) -> float:
        """Calculate data sparsity"""
        numerical_df = df.select_dtypes(include=[np.number])
        if numerical_df.empty:
            return 0.0

        # Calculate sparsity based on zeros and near-zero values
        zero_ratio = (numerical_df == 0).sum().sum() / (numerical_df.shape[0] * numerical_df.shape[1])
        near_zero_ratio = (numerical_df.abs() < 1e-6).sum().sum() / (numerical_df.shape[0] * numerical_df.shape[1])

        return (zero_ratio + near_zero_ratio) / 2

    def _calculate_feature_correlation(self, df: pd.DataFrame) -> float:
        """Calculate average feature correlation"""
        numerical_df = df.select_dtypes(include=[np.number])
        if numerical_df.shape[1] < 2:
            return 0.0

        corr_matrix = numerical_df.corr()
        # Remove self-correlations
        np.fill_diagonal(corr_matrix.values, np.nan)
        # Calculate average absolute correlation
        avg_correlation = np.nanmean(np.abs(corr_matrix.values))

        return avg_correlation if not np.isnan(avg_correlation) else 0.0

    def _analyze_data_distribution(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Analyze data distribution characteristics"""
        numerical_df = df.select_dtypes(include=[np.number])

        distribution_info = {
            'skewness': {},
            'kurtosis': {},
            'outlier_ratio': {}
        }

        for column in numerical_df.columns:
            if numerical_df[column].std() > 0:  # Avoid division by zero
                # Calculate skewness
                distribution_info['skewness'][column] = numerical_df[column].skew()

                # Calculate kurtosis
                distribution_info['kurtosis'][column] = numerical_df[column].kurtosis()

                # Calculate outlier ratio using IQR method
                Q1 = numerical_df[column].quantile(0.25)
                Q3 = numerical_df[column].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR

                outlier_ratio = ((numerical_df[column] < lower_bound) |
                               (numerical_df[column] > upper_bound)).sum() / len(numerical_df)
                distribution_info['outlier_ratio'][column] = outlier_ratio

        return distribution_info

    def select_model(self, dataset_analysis: Dict[str, Any],
                    feature_engineering_info: Dict[str, Any]) -> str:
        """
        Select the most appropriate anomaly detection model based on dataset characteristics
        """
        score_isolation = 0
        score_xgboost = 0
        score_rigmarole = 0

        # Factor 1: Dataset dimensionality
        if dataset_analysis['dimensionality'] == 'high':
            score_isolation += 3  # Isolation Forest handles high dimensions well
        elif dataset_analysis['dimensionality'] == 'low':
            score_rigmarole += 2  # Rule-based works well with fewer features

        # Factor 2: Categorical features
        if dataset_analysis['has_categorical']:
            score_xgboost += 2  # XGBoost handles categorical features well
            score_rigmarole += 1  # Rules can handle categorical too
        else:
            score_isolation += 2  # Isolation Forest works well with numerical data

        # Factor 3: Data sparsity
        if dataset_analysis['sparsity'] > 0.5:
            score_isolation += 2  # Isolation Forest handles sparse data well
        elif dataset_analysis['sparsity'] > 0.2:
            score_xgboost += 1

        # Factor 4: Feature correlation
        if dataset_analysis['feature_correlation'] > 0.7:
            score_rigmarole += 2  # Rule-based can handle correlated features
        elif dataset_analysis['feature_correlation'] < 0.3:
            score_isolation += 1

        # Factor 5: Sample size
        if dataset_analysis['num_samples'] > 10000:
            score_xgboost += 2  # XGBoost benefits from large datasets
        elif dataset_analysis['num_samples'] < 1000:
            score_rigmarole += 2  # Rule-based works with small datasets

        # Factor 6: Feature engineering type
        if 'transformations' in feature_engineering_info:
            if 'scaling' in feature_engineering_info['transformations']:
                score_isolation += 1
            if 'encoding' in feature_engineering_info['transformations']:
                score_xgboost += 1

        # Factor 7: Presence of target variable (for supervised learning)
        if 'has_target' in dataset_analysis and dataset_analysis['has_target']:
            score_xgboost += 3  # XGBoost can use supervised learning
        else:
            score_isolation += 1  # Unsupervised models get preference

        # Determine winner
        scores = {
            'isolation_forest': score_isolation,
            'xgboost': score_xgboost,
            'rigmarole': score_rigmarole
        }

        selected_model = max(scores, key=scores.get)

        print(f"Model Selection Scores: {scores}")
        print(f"Selected Model: {selected_model}")

        return selected_model

    def preprocess_data(self, df: pd.DataFrame, is_training: bool = True) -> Tuple[pd.DataFrame, Optional[pd.Series]]:
        """
        Preprocess data for model training/prediction
        """
        df_processed = df.copy()

        # Handle categorical features
        if is_training:
            self.label_encoders = {}

        for column in df_processed.select_dtypes(include=['object']).columns:
            if is_training:
                self.label_encoders[column] = LabelEncoder()
                df_processed[column] = self.label_encoders[column].fit_transform(df_processed[column])
            else:
                # Handle unknown categories during prediction
                if column in self.label_encoders:
                    try:
                        df_processed[column] = self.label_encoders[column].transform(df_processed[column])
                    except ValueError:
                        # Assign unknown categories to a default value
                        df_processed[column] = -1

        # Separate features and target (if exists)
        target_columns = ['final_status', 'anomaly_label', 'is_anomaly']
        target = None

        for col in target_columns:
            if col in df_processed.columns:
                target = df_processed[col]
                df_processed = df_processed.drop(columns=[col])
                break

        # Scale numerical features
        numerical_columns = df_processed.select_dtypes(include=[np.number]).columns

        if is_training and not numerical_columns.empty:
            df_processed[numerical_columns] = self.scaler.fit_transform(df_processed[numerical_columns])
        elif not is_training and not numerical_columns.empty:
            df_processed[numerical_columns] = self.scaler.transform(df_processed[numerical_columns])

        return df_processed, target

    def train_model(self, model_type: str, X_train: pd.DataFrame,
                   y_train: Optional[pd.Series] = None) -> Any:
        """
        Train the selected model
        """
        self.model_type = model_type

        if model_type == 'isolation_forest':
            model = IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            )
            model.fit(X_train)

        elif model_type == 'xgboost':
            if y_train is not None:
                # Supervised learning
                model = xgb.XGBClassifier(
                    objective='binary:logistic',
                    eval_metric='auc',
                    max_depth=6,
                    learning_rate=0.1,
                    n_estimators=100,
                    random_state=42
                )
                model.fit(X_train, y_train)
            else:
                # Use as unsupervised by treating as one-class classification
                model = xgb.XGBClassifier(
                    objective='binary:logistic',
                    eval_metric='auc',
                    max_depth=6,
                    learning_rate=0.1,
                    n_estimators=100,
                    random_state=42
                )
                # Create synthetic labels (most are normal)
                synthetic_labels = np.random.choice([0, 1], size=len(X_train),
                                                  p=[0.9, 0.1])  # 90% normal, 10% anomalous
                model.fit(X_train, synthetic_labels)

        elif model_type == 'rigmarole':
            model = RigmaroleModel(contamination=0.1)
            model.fit(X_train, y_train)

        else:
            raise ValueError(f"Unknown model type: {model_type}")

        self.current_model = model
        return model

    def predict_anomalies(self, X: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict anomalies using the trained model
        """
        if self.current_model is None:
            raise ValueError("Model not trained. Call train_model first.")

        if self.model_type == 'isolation_forest':
            predictions = self.current_model.predict(X)
            scores = self.current_model.decision_function(X)
            # Convert Isolation Forest scores to anomaly scores (lower scores = more anomalous)
            scores = -scores

        elif self.model_type == 'xgboost':
            predictions_proba = self.current_model.predict_proba(X)[:, 1]
            # Convert to binary predictions
            predictions = np.where(predictions_proba > 0.5, -1, 1)  # -1 for anomaly, 1 for normal
            scores = predictions_proba

        elif self.model_type == 'rigmarole':
            predictions = self.current_model.predict(X)
            scores = self.current_model.decision_function(X)

        return predictions, scores

    def save_model(self, filepath: str):
        """Save the trained model"""
        if self.current_model is None:
            raise ValueError("No model to save")

        model_data = {
            'model': self.current_model,
            'model_type': self.model_type,
            'scaler': self.scaler,
            'label_encoders': self.label_encoders,
            'feature_engineering_metadata': self.feature_engineering_metadata,
            'timestamp': datetime.now().isoformat()
        }

        joblib.dump(model_data, filepath)
        print(f"Model saved to {filepath}")

    def load_model(self, filepath: str):
        """Load a trained model"""
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Model file not found: {filepath}")

        model_data = joblib.load(filepath)
        self.current_model = model_data['model']
        self.model_type = model_data['model_type']
        self.scaler = model_data['scaler']
        self.label_encoders = model_data['label_encoders']
        self.feature_engineering_metadata = model_data['feature_engineering_metadata']

        print(f"Model loaded from {filepath}")
        return self.current_model

    def train_from_files(self, statistical_file: str, supervised_file: str,
                        unsupervised_file: str) -> Dict[str, Any]:
        """
        Train model using the provided CSV files
        """
        results = {}

        # Load datasets
        try:
            stat_df = pd.read_csv(statistical_file)
            super_df = pd.read_csv(supervised_file)
            unsup_df = pd.read_csv(unsupervised_file)

            results['statistical_samples'] = len(stat_df)
            results['supervised_samples'] = len(super_df)
            results['unsupervised_samples'] = len(unsup_df)

        except Exception as e:
            raise ValueError(f"Error loading training files: {e}")

        # Analyze datasets
        stat_analysis = self.analyze_dataset_characteristics(stat_df)
        super_analysis = self.analyze_dataset_characteristics(super_df)
        unsup_analysis = self.analyze_dataset_characteristics(unsup_df)

        # Feature engineering metadata
        feature_engineering_info = {
            'transformations': ['scaling', 'encoding'],
            'aggregations': ['mean', 'std', 'count'],
            'feature_types': ['numerical', 'categorical']
        }

        # Select model based on supervised dataset (has target variable)
        selected_model = self.select_model(super_analysis, feature_engineering_info)
        results['selected_model'] = selected_model

        # Prepare data for training
        X_stat, _ = self.preprocess_data(stat_df)
        X_super, y_super = self.preprocess_data(super_df)
        X_unsup, _ = self.preprocess_data(unsup_df)

        # Combine datasets for training
        X_combined = pd.concat([X_stat, X_super, X_unsup], ignore_index=True)

        # Train the selected model
        if selected_model == 'xgboost' and y_super is not None:
            # Use supervised data for XGBoost
            self.train_model(selected_model, X_super, y_super)
        else:
            # Use unsupervised/combined data for other models
            self.train_model(selected_model, X_combined)

        results['training_samples'] = len(X_combined)
        results['feature_count'] = X_combined.shape[1]

        return results

    def detect_anomalies_in_data(self, data_file: str) -> Dict[str, Any]:
        """
        Detect anomalies in new data using the trained model
        """
        if self.current_model is None:
            raise ValueError("No trained model available")

        # Load and preprocess data
        df = pd.read_csv(data_file)
        X, _ = self.preprocess_data(df, is_training=False)

        # Make predictions
        predictions, scores = self.predict_anomalies(X)

        # Create results
        results = {
            'total_samples': len(df),
            'anomalies_detected': (predictions == -1).sum(),
            'anomaly_percentage': (predictions == -1).sum() / len(df) * 100,
            'predictions': predictions.tolist(),
            'scores': scores.tolist(),
            'model_type': self.model_type
        }

        # Add anomaly details
        anomaly_indices = np.where(predictions == -1)[0]
        results['anomaly_indices'] = anomaly_indices.tolist()

        if 'ExternalOrderId' in df.columns:
            anomalous_orders = df.iloc[anomaly_indices]['ExternalOrderId'].tolist()
            results['anomalous_orders'] = anomalous_orders

        return results
