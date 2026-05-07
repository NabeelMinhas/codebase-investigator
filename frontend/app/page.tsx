"use client";

import { FormEvent, useMemo, useState } from "react";

type Citation = {
  file_path: string;
  start_line: number;
  end_line: number;
  excerpt?: string | null;
};

type Finding = {
  claim: string;
  reasoning: string;
  citations: Citation[];
  confidence_type: "supported" | "inference" | "speculative";
};

type SuggestedChange = {
  change: string;
  risk: string;
  citations: Citation[];
};

type AnswerPayload = {
  summary: string;
  findings: Finding[];
  open_questions: string[];
  suggested_changes: SuggestedChange[];
};

type AuditPayload = {
  verdict: "pass" | "caution" | "fail";
  summary: string;
  claim_reviews: { claim: string; status: string; notes: string }[];
  citation_issues: { file_path: string; start_line: number; end_line: number; issue: string }[];
  cross_turn_consistency: { status: string; notes: string };
  risk_notes: string[];
};

type Turn = {
  id: string;
  question: string;
  answer: AnswerPayload;
  audit: AuditPayload;
  created_at: string;
};

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export default function HomePage() {
  const [repoUrl, setRepoUrl] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [question, setQuestion] = useState("");
  const [turns, setTurns] = useState<Turn[]>([]);
  const [loadingRepo, setLoadingRepo] = useState(false);
  const [asking, setAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const canAsk = useMemo(() => Boolean(sessionId && question.trim()), [sessionId, question]);

  async function handleLoadRepo(event: FormEvent) {
    event.preventDefault();
    setLoadingRepo(true);
    setError(null);
    try {
      const response = await fetch(`${apiBase}/api/sessions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_url: repoUrl }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.detail ?? "Failed to load repository.");
      }
      setSessionId(payload.session.id);
      setTurns([]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load repository.");
    } finally {
      setLoadingRepo(false);
    }
  }

  async function handleAsk(event: FormEvent) {
    event.preventDefault();
    if (!sessionId) {
      return;
    }
    setAsking(true);
    setError(null);
    try {
      const response = await fetch(`${apiBase}/api/sessions/${sessionId}/questions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question }),
      });
      const payload = await response.json();
      if (!response.ok) {
        throw new Error(payload.detail ?? "Failed to ask question.");
      }
      setTurns((current) => [...current, payload.turn]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to ask question.");
    } finally {
      setAsking(false);
    }
  }

  return (
    <main style={styles.page}>
      <section style={styles.header}>
        <div>
          <h1 style={styles.title}>Codebase Investigator</h1>
          <p style={styles.subtitle}>
            Ask plain-English questions about a public GitHub repo. Every answer includes cited files and an independent audit.
          </p>
        </div>
        <div style={styles.badges}>
          <span style={styles.badge}>Hybrid Retrieval</span>
          <span style={styles.badge}>Structured Citations</span>
          <span style={styles.badge}>Independent Audit</span>
        </div>
      </section>

      <section style={styles.grid}>
        <div style={styles.panel}>
          <h2 style={styles.sectionTitle}>Repository</h2>
          <form onSubmit={handleLoadRepo} style={styles.form}>
            <label style={styles.label}>
              Public GitHub URL
              <input
                style={styles.input}
                value={repoUrl}
                onChange={(event) => setRepoUrl(event.target.value)}
                placeholder="https://github.com/vercel/next.js"
              />
            </label>
            <button style={styles.primaryButton} disabled={loadingRepo || !repoUrl.trim()}>
              {loadingRepo ? "Loading..." : sessionId ? "Reload Repo" : "Load Repo"}
            </button>
          </form>
          <div style={styles.metaBlock}>
            <div style={styles.metaLabel}>Session</div>
            <div style={styles.metaValue}>{sessionId ?? "Not loaded"}</div>
          </div>
          <div style={styles.metaBlock}>
            <div style={styles.metaLabel}>How it works</div>
            <div style={styles.metaValue}>
              Clone repo, chunk files, rank evidence, answer with citations, then run a separate audit pass.
            </div>
          </div>
        </div>

        <div style={styles.chatPanel}>
          <h2 style={styles.sectionTitle}>Investigation</h2>
          <form onSubmit={handleAsk} style={styles.form}>
            <label style={styles.label}>
              Question
              <textarea
                style={styles.textarea}
                value={question}
                onChange={(event) => setQuestion(event.target.value)}
                placeholder="How does auth work here, and what would you change?"
                rows={4}
              />
            </label>
            <button style={styles.primaryButton} disabled={!canAsk || asking}>
              {asking ? "Investigating..." : "Ask"}
            </button>
          </form>

          {error ? <div style={styles.errorBox}>{error}</div> : null}

          <div style={styles.turnList}>
            {turns.length === 0 ? (
              <div style={styles.emptyState}>Load a repository, then ask a question to start the thread.</div>
            ) : (
              turns.map((turn) => <TurnCard key={turn.id} turn={turn} />)
            )}
          </div>
        </div>
      </section>
    </main>
  );
}

