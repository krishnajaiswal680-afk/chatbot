import React, { useState, useEffect } from 'react';
import { Send, Upload, Loader, AlertCircle, CheckCircle2, MessageCircle, FileText } from 'lucide-react';
import './App.css';

const API_BASE_URL = 'http://localhost:8000';

function App() {
  const [file, setFile] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [hasEmbeddings, setHasEmbeddings] = useState(false);
  const [query, setQuery] = useState('');
  const [chat, setChat] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [uploadedFileName, setUploadedFileName] = useState('');

  useEffect(() => {
    checkStatus();
  }, []);

  const checkStatus = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/status`);
      const data = await response.json();
      setHasEmbeddings(data.has_embedded_pdfs);
    } catch (err) {
      console.error('Error checking status:', err);
    }
  };

  const handleFileChange = (e) => {
    const selectedFile = e.target.files?.[0];
    if (selectedFile && selectedFile.type === 'application/pdf') {
      setFile(selectedFile);
      setError('');
    } else {
      setError('Please select a valid PDF file');
    }
  };

  const handleUpload = async () => {
    if (!file) {
      setError('Please select a PDF file');
      return;
    }

    setUploading(true);
    setError('');

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await fetch(`${API_BASE_URL}/upload`, {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Upload failed');
      }

      const data = await response.json();
      setChat([{
        type: 'system',
        message: `✅ ${data.message}`
      }]);
      setFile(null);
      setUploadedFileName(file.name);
      setHasEmbeddings(true);
      
      // Clear file input
      const fileInput = document.querySelector('input[type="file"]');
      if (fileInput) fileInput.value = '';
    } catch (err) {
      setError(`Upload error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleQuery = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;

    // Add user message to chat
    const userMessage = { type: 'user', message: query };
    setChat(prev => [...prev, userMessage]);
    setQuery('');
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_BASE_URL}/query`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ query }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Query failed');
      }

      const data = await response.json();
      const assistantMessage = {
        type: 'assistant',
        message: data.answer,
        sources: data.sources
      };
      setChat(prev => [...prev, assistantMessage]);
    } catch (err) {
      setError(`Query error: ${err.message}`);
      const errorMessage = {
        type: 'error',
        message: `Error: ${err.message}`
      };
      setChat(prev => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="app-container">
      {/* Gradient Background */}
      <div className="gradient-bg"></div>

      <div className="app-content">
        {/* Header */}
        <header className="header">
          <div className="header-content">
            <div className="logo-section">
              <MessageCircle className="logo-icon" />
              <div className="logo-text">
                <h1>PDF Chat Pro</h1>
                <p>Intelligent Document Analysis with AI</p>
              </div>
            </div>
          </div>
        </header>

        {/* Main Container */}
        <div className="main-grid">
          {/* Upload Section */}
          <div className="upload-section card">
            <div className="section-header">
              <FileText className="section-icon" />
              <h2>Upload PDF</h2>
            </div>

            <div className="upload-area">
              <label className="upload-input-label">
                <div className="upload-box">
                  <Upload className="upload-icon" />
                  <p className="upload-text">Drop your PDF here or click to browse</p>
                  <p className="upload-subtext">Supported format: PDF</p>
                </div>
                <input
                  type="file"
                  accept=".pdf"
                  onChange={handleFileChange}
                  className="hidden-input"
                />
              </label>

              {file && (
                <div className="file-preview">
                  <CheckCircle2 className="check-icon" />
                  <div className="file-info">
                    <p className="file-name">{file.name}</p>
                    <p className="file-size">
                      {(file.size / 1024).toFixed(2)} KB
                    </p>
                  </div>
                </div>
              )}

              {uploadedFileName && (
                <div className="uploaded-success">
                  <CheckCircle2 className="success-icon" />
                  <p>Uploaded: <strong>{uploadedFileName}</strong></p>
                </div>
              )}

              <button
                onClick={handleUpload}
                disabled={!file || uploading}
                className={`upload-button ${uploading ? 'loading' : ''}`}
              >
                {uploading ? (
                  <>
                    <Loader className="spinner" />
                    Processing...
                  </>
                ) : (
                  'Upload & Embed'
                )}
              </button>
            </div>
          </div>

          {/* Chat Section */}
          <div className="chat-section card">
            <div className="section-header">
              <MessageCircle className="section-icon" />
              <h2>Chat with Your PDF</h2>
            </div>

            {!hasEmbeddings ? (
              <div className="empty-state">
                <AlertCircle className="empty-icon" />
                <p>No documents uploaded yet</p>
                <p className="empty-subtext">Upload a PDF to start asking questions</p>
              </div>
            ) : (
              <>
                <div className="chat-messages">
                  {chat.map((msg, idx) => (
                    <div key={idx} className={`message ${msg.type}`}>
                      <div className="message-content">
                        <p className="message-text">{msg.message}</p>
                        {msg.sources && msg.sources.length > 0 && (
                          <details className="sources">
                            <summary>📄 View Sources ({msg.sources.length})</summary>
                            <div className="sources-list">
                              {msg.sources.map((source, i) => (
                                <div key={i} className="source-item">
                                  <p className="source-content">{source.content}...</p>
                                </div>
                              ))}
                            </div>
                          </details>
                        )}
                      </div>
                    </div>
                  ))}
                  {loading && (
                    <div className="message assistant">
                      <div className="typing-indicator">
                        <span></span>
                        <span></span>
                        <span></span>
                      </div>
                    </div>
                  )}
                </div>

                <form onSubmit={handleQuery} className="chat-input-form">
                  <div className="input-wrapper">
                    <input
                      type="text"
                      value={query}
                      onChange={(e) => setQuery(e.target.value)}
                      placeholder="Ask me anything about your PDF..."
                      disabled={loading}
                      className="chat-input"
                    />
                    <button
                      type="submit"
                      disabled={loading || !query.trim()}
                      className="send-button"
                    >
                      <Send size={20} />
                    </button>
                  </div>
                </form>
              </>
            )}
          </div>
        </div>

        {/* Error Alert */}
        {error && (
          <div className="error-alert">
            <AlertCircle className="error-icon" />
            <p>{error}</p>
            <button onClick={() => setError('')} className="close-error">×</button>
          </div>
        )}
      </div>
    </div>
  );
}

export default App;
