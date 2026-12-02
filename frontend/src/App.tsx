import { useEffect, useRef, useState } from "react";
import { api, type CheckResult, type CheckSummary, type Stats, type Verdict } from "./api";
import { FLAG_ICONS, Icon } from "./components/Icon";
import { HighlightedMessage } from "./components/HighlightedMessage";
import { RiskGauge } from "./components/RiskGauge";

const VERDICT_TEXT: Record<Verdict, { badge: string; title: string; advice: string; icon: string }> = {
  likely_scam: {
    badge: "High risk",
    title: "This looks like a scam",
    advice:
      "Don't click links, call numbers, or send money or codes. Contact the company through its official website or app instead.",
    icon: "shieldAlert",
  },
  suspicious: {
    badge: "Medium risk",
    title: "Be careful with this one",
    advice: "Some signs look risky. Check with the sender through a channel you already trust before you act.",
    icon: "alert",
  },
  likely_safe: {
    badge: "Low risk",
    title: "This looks safe",
    advice: "No strong scam signs found. Still, never share passwords or one-time codes with anyone.",
    icon: "shieldCheck",
  },
};

const EXAMPLES = [
  {
    label: "Fake bank alert",
    text: "URGENT: Your bank account has been suspended. Verify your identity at bit.ly/secure-bank within 24 hours.",
  },
  {
    label: "Prize scam",
    text: "Congratulations! You've won a $500 Walmart gift card. Reply YES to claim your prize now.",
  },
  { label: "Text from family", text: "Hi mum, I'm running 10 minutes late, save me some dinner please x" },
];

const TIPS = [
  { icon: "clock", title: "Pressure to act fast", body: "Real companies rarely demand action within minutes or hours." },
  { icon: "link", title: "Links you didn't ask for", body: "Go to the official app or website yourself instead of tapping a link." },
  { icon: "lock", title: "Requests for codes", body: "Nobody legitimate will ask for your one-time code or password." },
  { icon: "card", title: "Unusual payment methods", body: "Gift cards, crypto and wire transfers are scammers' favourites." },
];

const MAX_CHARS = 5000;

function timeAgo(iso: string): string {
  const seconds = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (seconds < 60) return "just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)} min ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)} h ago`;
  return `${Math.floor(seconds / 86400)} d ago`;
}