function TurnCard({ turn }: { turn: Turn }) {
  const verdictColor =
    turn.audit.verdict === "pass" ? "var(--pass)" : turn.audit.verdict === "fail" ? "var(--fail)" : "var(--caution)";

  return (
    <article style={styles.turnCard}>
      <div style={styles.turnHeader}>
        <div>
          <div style={styles.questionLabel}>Question</div>
          <div style={styles.questionText}>{turn.question}</div>
        </div>
        <div style={{ ...styles.auditBadge, borderColor: verdictColor, color: verdictColor }}>
          Audit: {turn.audit.verdict}
        </div>
      </div>

      <section style={styles.answerSection}>
        <div style={styles.answerSummary}>{turn.answer.summary}</div>

        {turn.answer.findings.map((finding, index) => (
          <div key={`${turn.id}-finding-${index}`} style={styles.findingCard}>
            <div style={styles.findingClaim}>{finding.claim}</div>
            <div style={styles.findingReasoning}>{finding.reasoning}</div>
            <div style={styles.confidencePill}>{finding.confidence_type}</div>
            <CitationBlock citations={finding.citations} />
          </div>
        ))}

        {turn.answer.suggested_changes.length > 0 ? (
          <div style={styles.subsection}>
            <div style={styles.subsectionTitle}>Suggested changes</div>
            {turn.answer.suggested_changes.map((change, index) => (
              <div key={`${turn.id}-change-${index}`} style={styles.changeCard}>
                <div style={styles.findingClaim}>{change.change}</div>
                <div style={styles.findingReasoning}>{change.risk}</div>
                <CitationBlock citations={change.citations} />
              </div>
            ))}
          </div>
        ) : null}

        {turn.answer.open_questions.length > 0 ? (
          <div style={styles.subsection}>
            <div style={styles.subsectionTitle}>Open questions</div>
            {turn.answer.open_questions.map((item, index) => (
              <div key={`${turn.id}-open-${index}`} style={styles.openQuestion}>
                {item}
              </div>
            ))}
          </div>
        ) : null}
      </section>

      <section style={styles.auditSection}>
        <div style={styles.subsectionTitle}>Audit</div>
        <div style={styles.auditSummary}>{turn.audit.summary}</div>
        {turn.audit.claim_reviews.map((review, index) => (
          <div key={`${turn.id}-review-${index}`} style={styles.reviewCard}>
            <div style={styles.findingClaim}>{review.claim}</div>
            <div style={styles.reviewStatus}>{review.status}</div>
            <div style={styles.findingReasoning}>{review.notes}</div>
          </div>
        ))}
        {turn.audit.citation_issues.length > 0 ? (
          <div style={styles.subsection}>
            <div style={styles.subsectionTitle}>Citation issues</div>
            {turn.audit.citation_issues.map((issue, index) => (
              <div key={`${turn.id}-issue-${index}`} style={styles.issueCard}>
                <div style={styles.findingClaim}>
                  {issue.file_path}:{issue.start_line}-{issue.end_line}
                </div>
                <div style={styles.findingReasoning}>{issue.issue}</div>
              </div>
            ))}
          </div>
        ) : null}
      </section>
    </article>
  );
}

function CitationBlock({ citations }: { citations: Citation[] }) {
  if (citations.length === 0) {
    return <div style={styles.noCitation}>No direct citation attached.</div>;
  }
  return (
    <div style={styles.citationList}>
      {citations.map((citation, index) => (
        <div key={`${citation.file_path}-${citation.start_line}-${index}`} style={styles.citationCard}>
          <div style={styles.citationPath}>
            {citation.file_path}:{citation.start_line}-{citation.end_line}
          </div>
          {citation.excerpt ? <pre style={styles.excerpt}>{citation.excerpt}</pre> : null}
        </div>
      ))}
    </div>
  );
}

