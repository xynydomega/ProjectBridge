import './App.css'
import FileExplorer from './FileExplorer'

function App() {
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
            <span className="status-dot" />
            <span>Waiting for connection</span>
          </div>
          <button className="refresh-button" type="button" disabled>
            Refresh
          </button>
        </div>
      </header>

      <section className="workspace">
        <aside className="sidebar">
          <div className="sidebar-heading">
            <div>
              <span className="eyebrow">WORKSPACE</span>
              <h2>Project files</h2>
            </div>
            <button className="icon-button" type="button" aria-label="More options">
              ???
            </button>
          </div>

          <FileExplorer nodes={[]} />

          <div className="sidebar-footer">
            <span className="status-dot muted" />
            Waiting for backend connection
          </div>
        </aside>

        <section className="viewer">
          <div className="viewer-toolbar">
            <div className="breadcrumb">
              <span>Workspace</span>
              <span className="breadcrumb-separator">/</span>
              <strong>File viewer</strong>
            </div>
            <span className="viewer-label">READ ONLY</span>
          </div>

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
        </section>
      </section>

      <footer className="statusbar">
        <div>
          <span className="status-dot muted" />
          <span>Frontend preview</span>
        </div>
        <span>Project Bridge Viewer</span>
      </footer>
    </main>
  )
}

export default App
