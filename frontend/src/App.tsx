
import { useState } from 'react'
import './App.css'

const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000'

interface Ambiguity {
  is_ambiguous: boolean
  category: string | null
  detected_words?: {
    word: string
    interpretations: string[]
  }[]
  interpretations?: string[]
  ambiguous_reference?: string | null
  possible_references?: string[]
}

interface Evidence {
  reference: string
  evidence: string
  type: string
}

interface AnalyzeResponse {
  sentence: string
  context: string[]
  is_ambiguous: boolean
  detected_ambiguities: Ambiguity[]
  context_analysis: {
    status: string
    resolved_reference: string | null
    confidence: number
    evidence: Evidence[]
    reason: string
  } | null
  resolution: {
    status: string
    resolved_reference: string
    resolution_method: string
    confidence: number
    evidence: Evidence[]
  } | null
  clarification: {
    requires_clarification: boolean
    question: string | null
    options: string[]
    ambiguity_category: string | null
    explanation?: string | null
  } | null
}

interface ResolveResponse {
  sentence: string
  resolution: {
    status: string
    ambiguous_reference: string | null
    resolved_reference: string | null
    interpretation: string | null
    resolution_method: string | null
    reason?: string
  }
}

interface ConversationMessage {
  role: 'agent' | 'human'
  content: string
}

interface InteractionResponse {
  status: string
  turn_count: number
  resolved_reference: string | null
  interpretation?: {
    status: string
    resolved_reference: string | null
    interpretation?: string
    resolution_method?: string
  }
  reasoning?: string
  conversation_history: ConversationMessage[]
  next_question?: string | null
  options?: string[]
  message?: string
}

