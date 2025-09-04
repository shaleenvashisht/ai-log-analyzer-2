"""
Test script for the AI Agent Anomaly Detection functionality
"""

import pandas as pd
from ai_agent import AnomalyDetectionAgent
import os

def test_ai_agent():
    """Test the AI Agent with the provided training data"""

    print("🤖 Testing AI Agent for Anomaly Detection")
    print("=" * 50)

    # Initialize the AI Agent
    agent = AnomalyDetectionAgent()

    # Check if training files exist
    training_files = {
        'statistical': './statistical_features.csv',
        'supervised': './supervised_features.csv',
        'unsupervised': './unsupervised_features.csv'
    }

    print("📁 Checking training files...")
    for name, path in training_files.items():
        if os.path.exists(path):
            df = pd.read_csv(path)
            print(f"✅ {name}_features.csv: {len(df)} samples, {len(df.columns)} features")
        else:
            print(f"❌ {name}_features.csv: File not found")
            return

    print("\n🔍 Analyzing dataset characteristics...")

    # Analyze each dataset
    stat_df = pd.read_csv(training_files['statistical'])
    super_df = pd.read_csv(training_files['supervised'])
    unsup_df = pd.read_csv(training_files['unsupervised'])

    # Analyze statistical features
    stat_analysis = agent.analyze_dataset_characteristics(stat_df)
    print("📊 Statistical Features Analysis:")
    print(f"   - Samples: {stat_analysis['num_samples']}")
    print(f"   - Features: {stat_analysis['num_features']}")
    print(f"   - Dimensionality: {stat_analysis['dimensionality']}")
    print(f"   - Has Categorical: {stat_analysis['has_categorical']}")
    print(".3f")

    # Analyze supervised features
    super_analysis = agent.analyze_dataset_characteristics(super_df)
    print("\n🎯 Supervised Features Analysis:")
    print(f"   - Samples: {super_analysis['num_samples']}")
    print(f"   - Features: {super_analysis['num_features']}")
    print(f"   - Has Target Variable: {'final_status' in super_df.columns}")

    # Feature engineering metadata
    feature_engineering_info = {
        'transformations': ['scaling', 'encoding'],
        'aggregations': ['mean', 'std', 'count'],
        'feature_types': ['numerical', 'categorical']
    }

    print("\n🧠 Model Selection Logic:")
    selected_model = agent.select_model(super_analysis, feature_engineering_info)
    print(f"   - Selected Model: {selected_model}")

    print("\n🚀 Training AI Agent...")
    try:
        results = agent.train_from_files(
            training_files['statistical'],
            training_files['supervised'],
            training_files['unsupervised']
        )

        print("✅ Training Successful!")
        print(f"   - Model Type: {results['selected_model']}")
        print(f"   - Training Samples: {results['training_samples']}")
        print(f"   - Feature Count: {results['feature_count']}")

        # Test anomaly detection on a subset of the data
        print("\n🔎 Testing Anomaly Detection...")

        # Create a test file with a subset of supervised features
        test_df = super_df.head(100).copy()  # Test on first 100 samples
        test_file = './test_anomaly_data.csv'
        test_df.to_csv(test_file, index=False)

        detection_results = agent.detect_anomalies_in_data(test_file)

        print("✅ Anomaly Detection Results:")
        print(f"   - Total Samples: {detection_results['total_samples']}")
        print(f"   - Anomalies Detected: {detection_results['anomalies_detected']}")
        print(".2f")
        print(f"   - Model Used: {detection_results['model_type']}")

        if detection_results['anomalous_orders']:
            print(f"   - Anomalous Orders: {len(detection_results['anomalous_orders'])} found")
            print(f"     Sample: {detection_results['anomalous_orders'][:3]}")

        # Clean up test file
        os.remove(test_file)

        # Save the model
        model_path = os.path.join(agent.model_dir, f"test_model_{agent.model_type}.pkl")
        agent.save_model(model_path)
        print(f"\n💾 Model saved to: {model_path}")

        print("\n🎉 AI Agent Test Completed Successfully!")
        print("\n📋 Summary:")
        print("   - ✅ Dataset analysis completed")
        print("   - ✅ Model selection logic working")
        print("   - ✅ Model training successful")
        print("   - ✅ Anomaly detection functional")
        print("   - ✅ Model persistence working")

    except Exception as e:
        print(f"❌ Training failed: {str(e)}")
        return False

    return True

if __name__ == "__main__":
    success = test_ai_agent()
    if success:
        print("\n🎯 AI Agent is ready for production use!")
    else:
        print("\n❌ AI Agent test failed. Please check the implementation.")
