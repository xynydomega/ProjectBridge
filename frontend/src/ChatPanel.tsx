import { useState } from 'react'
import type { FormEvent } from 'react'
import './ChatPanel.css'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface Props {
  selectedPath: string
  expanded: boolean
  onToggleExpand: () => void
}

interface ChatResponse {
  success: boolean
  detail?: string
  message?: string
  error?: string | {
    code?: number
    message?: string
  } | null
  data?: {
    reply?: string
    model?: string
    context_files?: string[]
  }
}

function failureMessage(result: ChatResponse, status: number): string {
  const nested =
    typeof result.error === 'object' ? result.error?.message : result.error

  return (
    result.detail ||
    nested ||
    result.message ||
    `Request failed (${status})`
  )
}

export default function ChatPanel({
  selectedPath,
  expanded,
  onToggleExpand,
}: Props) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const [model, setModel] = useState('')

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()

    const message = input.trim()
    if (!message || sending) return

    const previousMessages = messages
    setMessages([...previousMessages, { role: 'user', content: message }])
    setInput('')
    setError('')
    setSending(true)

    try {
      const response = await fetch('/api/ai/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          message,
          files: selectedPath ? [selectedPath] : [],
          history: previousMessages.slice(-8),
        }),
      })

      const result = await response.json() as ChatResponse

      if (!response.ok || !result.success) {
        throw new Error(failureMessage(result, response.status))
      }

      const reply = result.data?.reply

      if (!reply) {
        throw new Error('Gemini returned no reply.')
      }

      setMessages(current => [
        ...current,
        { role: 'assistant', content: reply },
      ])

      setModel(result.data?.model || '')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not contact Gemini.')
    } finally {
      setSending(false)
    }
  }

  return (
    <aside className="chat-panel">
      <div className="chat-heading">
        <div>
          <span className="eyebrow">PROJECT ASSISTANT</span>
          <h2>Gemini</h2>
          <span className="chat-model">{model || 'Ready to assist'}</span>
        </div>

        <div className="chat-heading-actions">
          <button
            type="button"
            className="panel-expand-button"
            onClick={() => {
              setMessages([])
              setError('')
            }}
            title="New conversation"
            aria-label="New conversation"
          >
            +
          </button>
          <button
            type="button"
            className="panel-expand-button"
            onClick={onToggleExpand}
            title={expanded ? 'Restore panels' : 'Expand chat'}
            aria-label={expanded ? 'Restore panels' : 'Expand chat'}
          >
            {expanded ? '?' : '?'}
          </button>
        </div>
      </div>

      <div className="chat-context">
        <span className="context-dot" />
        {selectedPath
          ? `Attached: ${selectedPath}`
          : 'No file attached. Ask a project question.'}
      </div>

      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-welcome">
            <div className="chat-welcome-icon">?</div>
            <h3>What are we working on?</h3>
            <p>
              Ask about your project, its files, architecture, errors,
              or how something works.
            </p>
            <span>Opening a file automatically makes it available as context.</span>
          </div>
        )}

        {messages.map((message, index) => (
          <div
            className={`chat-message ${message.role}`}
            key={`${index}-${message.role}`}
          >
            <span className="message-role">
              {message.role === 'user' ? 'YOU' : 'GEMINI'}
            </span>
            <div className="message-content">{message.content}</div>
          </div>
        ))}

        {sending && (
          <div className="chat-thinking">
            <span className="thinking-dots">???</span>
            Gemini is thinking...
          </div>
        )}

        {error && <div className="chat-error">{error}</div>}
      </div>

      <form className="chat-composer" onSubmit={sendMessage}>
        <textarea
          value={input}
          onChange={event => setInput(event.target.value)}
          placeholder="Ask Gemini about your project..."
          rows={3}
          disabled={sending}
          onKeyDown={event => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault()
              event.currentTarget.form?.requestSubmit()
            }
          }}
        />
        <div className="composer-footer">
          <span>Enter to send ? Shift + Enter for newline</span>
          <button type="submit" disabled={sending || !input.trim()}>
            {sending ? 'Sending...' : 'Send ?'}
          </button>
        </div>
      </form>
    </aside>
  )
}
