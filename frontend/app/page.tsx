'use client'

import { useState, useEffect, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import axios from 'axios'
import { format } from 'date-fns'
import {
  MessageSquare,
  AlertTriangle,
  FileText,
  Lightbulb,
  Send,
  RefreshCw,
  Activity,
  Clock,
  Server,
  Upload,
  Brain,
  Zap
} from 'lucide-react'

// API base URL
const API_BASE = 'http://localhost:8000'

// Types
interface LogEntry {
  id: number
  timestamp: string
  service: string
  event: string
  severity: string
  message: string
  raw_log: string
  external_order_id?: string
  trace_id?: string
  span_id?: string
  host?: string
  stage?: string
  mdc?: string
}

interface AnalysisResponse {
  analysis: string
}

interface AgentResponse {
  task: string
  result: string
  parameters: any
}

// Types for AI Agent
interface TrainingResponse {
  success: boolean
  message: string
  model_type: string
  training_samples: number
  feature_count: number
  selected_model: string
}

interface AnomalyDetectionResponse {
  filename?: string
  total_samples: number
  anomalies_detected: number
  anomaly_percentage: number
  model_type: string
  anomalous_orders?: string[]
  predictions: number[]
  scores: number[]
}

interface AIAgentStatus {
  model_trained: boolean
  model_type: string | null
  model_directory: string
  available_models: string[]
  training_files_required: string[]
}

// API functions
const api = {
  getLogs: () => axios.get<LogEntry[]>(`${API_BASE}/logs`).then(res => res.data),
  uploadDataset: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return axios.post<LogEntry[]>(`${API_BASE}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }).then(res => res.data)
  },
  analyzeLogs: (query: string) => axios.post<AnalysisResponse>(`${API_BASE}/analyze`, { query }).then(res => res.data),
  runAgent: (task: string) => axios.post<AgentResponse>(`${API_BASE}/agent/run`, { task }).then(res => res.data),

  // AI Agent functions
  trainAIAgent: () => axios.post<TrainingResponse>(`${API_BASE}/ai/train`).then(res => res.data),
  detectAnomalies: (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    return axios.post<AnomalyDetectionResponse>(`${API_BASE}/ai/detect-upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    }).then(res => res.data)
  },
  getAIAgentStatus: () => axios.get<AIAgentStatus>(`${API_BASE}/ai/status`).then(res => res.data),
}