const styles: Record<string, React.CSSProperties> = {
  page: {
    padding: "32px",
    display: "grid",
    gap: "24px",
    maxWidth: "1440px",
    margin: "0 auto",
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    gap: "24px",
  },
  title: {
    margin: 0,
    fontSize: "40px",
  },
  subtitle: {
    color: "var(--muted)",
    marginTop: "10px",
    maxWidth: "720px",
    lineHeight: 1.5,
  },
  badges: {
    display: "flex",
    gap: "10px",
    flexWrap: "wrap",
    justifyContent: "flex-end",
  },
  badge: {
    border: "1px solid var(--border)",
    padding: "8px 12px",
    borderRadius: "8px",
    background: "var(--panel-alt)",
    color: "var(--muted)",
    fontSize: "14px",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "320px minmax(0, 1fr)",
    gap: "24px",
    alignItems: "start",
  },
  panel: {
    background: "var(--panel)",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "20px",
    display: "grid",
    gap: "18px",
  },
  chatPanel: {
    background: "var(--panel)",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "20px",
    display: "grid",
    gap: "18px",
    minHeight: "70vh",
  },
  sectionTitle: {
    margin: 0,
    fontSize: "20px",
  },
  form: {
    display: "grid",
    gap: "12px",
  },
  label: {
    display: "grid",
    gap: "8px",
    fontSize: "14px",
    color: "var(--muted)",
  },
  input: {
    width: "100%",
    background: "#0d1324",
    color: "var(--text)",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "12px",
  },
  textarea: {
    width: "100%",
    background: "#0d1324",
    color: "var(--text)",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "12px",
    resize: "vertical",
  },
  primaryButton: {
    background: "var(--accent)",
    color: "#041124",
    border: 0,
    borderRadius: "8px",
    padding: "12px 16px",
    fontWeight: 700,
    cursor: "pointer",
  },
  metaBlock: {
    display: "grid",
    gap: "8px",
    background: "var(--panel-alt)",
    border: "1px solid var(--border)",
    padding: "14px",
    borderRadius: "8px",
  },
  metaLabel: {
    color: "var(--muted)",
    fontSize: "13px",
    textTransform: "uppercase",
  },
  metaValue: {
    lineHeight: 1.5,
    overflowWrap: "anywhere",
  },
  turnList: {
    display: "grid",
    gap: "16px",
  },
  emptyState: {
    border: "1px dashed var(--border)",
    borderRadius: "8px",
    padding: "24px",
    color: "var(--muted)",
  },
  errorBox: {
    background: "rgba(255, 109, 109, 0.08)",
    color: "#ffc2c2",
    border: "1px solid rgba(255, 109, 109, 0.4)",
    borderRadius: "8px",
    padding: "12px 14px",
  },
  turnCard: {
    display: "grid",
    gap: "18px",
    background: "var(--panel-alt)",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "18px",
  },
  turnHeader: {
    display: "flex",
    justifyContent: "space-between",
    gap: "16px",
    alignItems: "flex-start",
  },
  questionLabel: {
    fontSize: "13px",
    color: "var(--muted)",
    textTransform: "uppercase",
  },
  questionText: {
    fontSize: "18px",
    lineHeight: 1.5,
  },
  auditBadge: {
    border: "1px solid",
    borderRadius: "999px",
    padding: "6px 10px",
    fontSize: "13px",
    whiteSpace: "nowrap",
  },
  answerSection: {
    display: "grid",
    gap: "14px",
  },
  answerSummary: {
    lineHeight: 1.6,
  },
  findingCard: {
    display: "grid",
    gap: "10px",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "14px",
    background: "#10172b",
  },
  findingClaim: {
    fontWeight: 700,
    lineHeight: 1.5,
  },
  findingReasoning: {
    color: "var(--muted)",
    lineHeight: 1.5,
  },
  confidencePill: {
    display: "inline-flex",
    width: "fit-content",
    border: "1px solid var(--border)",
    borderRadius: "999px",
    padding: "4px 8px",
    fontSize: "12px",
    color: "var(--muted)",
  },
  citationList: {
    display: "grid",
    gap: "10px",
  },
  citationCard: {
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "12px",
    background: "#0c1221",
  },
  citationPath: {
    fontFamily: "monospace",
    fontSize: "13px",
    marginBottom: "8px",
    color: "#b9c9ef",
  },
  excerpt: {
    margin: 0,
    fontFamily: "monospace",
    fontSize: "12px",
    whiteSpace: "pre-wrap",
    color: "#d8e3ff",
  },
  noCitation: {
    fontSize: "13px",
    color: "var(--muted)",
  },
  subsection: {
    display: "grid",
    gap: "10px",
  },
  subsectionTitle: {
    fontWeight: 700,
  },
  changeCard: {
    display: "grid",
    gap: "10px",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "14px",
  },
  openQuestion: {
    padding: "10px 12px",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    color: "var(--muted)",
  },
  auditSection: {
    display: "grid",
    gap: "12px",
    borderTop: "1px solid var(--border)",
    paddingTop: "16px",
  },
  auditSummary: {
    color: "var(--muted)",
    lineHeight: 1.5,
  },
  reviewCard: {
    display: "grid",
    gap: "8px",
    border: "1px solid var(--border)",
    borderRadius: "8px",
    padding: "12px",
  },
  reviewStatus: {
    fontSize: "13px",
    textTransform: "uppercase",
    color: "#b6c7f5",
  },
  issueCard: {
    display: "grid",
    gap: "6px",
    border: "1px solid rgba(247, 185, 85, 0.35)",
    borderRadius: "8px",
    padding: "12px",
  },
};
