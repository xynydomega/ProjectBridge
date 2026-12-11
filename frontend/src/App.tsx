import { useCallback, useEffect, useState } from 'react'
import './App.css'
import FileExplorer, { type FileNode } from './FileExplorer'
import ChatPanel from './ChatPanel'

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

interface ApiResponse<T> {
  success: boolean
  message?: string
  data?: T
  error?: unknown
  detail?: string
}

interface ProjectFile {
  path: string
  content: string
  encoding?: string
}

async function apiRequest<T>(url: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${url}`, options)
  const payload = await response.json() as ApiResponse<T>

  if (!response.ok || payload.success === false) {
    const message =
      typeof payload.error === 'string'
        ? payload.error
        : payload.message || payload.detail || `Request failed (${response.status})`

    throw new Error(message)
  }

  if (payload.data === undefined) {
    throw new Error('The API returned no data.')
  }

  return payload.data
}

function countFiles(node: FileNode): number {
  if (node.type === 'file') return 1
  return (node.children || []).reduce((total, child) => total + countFiles(child), 0)
}

function App() {
  const [root, setRoot] = useState<FileNode | null>(null)
  const [selectedPath, setSelectedPath] = useState('')
  const [file, setFile] = useState<ProjectFile | null>(null)
  const [loading, setLoading] = useState(false)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState('')
  const [lastUpdated, setLastUpdated] = useState('')
  const [loadingProject, setLoadingProject] = useState(false)
  const [refreshing, setRefreshing] = useState(false)
  const [projectMessage, setProjectMessage] = useState('')
  const [expandedPanel, setExpandedPanel] = useState<string | null>(null)


  const loadHierarchy = useCallback(async () => {
    const data = await apiRequest<{ hierarchy: FileNode }>(
      '/api/v1/project/hierarchy'
    )
    setRoot(data.hierarchy)
    setConnected(true)
    setLastUpdated(new Date().toLocaleTimeString())
  }, [])

  const openFile = useCallback(async (path: string) => {
    setSelectedPath(path)
    setLoading(true)
    setError('')
    setFile(null)

    try {
      const query = new URLSearchParams({ path })
      const data = await apiRequest<ProjectFile>(
        `/api/v1/project/file?${query.toString()}`
      )

      setFile(data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not open this file.')
    } finally {
      setLoading(false)
    }
  }, [])

  const refresh = useCallback(async () => {
    setRefreshing(true)

    try {
      await loadHierarchy()

      if (selectedPath) {
        const query = new URLSearchParams({ path: selectedPath })
        const data = await apiRequest<ProjectFile>(
          `/api/v1/project/file?${query.toString()}`
        )
        setFile(data)
        setError('')
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Refresh failed.')
    } finally {
      setRefreshing(false)
    }
  }, [loadHierarchy, selectedPath])

  useEffect(() => {
    void refresh()
    const interval = window.setInterval(() => void refresh(), 5000)
    return () => window.clearInterval(interval)
  }, [refresh])

  const loadProject = async () => {
    setLoadingProject(true)
    setProjectMessage('')

    try {
      const result = await apiRequest<{
        cancelled: boolean
        project?: unknown
      }>('/api/v1/project/pick')

      if (result.cancelled) {
        setProjectMessage('Folder selection cancelled.')
        return
      }

      setSelectedPath('')
      setFile(null)
      setError('')
      await loadHierarchy()
      setProjectMessage('Project loaded successfully.')
    } catch (err) {
      setProjectMessage(
        err instanceof Error ? err.message : 'Could not load project.'
      )
    } finally {
      setLoadingProject(false)
    }
  }

  const totalFiles = root ? countFiles(root) : 0

  return (
    <main className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">PB</div>
          <div>
            <h1>Project Bridge</h1>
            <span>LIVE PROJECT VIEWER</span>
          </div>
        </div>

        <div className="topbar-right">
          <div className="connection-indicator">
            <span className={`status-dot ${connected ? 'online' : ''}`} />
            <span>{connected ? 'Backend connected' : 'Disconnected'}</span>
          </div>
          <button
            className="refresh-button"
            type="button"
            onClick={() => void loadProject()}
            disabled={loadingProject || !connected}
          >
            {loadingProject ? 'Opening...' : '? Add Project'}
          </button>
          <button
            className="refresh-button"
            type="button"
            onClick={() => void refresh()}
            disabled={refreshing}
          >
            {refreshing ? 'Refreshing...' : '? Refresh'}
          </button>
        </div>
      </header>

      {projectMessage && (
        <div className="project-message">{projectMessage}</div>
      )}

      <section className={`workspace ${expandedPanel ? `expanded-${expandedPanel}` : ""}`}>
        <aside className="sidebar">
          <div className="sidebar-heading">
            <div>
              <span className="eyebrow">WORKSPACE</span>
              <h2>Project files</h2>
            </div>
            <div className="panel-heading-actions">
              <span className="file-count">{totalFiles}</span>
              <button
                type="button"
                className="panel-expand-button"
                onClick={() => setExpandedPanel(
                  expandedPanel === 'files' ? null : 'files'
                )}
                title="Expand file explorer"
                aria-label="Expand file explorer"
              >
                {expandedPanel === 'files' ? '?' : '?'}
              </button>
            </div>
          </div>

          {root ? (
            <FileExplorer
              nodes={[root]}
              selectedPath={selectedPath}
              onSelect={openFile}
            />
          ) : (
            <div className="explorer-empty">
              <span className="explorer-empty-icon">?</span>
              <strong>{connected ? 'Loading project...' : 'Waiting for Project Bridge'}</strong>
              <span>
                {error || 'The project structure will appear here when the backend connects.'}
              </span>
            </div>
          )}

          <div className="sidebar-footer">
            <span className={`status-dot ${connected ? 'online' : ''}`} />
            <span>{connected ? `${totalFiles} files available` : 'Backend unavailable'}</span>
          </div>
        </aside>

        <section className="viewer">
          <div className="viewer-toolbar">
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-separator">/</span>
              <strong>{selectedPath || 'File viewer'}</strong>
            </div>
            <div className="panel-heading-actions">
              <span className="viewer-label">READ ONLY</span>
              <button
                type="button"
                className="panel-expand-button"
                onClick={() => setExpandedPanel(
                  expandedPanel === 'viewer' ? null : 'viewer'
                )}
                title="Expand file viewer"
                aria-label="Expand file viewer"
              >
                {expandedPanel === 'viewer' ? '?' : '?'}
              </button>
            </div>
          </div>

          {loading ? (
            <div className="empty-viewer">
              <div className="loader" />
              <h2>Opening file</h2>
              <p>Retrieving the latest contents from the project.</p>
            </div>
          ) : error && selectedPath ? (
            <div className="empty-viewer">
              <h2>Unable to open file</h2>
              <p>{error}</p>
            </div>
          ) : file ? (
            <div className="code-view">
              <div className="code-header">
                <span>{file.path}</span>
                <span>{file.encoding || 'Text'}</span>
              </div>
              <pre><code>{file.content}</code></pre>
            </div>
          ) : (
            <div className="empty-viewer">
              <div className="document-icon">
                <span />
                <span />
                <span />
                <span />
              </div>
              <h2>Select a file to view</h2>
              <p>
                Choose a file from the project explorer.
                Its contents will appear here.
              </p>
            </div>
          )}
        </section>

        <ChatPanel
          selectedPath={selectedPath}
          expanded={expandedPanel === 'chat'}
          onToggleExpand={() => setExpandedPanel(
            expandedPanel === 'chat' ? null : 'chat'
          )}
        />
      </section>

      <footer className="statusbar">
        <div>
          <span className={`status-dot ${connected ? 'online' : ''}`} />
          <span>{connected ? 'Live connection' : 'No connection'}</span>
        </div>
        <span>{lastUpdated ? `Last checked ${lastUpdated}` : 'Project Bridge Viewer'}</span>
      </footer>

      <a
        className="project-index-link"
        href="/browse/"
        target="_blank"
        rel="noreferrer"
      >
        Browse complete project directory ?
      </a>
    </main>
  )
}

export default App
