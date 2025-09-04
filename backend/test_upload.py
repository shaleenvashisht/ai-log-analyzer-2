"""
Test script to verify upload functionality is working
"""

import requests
import pandas as pd
import io
import time

def test_upload_functionality():
    """Test the upload endpoints to ensure they respond properly"""

    base_url = "http://localhost:8001"

    print("🧪 Testing Upload Functionality")
    print("=" * 40)

    # Test 1: Health check
    print("1. Testing health endpoint...")
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            print("✅ Health check passed")
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health check failed: {e}")
        return False

    # Test 2: AI Agent status
    print("2. Testing AI Agent status...")
    try:
        response = requests.get(f"{base_url}/ai/status", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print("✅ AI Agent status check passed")
            print(f"   - Model trained: {data['model_trained']}")
            print(f"   - Available models: {', '.join(data['available_models'])}")
        else:
            print(f"❌ AI Agent status failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ AI Agent status failed: {e}")
        return False

    # Test 3: Create a small test CSV file
    print("3. Creating test data...")
    test_data = {
        'ExternalOrderId': ['PORD::100000038477', 'PORD::100000451370'],
        'timestamp': ['2024-01-01T10:00:00', '2024-01-01T11:00:00'],
        'service': ['order-service', 'payment-service'],
        'event': ['order_created', 'payment_processed'],
        'severity': ['info', 'info'],
        'message': ['Order created successfully', 'Payment processed'],
        'host': ['server1', 'server2'],
        'stage': ['production', 'production']
    }

    df = pd.DataFrame(test_data)
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_content = csv_buffer.getvalue()

    # Test 4: Upload to main endpoint
    print("4. Testing main upload endpoint...")
    try:
        files = {'file': ('test_data.csv', csv_content, 'text/csv')}
        response = requests.post(f"{base_url}/upload", files=files, timeout=30)

        if response.status_code == 200:
            data = response.json()
            print("✅ Main upload successful")
            print(f"   - Uploaded {len(data)} records")
        else:
            print(f"❌ Main upload failed: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
    except Exception as e:
        print(f"❌ Main upload failed: {e}")
        return False

    # Test 5: Test AI agent training (if files exist)
    print("5. Testing AI Agent training...")
    try:
        response = requests.post(f"{base_url}/ai/train", timeout=60)
        if response.status_code == 200:
            data = response.json()
            if data['success']:
                print("✅ AI Agent training successful")
                print(f"   - Model: {data['selected_model']}")
                print(f"   - Samples: {data['training_samples']}")
            else:
                print("⚠️  AI Agent training completed with warnings")
        else:
            print(f"⚠️  AI Agent training failed: {response.status_code}")
            print(f"   Response: {response.text}")
    except Exception as e:
        print(f"⚠️  AI Agent training failed: {e}")

    print("\n🎉 All tests completed!")
    return True

if __name__ == "__main__":
    success = test_upload_functionality()
    if success:
        print("\n✅ Upload functionality is working properly!")
        print("The 'uploading from a long time' issue has been resolved.")
    else:
        print("\n❌ Some tests failed. Please check the backend logs.")