export default function Dashboard() {
  const [searchOrderId, setSearchOrderId] = useState('')
  const [searchedOrderId, setSearchedOrderId] = useState('')
  const [searchResults, setSearchResults] = useState<LogEntry[]>([])
  const [selectedSeverity, setSelectedSeverity] = useState<string>('')
  const [selectedService, setSelectedService] = useState<string>('')
  const [selectedOrderId, setSelectedOrderId] = useState<string>('')
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [aiFile, setAiFile] = useState<File | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const aiFileInputRef = useRef<HTMLInputElement>(null)
  const queryClient = useQueryClient()

  // Queries
  const { data: logs = [], isLoading: logsLoading } = useQuery({
    queryKey: ['logs'],
    queryFn: api.getLogs,
    refetchInterval: 5000, // Refresh every 5 seconds
  })

  // Mutations
  const uploadMutation = useMutation({
    mutationFn: api.uploadDataset,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['logs'] })
      setUploadedFile(null)
      if (fileInputRef.current) {
        fileInputRef.current.value = ''
      }
    },
  })

  // AI Agent queries and mutations
  const { data: aiStatus } = useQuery({
    queryKey: ['ai-status'],
    queryFn: api.getAIAgentStatus,
    refetchInterval: 5000, // Check status every 5 seconds
  })

  const trainMutation = useMutation({
    mutationFn: api.trainAIAgent,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ai-status'] })
    },
  })

  const detectMutation = useMutation({
    mutationFn: api.detectAnomalies,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['ai-status'] })
      setAiFile(null)
      if (aiFileInputRef.current) {
        aiFileInputRef.current.value = ''
      }
    },
  })

  const analyzeMutation = useMutation({
    mutationFn: api.analyzeLogs,
  })

  const agentMutation = useMutation({
    mutationFn: api.runAgent,
  })

  // Filter logs
  const filteredLogs = logs.filter(log => {
    if (selectedSeverity && log.severity !== selectedSeverity) return false
    if (selectedService && log.service !== selectedService) return false
    if (selectedOrderId && log.external_order_id !== selectedOrderId) return false
    return true
  })

  // Group logs by ExternalOrderId and sort within groups by timestamp
  const groupedLogs = filteredLogs.reduce((groups, log) => {
    const orderId = log.external_order_id || 'No Order ID'
    if (!groups[orderId]) {
      groups[orderId] = []
    }
    groups[orderId].push(log)
    return groups
  }, {} as Record<string, typeof filteredLogs>)

  // Sort logs within each group by timestamp (most recent first)
  Object.keys(groupedLogs).forEach(orderId => {
    groupedLogs[orderId].sort((a, b) =>
      new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
    )
  })

  // Sort order IDs (put ones with ExternalOrderId first)
  const sortedOrderIds = Object.keys(groupedLogs).sort((a, b) => {
    if (a === 'No Order ID') return 1
    if (b === 'No Order ID') return -1
    return a.localeCompare(b)
  })

  // Get unique services, severities, and order IDs for filters
  const services = [...new Set(logs.map(log => log.service))]
  const severities = [...new Set(logs.map(log => log.severity))]
  const orderIds = [...new Set(logs.map(log => log.external_order_id).filter(Boolean))]

  const handleFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      setUploadedFile(file)
    }
  }

  const handleUploadDataset = () => {
    if (uploadedFile) {
      uploadMutation.mutate(uploadedFile)
    }
  }

  const handleAiFileUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      setAiFile(file)
    }
  }

  const handleTrainModel = () => {
    trainMutation.mutate()
  }

  const handleDetectAnomalies = () => {
    if (aiFile) {
      detectMutation.mutate(aiFile)
    }
  }

  const handleOrderIdSearch = () => {
    if (searchOrderId.trim()) {
      const results = logs.filter(log => log.external_order_id === searchOrderId.trim())
      setSearchResults(results)
      setSearchedOrderId(searchOrderId.trim())
      setSearchOrderId('')
    }
  }

  const handleAgentRun = (task: string) => {
    agentMutation.mutate(task)
  }

  const getSeverityColor = (severity: string) => {
    switch (severity.toLowerCase()) {
      case 'error': return 'text-red-600 bg-red-100'
      case 'warn': return 'text-yellow-600 bg-yellow-100'
      case 'info': return 'text-blue-600 bg-blue-100'
      case 'debug': return 'text-gray-600 bg-gray-100'
      default: return 'text-gray-600 bg-gray-100'
    }
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center">
              <Activity className="h-8 w-8 text-blue-600 mr-3" />
              <h1 className="text-2xl font-bold text-gray-900">AI Log Analyzer</h1>
            </div>
            <div className="flex items-center space-x-4">
              <button
                onClick={() => queryClient.invalidateQueries({ queryKey: ['logs'] })}
                className="flex items-center px-3 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
              >
                <RefreshCw className="h-4 w-4 mr-2" />
                Refresh
              </button>
            </div>
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Left Column - Log Ingestion & Timeline */}
          <div className="lg:col-span-2 space-y-6">
            
            {/* Upload Data Set */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                <Upload className="h-5 w-5 mr-2" />
                Upload Data Set
              </h2>
              <div className="space-y-4">
                {/* File Upload Section */}
                <div className="border-2 border-dashed border-gray-300 rounded-lg p-6 text-center">
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept=".xlsx,.csv"
                    onChange={handleFileUpload}
                    className="hidden"
                  />
                  <Upload className="h-12 w-12 text-gray-400 mx-auto mb-4" />
                  <p className="text-sm text-gray-600 mb-2">
                    {uploadedFile ? uploadedFile.name : 'Click to select or drag and drop'}
                  </p>
                  <p className="text-xs text-gray-500 mb-4">
                    Supports Excel (.xlsx) and CSV (.csv) files
                  </p>
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200"
                  >
                    Choose File
                  </button>
                </div>
                
                {uploadedFile && (
                  <button
                    onClick={handleUploadDataset}
                    disabled={uploadMutation.isPending}
                    className="w-full px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50"
                  >
                    {uploadMutation.isPending ? 'Uploading...' : 'Upload Data Set'}
                  </button>
                )}
              </div>
            </div>

            {/* Log Timeline */}
            <div className="bg-white rounded-lg shadow p-6">
              <div className="flex justify-between items-center mb-4">
                <h2 className="text-lg font-semibold text-gray-900 flex items-center">
                  <Clock className="h-5 w-5 mr-2" />
                  Log Timeline
                </h2>
                
                {/* Filters */}
                <div className="flex flex-wrap gap-2">
                  <select
                    value={selectedService}
                    onChange={(e) => setSelectedService(e.target.value)}
                    className="px-3 py-1 border border-gray-300 rounded-md text-sm"
                  >
                    <option value="">All Services</option>
                    {services.map(service => (
                      <option key={service} value={service}>{service}</option>
                    ))}
                  </select>
                  <select
                    value={selectedSeverity}
                    onChange={(e) => setSelectedSeverity(e.target.value)}
                    className="px-3 py-1 border border-gray-300 rounded-md text-sm"
                  >
                    <option value="">All Severities</option>
                    {severities.map(severity => (
                      <option key={severity} value={severity}>{severity}</option>
                    ))}
                  </select>
                  <select
                    value={selectedOrderId}
                    onChange={(e) => setSelectedOrderId(e.target.value)}
                    className="px-3 py-1 border border-gray-300 rounded-md text-sm"
                  >
                    <option value="">All Orders</option>
                    {orderIds.map(orderId => (
                      <option key={orderId} value={orderId}>{orderId}</option>
                    ))}
                  </select>
                </div>
              </div>

              {logsLoading ? (
                <div className="text-center py-8">
                  <RefreshCw className="h-8 w-8 text-gray-400 mx-auto animate-spin" />
                  <p className="mt-2 text-gray-500">Loading logs...</p>
                </div>
              ) : filteredLogs.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  No logs found. Ingest some logs to get started.
                </div>
              ) : (
                <div className="space-y-6 max-h-96 overflow-y-auto">
                  {sortedOrderIds.map((orderId) => (
                    <div key={orderId} className="space-y-3">
                      {/* Order Header */}
                      <div className="flex items-center space-x-2">
                        <h3 className="text-lg font-semibold text-gray-900">
                          {orderId === 'No Order ID' ? 'Logs without Order ID' : `Order: ${orderId}`}
                        </h3>
                        <span className="text-sm text-gray-500 bg-gray-100 px-2 py-1 rounded">
                          {groupedLogs[orderId].length} log{groupedLogs[orderId].length !== 1 ? 's' : ''}
                        </span>
                      </div>

                      {/* Logs for this order */}
                      <div className="space-y-3 pl-4 border-l-2 border-blue-200">
                        {groupedLogs[orderId].map((log) => (
                          <div key={log.id} className="border border-gray-200 rounded-lg p-4 bg-white overflow-hidden">
                            <div className="flex items-start justify-between mb-3">
                              <div className="flex-1">
                                <div className="flex items-center space-x-2 mb-2">
                                  <span className={`px-2 py-1 text-xs font-medium rounded-full ${getSeverityColor(log.severity)}`}>
                                    {log.severity}
                                  </span>
                                  <span className="text-sm text-gray-500">{log.event}</span>
                                </div>
                              </div>
                              <span className="text-xs text-gray-500">
                                {format(new Date(log.timestamp), 'MMM dd, yyyy HH:mm:ss')}
                              </span>
                            </div>

                            {/* All CSV Columns */}
                            <div className="grid grid-cols-2 md:grid-cols-3 gap-2 text-xs break-words">
                              {log.service && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Service:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.service}>{log.service}</span>
                                </div>
                              )}
                              {log.host && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Host:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.host}>{log.host}</span>
                                </div>
                              )}
                              {log.stage && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Stage:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.stage}>{log.stage}</span>
                                </div>
                              )}
                              {log.trace_id && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Trace ID:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.trace_id}>{log.trace_id}</span>
                                </div>
                              )}
                              {log.span_id && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Span ID:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.span_id}>{log.span_id}</span>
                                </div>
                              )}
                            </div>

                            {/* Message */}
                            <div className="mt-3">
                              <details className="text-xs">
                                <summary className="text-gray-600 font-medium cursor-pointer hover:text-gray-800 bg-gray-50 px-3 py-2 rounded">
                                  Message
                                </summary>
                                <div className="mt-2 bg-gray-50 px-3 py-2 rounded text-sm text-gray-700 max-w-full overflow-hidden">
                                  <div className="whitespace-pre-wrap break-words overflow-wrap-anywhere">{log.message}</div>
                                </div>
                              </details>
                            </div>

                            {/* MDC (if available) */}
                            {log.mdc && (
                              <div className="mt-2">
                                <details className="text-xs">
                                  <summary className="text-gray-600 font-medium cursor-pointer hover:text-gray-800 bg-gray-50 px-3 py-2 rounded">
                                    MDC Details
                                  </summary>
                                  <div className="mt-2 bg-gray-50 px-3 py-2 rounded text-xs text-gray-700 max-w-full overflow-hidden">
                                    <div className="whitespace-pre-wrap break-words overflow-wrap-anywhere">{log.mdc}</div>
                                  </div>
                                </details>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Right Column - Order Search & Agents */}
          <div className="space-y-6">

            {/* Search Order ID */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                <MessageSquare className="h-5 w-5 mr-2" />
                Search Order ID
              </h2>
              <div className="space-y-4">
                <div className="space-y-2">
                  <input
                    type="text"
                    value={searchOrderId}
                    onChange={(e) => setSearchOrderId(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleOrderIdSearch()}
                    placeholder="Enter ExternalOrderId (e.g., PORD::100000450640)"
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                                      <div className="flex space-x-2">
                      <button
                        onClick={handleOrderIdSearch}
                        className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 flex items-center justify-center"
                      >
                        <Send className="h-4 w-4 mr-2" />
                        Search Order
                      </button>
                      {searchedOrderId && (
                        <button
                          onClick={() => {
                            setSearchResults([])
                            setSearchedOrderId('')
                          }}
                          className="px-4 py-2 bg-gray-500 text-white rounded-md hover:bg-gray-600 flex items-center justify-center"
                        >
                          Clear
                        </button>
                      )}
                    </div>
                </div>

                {/* Search Results */}
                {searchedOrderId && (
                  <div className="space-y-4">
                    <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
                      <h3 className="font-medium text-blue-900 mb-2">
                        Order Details: {searchedOrderId}
                      </h3>
                      {searchResults.length > 0 ? (
                        <p className="text-blue-800 text-sm">
                          Found {searchResults.length} log{searchResults.length !== 1 ? 's' : ''} for this order
                        </p>
                      ) : (
                        <p className="text-blue-800 text-sm">
                          No logs found for this order ID
                        </p>
                      )}
                    </div>

                    {/* Display search results in the same format as Log Timelines */}
                    {searchResults.length > 0 && (
                      <div className="space-y-3 max-h-96 overflow-y-auto">
                        {searchResults
                          .sort((a, b) => new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime())
                          .map((log) => (
                            <div key={log.id} className="border border-gray-200 rounded-lg p-4 bg-white overflow-hidden">
                              <div className="flex items-start justify-between mb-3">
                                <div className="flex-1">
                                  <div className="flex items-center space-x-2 mb-2">
                                    <span className={`px-2 py-1 text-xs font-medium rounded-full ${getSeverityColor(log.severity)}`}>
                                      {log.severity}
                                    </span>
                                    <span className="text-sm text-gray-500">{log.event}</span>
                                  </div>
                                </div>
                                <span className="text-xs text-gray-500">
                                  {format(new Date(log.timestamp), 'MMM dd, yyyy HH:mm:ss')}
                                </span>
                              </div>

                              {/* All CSV Columns */}
                              <div className="grid grid-cols-2 md:grid-cols-3 gap-2 text-xs break-words">
                                                              {log.service && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Service:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.service}>{log.service}</span>
                                </div>
                              )}
                              {log.host && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Host:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.host}>{log.host}</span>
                                </div>
                              )}
                              {log.stage && (
                                <div className="bg-gray-50 px-2 py-1 rounded">
                                  <span className="text-gray-600 font-medium">Stage:</span>
                                  <span className="ml-1 text-gray-900 truncate" title={log.stage}>{log.stage}</span>
                                </div>
                              )}
                                {log.trace_id && (
                                  <div className="bg-gray-50 px-2 py-1 rounded">
                                    <span className="text-gray-600 font-medium">Trace ID:</span>
                                    <span className="ml-1 text-gray-900 truncate" title={log.trace_id}>{log.trace_id}</span>
                                  </div>
                                )}
                                {log.span_id && (
                                  <div className="bg-gray-50 px-2 py-1 rounded">
                                    <span className="text-gray-600 font-medium">Span ID:</span>
                                    <span className="ml-1 text-gray-900 truncate" title={log.span_id}>{log.span_id}</span>
                                  </div>
                                )}
                              </div>

                                                          {/* Message */}
                            <div className="mt-3">
                              <details className="text-xs">
                                <summary className="text-gray-600 font-medium cursor-pointer hover:text-gray-800 bg-gray-50 px-3 py-2 rounded">
                                  Message
                                </summary>
                                <div className="mt-2 bg-gray-50 px-3 py-2 rounded text-sm text-gray-700 max-w-full overflow-hidden">
                                  <div className="whitespace-pre-wrap break-words overflow-wrap-anywhere">{log.message}</div>
                                </div>
                              </details>
                            </div>

                            {/* MDC (if available) */}
                            {log.mdc && (
                              <div className="mt-2">
                                <details className="text-xs">
                                  <summary className="text-gray-600 font-medium cursor-pointer hover:text-gray-800 bg-gray-50 px-3 py-2 rounded">
                                    MDC Details
                                  </summary>
                                  <div className="mt-2 bg-gray-50 px-3 py-2 rounded text-xs text-gray-700 max-w-full overflow-hidden">
                                    <div className="whitespace-pre-wrap break-words overflow-wrap-anywhere">{log.mdc}</div>
                                  </div>
                                </details>
                              </div>
                            )}
                            </div>
                          ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>

            {/* AI Agent - Anomaly Detection */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                <Brain className="h-5 w-5 mr-2" />
                AI Agent - Anomaly Detection
              </h2>
              <div className="space-y-4">
                {/* AI Agent Status */}
                <div className="bg-gray-50 rounded-lg p-4">
                  <h3 className="font-medium text-gray-900 mb-2">Agent Status</h3>
                  <div className="space-y-1 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-600">Model Trained:</span>
                      <span className={`font-medium ${aiStatus?.model_trained ? 'text-green-600' : 'text-red-600'}`}>
                        {aiStatus?.model_trained ? '✅ Yes' : '❌ No'}
                      </span>
                    </div>
                    {aiStatus?.model_trained && (
                      <>
                        <div className="flex justify-between">
                          <span className="text-gray-600">Model Type:</span>
                          <span className="font-medium text-blue-600">{aiStatus.model_type}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-gray-600">Available Models:</span>
                          <span className="font-medium text-gray-800">
                            {aiStatus.available_models.join(', ')}
                          </span>
                        </div>
                      </>
                    )}
                  </div>
                </div>

                {/* Train Model Section */}
                <div className="space-y-2">
                  <button
                    onClick={handleTrainModel}
                    disabled={trainMutation.isPending}
                    className="w-full px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 disabled:opacity-50 flex items-center justify-center"
                  >
                    {trainMutation.isPending ? (
                      <>
                        <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                        Training Model...
                      </>
                    ) : (
                      <>
                        <Brain className="h-4 w-4 mr-2" />
                        Train AI Agent
                      </>
                    )}
                  </button>

                  {trainMutation.data && (
                    <div className="bg-green-50 border border-green-200 rounded-md p-3">
                      <h4 className="font-medium text-green-900 mb-1">Training Successful!</h4>
                      <div className="text-sm text-green-800 space-y-1">
                        <div>Model: <span className="font-medium">{trainMutation.data.selected_model}</span></div>
                        <div>Samples: <span className="font-medium">{trainMutation.data.training_samples}</span></div>
                        <div>Features: <span className="font-medium">{trainMutation.data.feature_count}</span></div>
                      </div>
                    </div>
                  )}

                  {trainMutation.error && (
                    <div className="bg-red-50 border border-red-200 rounded-md p-3">
                      <h4 className="font-medium text-red-900 mb-1">Training Failed</h4>
                      <p className="text-sm text-red-800">{(trainMutation.error as any)?.response?.data?.detail || 'Unknown error'}</p>
                    </div>
                  )}
                </div>

                {/* Detect Anomalies Section */}
                {aiStatus?.model_trained && (
                  <div className="space-y-2">
                    <div className="border-2 border-dashed border-gray-300 rounded-lg p-4 text-center">
                      <input
                        ref={aiFileInputRef}
                        type="file"
                        accept=".csv"
                        onChange={handleAiFileUpload}
                        className="hidden"
                      />
                      <Zap className="h-8 w-8 text-gray-400 mx-auto mb-2" />
                      <p className="text-sm text-gray-600 mb-2">
                        {aiFile ? aiFile.name : 'Select CSV file for anomaly detection'}
                      </p>
                      <button
                        onClick={() => aiFileInputRef.current?.click()}
                        className="px-4 py-2 bg-gray-100 text-gray-700 rounded-md hover:bg-gray-200"
                      >
                        Choose File
                      </button>
                    </div>

                    {aiFile && (
                      <button
                        onClick={handleDetectAnomalies}
                        disabled={detectMutation.isPending}
                        className="w-full px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 disabled:opacity-50 flex items-center justify-center"
                      >
                        {detectMutation.isPending ? (
                          <>
                            <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                            Detecting Anomalies...
                          </>
                        ) : (
                          <>
                            <Zap className="h-4 w-4 mr-2" />
                            Detect Anomalies
                          </>
                        )}
                      </button>
                    )}

                    {detectMutation.data && (
                      <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
                        <h4 className="font-medium text-blue-900 mb-2">Anomaly Detection Results</h4>
                        <div className="grid grid-cols-2 gap-2 text-sm">
                          <div>
                            <span className="text-blue-700">Total Samples:</span>
                            <span className="font-medium ml-1">{detectMutation.data.total_samples}</span>
                          </div>
                          <div>
                            <span className="text-blue-700">Anomalies Detected:</span>
                            <span className="font-medium ml-1 text-red-600">{detectMutation.data.anomalies_detected}</span>
                          </div>
                          <div>
                            <span className="text-blue-700">Anomaly %:</span>
                            <span className="font-medium ml-1">{detectMutation.data.anomaly_percentage}%</span>
                          </div>
                          <div>
                            <span className="text-blue-700">Model Used:</span>
                            <span className="font-medium ml-1">{detectMutation.data.model_type}</span>
                          </div>
                        </div>
                        {detectMutation.data.anomalous_orders && detectMutation.data.anomalous_orders.length > 0 && (
                          <div className="mt-3">
                            <span className="text-blue-700 text-sm">Anomalous Orders:</span>
                            <div className="mt-1 flex flex-wrap gap-1">
                              {detectMutation.data.anomalous_orders.slice(0, 5).map((order, idx) => (
                                <span key={idx} className="text-xs bg-red-100 text-red-800 px-2 py-1 rounded">
                                  {order}
                                </span>
                              ))}
                              {detectMutation.data.anomalous_orders.length > 5 && (
                                <span className="text-xs text-gray-500">
                                  +{detectMutation.data.anomalous_orders.length - 5} more
                                </span>
                              )}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {detectMutation.error && (
                      <div className="bg-red-50 border border-red-200 rounded-md p-3">
                        <h4 className="font-medium text-red-900 mb-1">Detection Failed</h4>
                        <p className="text-sm text-red-800">{(detectMutation.error as any)?.response?.data?.detail || 'Unknown error'}</p>
                      </div>
                    )}
                  </div>
                )}

                {/* Legacy Agent Button */}
                <button
                  onClick={() => handleAgentRun('detect_anomalies')}
                  disabled={agentMutation.isPending}
                  className="w-full px-4 py-2 bg-yellow-600 text-white rounded-md hover:bg-yellow-700 disabled:opacity-50 flex items-center justify-center"
                >
                  <AlertTriangle className="h-4 w-4 mr-2" />
                  Legacy Agent - Detect Anomalies
                </button>
                
                <button
                  onClick={() => handleAgentRun('summarize')}
                  disabled={agentMutation.isPending}
                  className="w-full px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 flex items-center justify-center"
                >
                  <FileText className="h-4 w-4 mr-2" />
                  Summarize Events
                </button>
                
                <button
                  onClick={() => handleAgentRun('recommend')}
                  disabled={agentMutation.isPending}
                  className="w-full px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 disabled:opacity-50 flex items-center justify-center"
                >
                  <Lightbulb className="h-4 w-4 mr-2" />
                  Get Recommendations
                </button>
              </div>

              {agentMutation.data && (
                <div className="mt-4 bg-gray-50 border border-gray-200 rounded-md p-4">
                  <h3 className="font-medium text-gray-900 mb-2 capitalize">
                    {agentMutation.data.task.replace('_', ' ')}:
                  </h3>
                  <p className="text-gray-700 text-sm">{agentMutation.data.result}</p>
                </div>
              )}
            </div>

            {/* System Status */}
            <div className="bg-white rounded-lg shadow p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
                <Server className="h-5 w-5 mr-2" />
                System Status
              </h2>
              <div className="space-y-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-gray-600">Total Logs:</span>
                  <span className="font-medium">{logs.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Services:</span>
                  <span className="font-medium">{services.length}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-gray-600">Last Updated:</span>
                  <span className="font-medium">
                    {logs.length > 0 ? format(new Date(logs[0].timestamp), 'HH:mm:ss') : 'Never'}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