function App() {
  const [sentence, setSentence] = useState('')
  const [context, setContext] = useState('')
  const [result, setResult] = useState<AnalyzeResponse | null>(null)
  const [resolution, setResolution] = useState<ResolveResponse | null>(null)

  const [selectedReference, setSelectedReference] = useState('')

  const [loading, setLoading] = useState(false)
  const [resolving, setResolving] = useState(false)
  const [error, setError] = useState('')

  // Human-Agent Interaction state
  const [interactionResponse, setInteractionResponse] = useState('')
  const [interactionHistory, setInteractionHistory] = useState<
    ConversationMessage[]
  >([])
  const [interactionTurn, setInteractionTurn] = useState(0)
  const [interactionStatus, setInteractionStatus] = useState('')
  const [interactionQuestion, setInteractionQuestion] = useState('')
  const [interactionOptions, setInteractionOptions] = useState<string[]>([])
  const [interactionResolvedReference, setInteractionResolvedReference] =
    useState<string | null>(null)
  const [interactionResolutionMethod, setInteractionResolutionMethod] =
    useState<string | null>(null)
  const [interactionReasoning, setInteractionReasoning] = useState('')
  const [interacting, setInteracting] = useState(false)

  function resetInteraction() {
    setInteractionResponse('')
    setInteractionHistory([])
    setInteractionTurn(0)
    setInteractionStatus('')
    setInteractionQuestion('')
    setInteractionOptions([])
    setInteractionResolvedReference(null)
    setInteractionResolutionMethod(null)
    setInteractionReasoning('')
  }

  async function analyzeSentence() {
    if (!sentence.trim()) {
      setResult(null)
      setResolution(null)
      setSelectedReference('')
      resetInteraction()
      setError('Please enter a sentence to analyze.')
      return
    }

    setLoading(true)
    setError('')
    setResult(null)
    setResolution(null)
    setSelectedReference('')
    resetInteraction()

    try {
      const response = await fetch(`${API_BASE}/analyze`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sentence: sentence.trim(),
          context: context
            .split('\n')
            .map((item) => item.trim())
            .filter(Boolean),
        }),
      })

      if (!response.ok) {
        throw new Error(`Analysis failed (${response.status}).`)
      }

      const data: AnalyzeResponse = await response.json()
      setResult(data)

      if (data.clarification?.requires_clarification) {
        const initialQuestion = data.clarification.question || ''

        setInteractionQuestion(initialQuestion)
        setInteractionOptions(data.clarification.options)
        setInteractionStatus('awaiting_response')

        setInteractionHistory([
          {
            role: 'agent',
            content: initialQuestion,
          },
        ])
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? `${err.message} Check that the backend is running.`
          : 'Something went wrong while analyzing the sentence.',
      )
    } finally {
      setLoading(false)
    }
  }

  async function resolveAmbiguity() {
    if (!selectedReference) {
      setError('Select an interpretation before continuing.')
      return
    }

    setResolving(true)
    setError('')

    try {
      const response = await fetch(`${API_BASE}/resolve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sentence: result?.sentence || sentence.trim(),
          selected_reference: selectedReference,
        }),
      })

      if (!response.ok) {
        throw new Error(`Resolution failed (${response.status}).`)
      }

      const data: ResolveResponse = await response.json()
      setResolution(data)
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong while resolving the ambiguity.',
      )
    } finally {
      setResolving(false)
    }
  }

  async function submitHumanResponse() {
    const humanMessage = interactionResponse.trim()

    if (!humanMessage) {
      setError('Please enter your response before continuing.')
      return
    }

    if (!result?.sentence) {
      setError('Analyze a sentence before starting the interaction.')
      return
    }

    setInteracting(true)
    setError('')

    try {
      const response = await fetch(`${API_BASE}/interact`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          sentence: result.sentence,
          human_response: humanMessage,
          conversation_history: interactionHistory,
          turn_count: interactionTurn,
        }),
      })

      if (!response.ok) {
        throw new Error(`Interaction failed (${response.status}).`)
      }

      const data: InteractionResponse = await response.json()

      setInteractionTurn(data.turn_count)
      setInteractionResponse('')
      setInteractionReasoning(data.reasoning || '')
      setInteractionStatus(data.status)

      if (data.next_question) {
        setInteractionQuestion(data.next_question)
      }

      if (data.options) {
        setInteractionOptions(data.options)
      }

      // Use the backend's updated conversation history.
      // Add missing messages as a fallback to keep the UI complete.
      const updatedHistory = [...(data.conversation_history || [])]

      const hasHumanResponse = updatedHistory.some(
        (message) =>
          message.role === 'human' && message.content === humanMessage,
      )

      if (!hasHumanResponse) {
        updatedHistory.push({
          role: 'human',
          content: humanMessage,
        })
      }

      if (
        data.next_question &&
        data.status !== 'resolved' &&
        data.status !== 'max_turns_reached'
      ) {
        const hasNextQuestion = updatedHistory.some(
          (message) =>
            message.role === 'agent' &&
            message.content === data.next_question,
        )

        if (!hasNextQuestion) {
          updatedHistory.push({
            role: 'agent',
            content: data.next_question,
          })
        }
      }

      setInteractionHistory(updatedHistory)

      if (data.status === 'resolved') {
        setInteractionResolvedReference(data.resolved_reference)
        setInteractionResolutionMethod(
          data.interpretation?.resolution_method || null,
        )
        setResolution(null)
      } else if (data.status === 'max_turns_reached') {
        setInteractionResolvedReference(null)
        setInteractionResolutionMethod(null)
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Something went wrong during the conversation.',
      )
    } finally {
      setInteracting(false)
    }
  }

  function loadExample(example: string) {
    setSentence(example)
    setContext('')
    setResult(null)
    setResolution(null)
    setSelectedReference('')
    setError('')
    resetInteraction()
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="/">
          <span className="brand-mark">C</span>
          <span>
            ClearSense<span className="brand-ai"> AI</span>
          </span>
        </a>

        <span className="system-status">
          <span className="status-dot" />
          NLP ENGINE
        </span>
      </header>

      <section className="hero-section">
        <div className="eyebrow">NATURAL LANGUAGE INTELLIGENCE</div>

        <h1>
          Understand before
          <br />
          you <span>respond.</span>
        </h1>

        <p className="hero-description">
          Detect ambiguity, understand context, and identify the intended
          meaning — instead of silently guessing.
        </p>
      </section>

      <section className="workspace">
        <div className="section-heading">
          <div>
            <div className="step-label">01 / INPUT</div>
            <h2>Analyze a sentence</h2>
          </div>

          <span className="input-hint">Enter natural language</span>
        </div>

        <label className="field-label" htmlFor="sentence">
          YOUR SENTENCE
        </label>

        <textarea
          id="sentence"
          className="sentence-input"
          placeholder="Example: Ravi told Arjun that he was selected."
          value={sentence}
          onChange={(event) => setSentence(event.target.value)}
          rows={3}
        />

        <label className="field-label" htmlFor="context">
          ADDITIONAL CONTEXT <span className="optional">(OPTIONAL)</span>
        </label>

        <textarea
          id="context"
          className="context-input"
          placeholder={
            'Add relevant context, one statement per line.\nExample: Only Arjun applied for the position.'
          }
          value={context}
          onChange={(event) => setContext(event.target.value)}
          rows={2}
        />

        <div className="examples">
          <span>TRY AN EXAMPLE</span>

          <button
            onClick={() =>
              loadExample('Ravi told Arjun that he was selected.')
            }
          >
            Referential
          </button>

          <button
            onClick={() =>
              loadExample('I saw the man with the telescope.')
            }
          >
            Syntactic
          </button>

          <button onClick={() => loadExample('The bat saw a crane.')}>
            Lexical
          </button>

          <button onClick={() => loadExample('I love programming.')}>
            Clear sentence
          </button>
        </div>

        <button
          className="analyze-button"
          onClick={analyzeSentence}
          disabled={loading}
        >
          {loading ? 'Analyzing...' : 'Analyze sentence'}
          <span>→</span>
        </button>

        {error && <div className="error-message">{error}</div>}
      </section>

      {result && (
        <section className="results-section">
          <div className="section-heading">
            <div>
              <div className="step-label">02 / ANALYSIS</div>
              <h2>Analysis results</h2>
            </div>

            <span
              className={`result-badge ${
                result.is_ambiguous ? 'warning' : 'success'
              }`}
            >
              {result.is_ambiguous
                ? 'Ambiguity detected'
                : 'No ambiguity detected'}
            </span>
          </div>

          <div className="result-card">
            <div className="result-card-title">DETECTION SUMMARY</div>

            <p>
              {result.is_ambiguous
                ? `The engine detected ${result.detected_ambiguities.length} supported ambiguity pattern(s) in your sentence.`
                : 'No supported ambiguity patterns were detected in this sentence.'}
            </p>
          </div>

          {result.detected_ambiguities.map((ambiguity, index) => (
            <div
              className="result-card"
              key={`${ambiguity.category}-${index}`}
            >
              <div className="ambiguity-header">
                <span className="category-tag">
                  {ambiguity.category || 'Unknown'} ambiguity
                </span>
              </div>

              {ambiguity.detected_words?.map((item) => (
                <div className="interpretation-group" key={item.word}>
                  <h3>Ambiguous word: “{item.word}”</h3>

                  {item.interpretations.map((meaning) => (
                    <div className="meaning-item" key={meaning}>
                      {meaning}
                    </div>
                  ))}
                </div>
              ))}

              {ambiguity.interpretations?.map((meaning) => (
                <div className="meaning-item" key={meaning}>
                  {meaning}
                </div>
              ))}

              {ambiguity.ambiguous_reference && (
                <div className="interpretation-group">
                  <h3>
                    Ambiguous reference: “{ambiguity.ambiguous_reference}”
                  </h3>

                  <p>Possible references:</p>

                  {ambiguity.possible_references?.map((person) => (
                    <span className="option-chip" key={person}>
                      {person}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}

          {result.context_analysis && (
            <div className="result-card">
              <div className="result-card-title">CONTEXT ANALYSIS</div>

              <span
                className={`result-badge ${
                  result.context_analysis.status === 'resolved'
                    ? 'success'
                    : 'warning'
                }`}
              >
                {result.context_analysis.status.replace('_', ' ')}
              </span>

              <p>{result.context_analysis.reason}</p>

              {result.context_analysis.resolved_reference && (
                <p className="resolved-text">
                  Resolved reference:{' '}
                  <strong>
                    {result.context_analysis.resolved_reference}
                  </strong>
                </p>
              )}
            </div>
          )}

          {result.resolution && (
            <div className="result-card resolution-card">
              <div className="step-label">03 / CONTEXT RESOLUTION</div>

              <h2>Meaning identified from context</h2>

              <p>
                The system identified the intended reference using
                contextual evidence.
              </p>

              <div className="resolved-text">
                Resolved reference:{' '}
                <strong>{result.resolution.resolved_reference}</strong>
              </div>

              <p>
                Resolution method:{' '}
                <strong>{result.resolution.resolution_method}</strong>
              </p>

              <p>
                Heuristic confidence:{' '}
                <strong>
                  {(result.resolution.confidence * 100).toFixed(0)}%
                </strong>
              </p>

              {result.resolution.evidence.length > 0 && (
                <div className="interpretation-group">
                  <h3>Supporting evidence</h3>

                  {result.resolution.evidence.map((item, index) => (
                    <div
                      className="meaning-item"
                      key={`${item.reference}-${index}`}
                    >
                      <strong>{item.reference}:</strong> {item.evidence}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {result.clarification?.requires_clarification && (
            <div className="clarification-card">
              <div className="step-label">
                03 / INTENTLOCK — HUMAN-AGENT INTERACTION
              </div>

              <h2>Let's clarify the intended meaning.</h2>

              <p>
                {result.clarification.explanation ||
                  'The system identified multiple possible references and needs your input.'}
              </p>

              <div className="result-card">
                <div className="result-card-title">AGENT QUESTION</div>
                <p>{interactionQuestion}</p>
              </div>

              <div className="interpretation-group">
                <h3>Conversation history</h3>

                <div
                  style={{
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '12px',
                    marginTop: '12px',
                  }}
                >
                  {interactionHistory.map((message, index) => (
                    <div
                      key={`${message.role}-${index}`}
                      className="result-card"
                      style={{
                        borderLeft:
                          message.role === 'agent'
                            ? '3px solid #7c8cff'
                            : '3px solid #36a987',
                      }}
                    >
                      <div className="result-card-title">
                        {message.role === 'agent'
                          ? 'CLEARSENSE AI'
                          : 'YOUR RESPONSE'}
                      </div>
                      <p>{message.content}</p>
                    </div>
                  ))}
                </div>
              </div>

              {interactionOptions.length > 0 &&
                interactionStatus !== 'resolved' && (
                  <div className="interpretation-group">
                    <h3>Available references</h3>

                    <div className="choice-list">
                      {interactionOptions.map((option) => (
                        <button
                          type="button"
                          className="choice-button"
                          key={option}
                          onClick={() => setInteractionResponse(option)}
                          disabled={
                            interacting ||
                            interactionStatus === 'max_turns_reached'
                          }
                        >
                          <span>{option}</span>
                          <span>
                            {interactionResponse.trim().toLowerCase() ===
                            option.toLowerCase()
                              ? '✓'
                              : '○'}
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

              {interactionStatus !== 'resolved' &&
                interactionStatus !== 'max_turns_reached' && (
                  <div className="interpretation-group">
                    <label className="field-label" htmlFor="human-response">
                      YOUR RESPONSE
                    </label>

                    <textarea
                      id="human-response"
                      className="context-input"
                      placeholder="Explain who you think the reference refers to..."
                      value={interactionResponse}
                      onChange={(event) =>
                        setInteractionResponse(event.target.value)
                      }
                      rows={3}
                      disabled={interacting}
                    />

                    <button
                      className="analyze-button resolve-button"
                      onClick={submitHumanResponse}
                      disabled={interacting || !interactionResponse.trim()}
                    >
                      {interacting ? 'Processing response...' : 'Send response'}
                      <span>→</span>
                    </button>
                  </div>
                )}

              {interactionReasoning && (
                <div className="result-card">
                  <div className="result-card-title">AGENT REASONING</div>
                  <p>{interactionReasoning}</p>
                </div>
              )}

              {interactionStatus === 'resolved' &&
                interactionResolvedReference && (
                  <div className="result-card resolution-card">
                    <div className="step-label">04 / HAI RESOLUTION</div>

                    <h2>Interpretation confirmed</h2>

                    <p>
                      The human response identified the intended reference.
                    </p>

                    <div className="resolved-text">
                      Resolved reference:{' '}
                      <strong>{interactionResolvedReference}</strong>
                    </div>

                    <p>
                      Resolution method:{' '}
                      <strong>
                        {interactionResolutionMethod || 'Not specified'}
                      </strong>
                    </p>
                  </div>
                )}

              {interactionStatus === 'max_turns_reached' && (
                <div className="result-card">
                  <div className="step-label">
                    CLARIFICATION LIMIT REACHED
                  </div>

                  <h3>Explicit selection required</h3>

                  <p>
                    The agent could not confidently identify the intended
                    reference after three interaction turns. No automatic
                    guess has been made.
                  </p>

                  <p>Select a reference below to resolve explicitly.</p>

                  <div className="choice-list">
                    {interactionOptions.map((option) => (
                      <button
                        className={`choice-button ${
                          selectedReference === option ? 'selected' : ''
                        }`}
                        key={option}
                        onClick={() => {
                          setSelectedReference(option)
                          setError('')
                        }}
                      >
                        <span>{option}</span>
                        <span>
                          {selectedReference === option ? '✓' : '○'}
                        </span>
                      </button>
                    ))}
                  </div>

                  <button
                    className="analyze-button resolve-button"
                    onClick={resolveAmbiguity}
                    disabled={resolving || !selectedReference}
                  >
                    {resolving
                      ? 'Resolving...'
                      : 'Confirm explicit selection'}
                    <span>→</span>
                  </button>
                </div>
              )}

              {interactionStatus === 'awaiting_response' && (
                <div className="result-card">
                  <div className="result-card-title">DIRECT SELECTION</div>

                  <p>
                    Prefer not to type a response? You can also confirm an
                    interpretation directly.
                  </p>

                  <div className="choice-list">
                    {result.clarification.options.map((option) => (
                      <button
                        className={`choice-button ${
                          selectedReference === option ? 'selected' : ''
                        }`}
                        key={option}
                        onClick={() => {
                          setSelectedReference(option)
                          setResolution(null)
                          setError('')
                        }}
                      >
                        <span>{option}</span>
                        <span>
                          {selectedReference === option ? '✓' : '○'}
                        </span>
                      </button>
                    ))}
                  </div>

                  <button
                    className="analyze-button resolve-button"
                    onClick={resolveAmbiguity}
                    disabled={resolving || !selectedReference}
                  >
                    {resolving ? 'Resolving...' : 'Confirm interpretation'}
                    <span>→</span>
                  </button>
                </div>
              )}
            </div>
          )}

          {resolution && (
            <div className="result-card resolution-card">
              <div className="step-label">04 / RESOLUTION</div>

              <h2>Interpretation confirmed</h2>

              <p>
                {resolution.resolution.interpretation ||
                  resolution.resolution.reason ||
                  'The selected interpretation was successfully resolved.'}
              </p>

              <div className="resolved-text">
                Selected meaning:{' '}
                <strong>
                  {resolution.resolution.resolved_reference}
                </strong>
              </div>

              <p>
                Resolution method:{' '}
                <strong>
                  {resolution.resolution.resolution_method}
                </strong>
              </p>
            </div>
          )}
        </section>
      )}

      <footer className="footer">
        <span>ClearSense AI</span>
        <span>Understand Before You Respond.</span>
      </footer>
    </main>
  )
}

export default App
