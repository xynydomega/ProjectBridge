import { useState } from 'react'
import './FileExplorer.css'

export interface FileNode {
  name: string
  path: string
  type: 'directory' | 'file'
  children?: FileNode[]
}

interface FileExplorerProps {
  nodes: FileNode[]
}

function TreeNode({ node, depth }: { node: FileNode; depth: number }) {
  const [expanded, setExpanded] = useState(true)
  const isDirectory = node.type === 'directory'

  return (
    <div className="tree-node">
      <div
        className="tree-row"
        style={{ paddingLeft: `${12 + depth * 17}px` }}
      >
        {isDirectory ? (
          <button
            className="tree-toggle"
            type="button"
            onClick={() => setExpanded(!expanded)}
            aria-label={`${expanded ? 'Collapse' : 'Expand'} ${node.name}`}
          >
            {expanded ? '?' : '?'}
          </button>
        ) : (
          <span className="tree-spacer" />
        )}

        <span className={`tree-icon ${isDirectory ? 'folder' : 'file'}`}>
          {isDirectory ? '?' : '?'}
        </span>

        <span className="tree-name" title={node.path}>
          {node.name}
        </span>
      </div>

      {isDirectory && expanded && node.children && node.children.length > 0 && (
        <div className="tree-children">
          {node.children.map((child) => (
            <TreeNode key={child.path} node={child} depth={depth + 1} />
          ))}
        </div>
      )}
    </div>
  )
}

export default function FileExplorer({ nodes }: FileExplorerProps) {
  if (nodes.length === 0) {
    return (
      <div className="explorer-empty">
        <span className="explorer-empty-icon">?</span>
        <strong>No files to display</strong>
        <span>The project structure will appear here when the backend is connected.</span>
      </div>
    )
  }

  return (
    <div className="file-tree">
      {nodes.map((node) => (
        <TreeNode key={node.path} node={node} depth={0} />
      ))}
    </div>
  )
}