export default function App() {
  const [text, setText] = useState("");
  const [checkedText, setCheckedText] = useState("");
  const [result, setResult] = useState<CheckResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<"scam" | "safe" | null>(null);
  const [recent, setRecent] = useState<CheckSummary[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const resultRef = useRef<HTMLElement>(null);

  const refresh = () => {
    api.recent().then(setRecent).catch(() => {});
    api.stats().then(setStats).catch(() => {});
  };
  useEffect(refresh, []);

  async function runCheck() {
    const message = text.trim();
    if (!message || loading) return;
    setLoading(true);
    setError(null);
    setFeedback(null);
    try {
      setResult(await api.check(message));
      setCheckedText(message);
      refresh();
      setTimeout(() => resultRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
    } catch (err) {
      setError(
        err instanceof TypeError
          ? "Can't reach the server. Is the backend running?"
          : (err as Error).message,
      );
      setResult(null);
    } finally {
      setLoading(false);
    }
  }

  async function sendFeedback(isScam: boolean) {
    if (!result) return;
    try {
      await api.feedback(result.id, isScam);
      setFeedback(isScam ? "scam" : "safe");
      refresh();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  async function pasteFromClipboard() {
    try {
      setText((await navigator.clipboard.readText()).slice(0, MAX_CHARS));
    } catch {
      setError("Your browser blocked clipboard access. Paste with Ctrl+V instead.");
    }
  }

  const verdict = result ? VERDICT_TEXT[result.verdict] : null;
  const metrics = stats?.model_metrics as Record<string, number> | null | undefined;

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo"><Icon name="shield" size={18} /></span>
          Scam Check
        </div>
        <a className="topbar-link" href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer">
          <Icon name="code" size={16} /> API docs
        </a>
      </header>

      <section className="hero">
        <span className="eyebrow"><Icon name="sparkle" size={14} /> Machine-learning powered</span>
        <h1>Is this message a scam?</h1>
        <p>Paste a text or email you're unsure about. You'll get a risk score, the warning signs, and what to do next, in seconds.</p>
      </section>

      <main className="content">
        <form
          className="card composer"
          onSubmit={(e) => {
            e.preventDefault();
            runCheck();
          }}
        >
          <div className="composer-field">
            <label htmlFor="msg" className="sr-only">Message to check</label>
            <textarea
              id="msg"
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) runCheck();
              }}
              placeholder="Paste the suspicious message here…"
              rows={5}
              maxLength={MAX_CHARS}
            />
            <div className="composer-tools">
              <button type="button" className="ghost" onClick={pasteFromClipboard}>
                <Icon name="clipboard" size={16} /> Paste
              </button>
              {text && (
                <button type="button" className="ghost" onClick={() => setText("")}>
                  <Icon name="x" size={16} /> Clear
                </button>
              )}
              <span className="char-count">{text.length.toLocaleString()} / {MAX_CHARS.toLocaleString()}</span>
            </div>
          </div>

          <div className="composer-footer">
            <div className="examples">
              <span>Try an example:</span>
              {EXAMPLES.map((ex) => (
                <button type="button" key={ex.label} className="chip-button" onClick={() => setText(ex.text)}>
                  {ex.label}
                </button>
              ))}
            </div>
            <button type="submit" className="primary" disabled={loading || !text.trim()}>
              {loading ? <span className="spinner" aria-hidden /> : <Icon name="shieldCheck" size={18} />}
              {loading ? "Checking…" : "Check message"}
            </button>
          </div>
          {error && (
            <p className="error" role="alert"><Icon name="alert" size={16} /> {error}</p>
          )}
        </form>

        {result && verdict && (
          <section ref={resultRef} className={`card result ${result.verdict}`} aria-live="polite">
            <div className="result-top">
              <RiskGauge probability={result.probability} verdict={result.verdict} />
              <div className="result-summary">
                <span className="badge"><Icon name={verdict.icon} size={14} /> {verdict.badge}</span>
                <h2>{verdict.title}</h2>
                <p>{verdict.advice}</p>
              </div>
            </div>

            <div className="result-section">
              <h3>Your message</h3>
              <HighlightedMessage
                text={checkedText}
                terms={result.suspicious_terms}
                evidence={result.red_flags.map((f) => f.evidence)}
              />
              {(result.red_flags.length > 0 || result.suspicious_terms.length > 0) && (
                <div className="legend">
                  {result.red_flags.length > 0 && <span><mark className="flag">text</mark> warning sign</span>}
                  {result.suspicious_terms.length > 0 && <span><mark className="term">text</mark> word the model found suspicious</span>}
                </div>
              )}
            </div>

            {result.red_flags.length > 0 && (
              <div className="result-section">
                <h3>Warning signs found ({result.red_flags.length})</h3>
                <ul className="flags">
                  {result.red_flags.map((f) => (
                    <li key={f.code}>
                      <span className="flag-icon"><Icon name={FLAG_ICONS[f.code] ?? "alert"} size={18} /></span>
                      <div>
                        <strong>{f.label}</strong>
                        <code>{f.evidence}</code>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            <div className="feedback">
              {feedback ? (
                <span className="feedback-thanks">
                  <Icon name="check" size={18} /> Thanks! Your answer helps train the next version of the model.
                </span>
              ) : (
                <>
                  <span>Was this actually a scam?</span>
                  <div className="feedback-buttons">
                    <button className="outline" onClick={() => sendFeedback(true)}>Yes, it's a scam</button>
                    <button className="outline" onClick={() => sendFeedback(false)}>No, it's fine</button>
                  </div>
                </>
              )}
            </div>
          </section>
        )}

        <section className="kpis" aria-label="Statistics">
          <div className="kpi">
            <span className="kpi-label">Messages checked</span>
            <span className="kpi-value">{stats?.total_checks ?? "–"}</span>
          </div>
          <div className="kpi">
            <span className="kpi-label">Flagged as scam</span>
            <span className="kpi-value">{stats?.flagged_as_scam ?? "–"}</span>
          </div>
          <div className="kpi">
            <span className="kpi-label">Model accuracy</span>
            <span className="kpi-value">{metrics?.accuracy != null ? `${(metrics.accuracy * 100).toFixed(1)}%` : "–"}</span>
          </div>
          <div className="kpi">
            <span className="kpi-label">Agrees with users</span>
            <span className="kpi-value">
              {stats?.feedback_agreement != null ? `${Math.round(stats.feedback_agreement * 100)}%` : "–"}
            </span>
            <span className="kpi-sub">{stats ? `${stats.feedback_count} answers` : ""}</span>
          </div>
        </section>

        <div className="two-col">
          <section className="card">
            <h3 className="card-title"><Icon name="history" size={18} /> Recent checks</h3>
            {recent.length === 0 ? (
              <p className="empty">Nothing checked yet. Paste a message above to get started.</p>
            ) : (
              <ul className="recent">
                {recent.map((c) => (
                  <li key={c.id}>
                    <span className={`pill ${c.verdict}`}>{Math.round(c.probability * 100)}%</span>
                    <span className="clip" title={c.text}>{c.text}</span>
                    <span className="when">{timeAgo(c.created_at)}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="card">
            <h3 className="card-title"><Icon name="book" size={18} /> How to spot a scam</h3>
            <ul className="tips">
              {TIPS.map((t) => (
                <li key={t.title}>
                  <span className="tip-icon"><Icon name={t.icon} size={18} /></span>
                  <div>
                    <strong>{t.title}</strong>
                    <p>{t.body}</p>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </main>

      <footer className="footer">
        Scam Check gives an estimate, not a guarantee. When in doubt, contact the organization directly using details you already trust.
      </footer>
    </div>
  );
}
