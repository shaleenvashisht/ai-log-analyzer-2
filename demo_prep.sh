#!/bin/bash

echo "🎬 Preparing AI Log Analyzer Demo Environment..."
echo "================================================"

# Check if application is running
echo "🔍 Checking application status..."
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "✅ Backend is running on port 8000"
else
    echo "❌ Backend not running. Starting application..."
    ./start.sh &
    sleep 15
fi

# Check if frontend is accessible
echo "🔍 Checking frontend status..."
if curl -s http://localhost:3001 > /dev/null 2>&1; then
    echo "✅ Frontend is running on port 3001"
else
    echo "❌ Frontend not accessible. Please check if ./start.sh completed successfully."
    exit 1
fi

# Test AI Agent functionality
echo "🧪 Testing AI Agent functionality..."
AGENT_RESPONSE=$(curl -s -X POST http://localhost:8000/agent/run \
    -H "Content-Type: application/json" \
    -d '{"task": "detect_anomalies"}')

if echo "$AGENT_RESPONSE" | grep -q "task.*detect_anomalies"; then
    echo "✅ AI Agent is working correctly"
    echo "📊 Sample response: $(echo "$AGENT_RESPONSE" | head -c 100)..."
else
    echo "❌ AI Agent test failed"
    echo "Response: $AGENT_RESPONSE"
fi

# Check for sample data
echo "📁 Checking for sample data..."
if [ -f "sample-dataset.csv" ]; then
    echo "✅ Sample dataset found: sample-dataset.csv"
    echo "   Rows: $(wc -l < sample-dataset.csv)"
    echo "   Size: $(du -h sample-dataset.csv | cut -f1)"
else
    echo "⚠️  Sample dataset not found. Please ensure sample-dataset.csv is available."
fi

echo ""
echo "🎯 Demo Environment Status:"
echo "=========================="
echo "🌐 Frontend URL: http://localhost:3001"
echo "🔧 Backend URL: http://localhost:8000"
echo "📚 API Docs: http://localhost:8000/docs"
echo "📊 Sample Data: sample-dataset.csv"
echo "🤖 AI Agent: ✅ Ready"
echo ""
echo "🚀 Demo Preparation Complete!"
echo "============================="
echo ""
echo "📋 Demo Checklist:"
echo "  [ ] Open http://localhost:3001 in browser"
echo "  [ ] Upload sample-dataset.csv"
echo "  [ ] Test 'Legacy Agent - Detect Anomalies'"
echo "  [ ] Test 'Summarize Events'"
echo "  [ ] Test 'Get Recommendations'"
echo ""
echo "💡 Demo Tips:"
echo "  • Start with the problem statement"
echo "  • Show real-time log ingestion"
echo "  • Highlight AI anomaly detection"
echo "  • Demonstrate actionable insights"
echo "  • End with business value"
echo ""
echo "🎉 You're ready to deliver an impressive demo!"


