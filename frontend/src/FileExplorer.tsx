import { useState } from 'react'
import './FileExplorer.css'

export interface FileNode {
  name: string
  path: string
  type: 'directory' | 'file'
  readable?: boolean
  children?: FileNode[]
}

interface FileExplorerProps {
  nodes: FileNode[]
  selectedPath: string
  onSelect: (path: string) => void
}

function TreeNode({
  node,
  depth,
  selectedPath,
  onSelect,
}: {
  node: FileNode
  depth: number
  selectedPath: string
  onSelect: (path: string) => void
}) {
  const [expanded, setExpanded] = useState(depth === 0)
  const isDirectory = node.type === 'directory'
  const selected = node.path === selectedPath

  return (
    <div className="tree-node">
      <div
        className={`tree-row ${selected ? 'selected' : ''} ${!isDirectory && node.readable === false ? 'unreadable' : ''}`}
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

        {isDirectory ? (
          <button
            className="tree-name directory-name"
            type="button"
            onClick={() => setExpanded(!expanded)}
            title={node.path}
          >
            {node.name}
          </button>
        ) : (
          <button
            className="tree-name file-name"
            type="button"
            disabled={node.readable === false}
            onClick={() => onSelect(node.path)}
            title={node.path}
          >
            {node.name}
          </button>
        )}
      </div>

      {isDirectory && expanded && node.children && node.children.length > 0 && (
        <div className="tree-children">
          {node.children.map((child) => (
            <TreeNode
              key={child.path}
              node={child}
              depth={depth + 1}
              selectedPath={selectedPath}
              onSelect={onSelect}
            />
          ))}
        </div>
      )}
    </div>
  )
}

export default function FileExplorer({
  nodes,
  selectedPath,
  onSelect,
}: FileExplorerProps) {
  if (nodes.length === 0) {
    return (
      <div className="explorer-empty">
        <strong>No files to display</strong>
      </div>
    )
  }

  return (
    <div className="file-tree">
      {nodes.map((node) => (
        <TreeNode
          key={node.path}
          node={node}
          depth={0}
          selectedPath={selectedPath}
          onSelect={onSelect}
        />
      ))}
    </div>
  )
}
