import { useEffect, useState, type FormEvent } from 'react';
import { api } from './api';
import { useLiveMatch } from './useLiveMatch';
import type { User } from './types';

const MATCH_ID = 'demo';

type AuthMode = 'login' | 'signup';

function AuthPanel({
  token,
  user,
  onAuthenticated,
  onLogout,
}: {
  token: string;
  user: User | null;
  onAuthenticated: (nextToken: string, nextUser: User) => void;
  onLogout: () => void;
}) {
  const [mode, setMode] = useState<AuthMode>('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [name, setName] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setMessage('');
    try {
      const result = mode === 'signup'
        ? await api.signup({ email, password, name })
        : await api.login({ email, password });
      onAuthenticated(result.token, result.user);
      setMessage(`Welcome, ${result.user.name}.`);
      setPassword('');
    } catch (cause) {
      setMessage(cause instanceof Error ? cause.message : 'Authentication failed.');
    } finally {
      setBusy(false);
    }
  }

  if (token && user) {
    return (
      <section className="panel auth-panel" aria-label="Account">
        <div className="account-line">
          <div className="avatar" aria-hidden="true">{user.name.slice(0, 1).toUpperCase()}</div>
          <div className="account-copy">
            <strong>{user.name}</strong>
            <span>{user.role === 'admin' ? 'Match administrator' : 'Fan account'}</span>
          </div>
          <button className="button button-quiet button-small" onClick={onLogout}>Log out</button>
        </div>
      </section>
    );
  }

  return (
    <section className="panel auth-panel" aria-labelledby="auth-heading">
      <div className="section-heading">
        <div>
          <p className="eyebrow">JOIN THE CROWD</p>
          <h2 id="auth-heading">Your match-day account</h2>
        </div>
      </div>
      <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
        <button className={mode === 'login' ? 'tab active' : 'tab'} onClick={() => setMode('login')} role="tab" aria-selected={mode === 'login'}>Log in</button>
        <button className={mode === 'signup' ? 'tab active' : 'tab'} onClick={() => setMode('signup')} role="tab" aria-selected={mode === 'signup'}>Create account</button>
      </div>
      <form className="stack-form" onSubmit={submit}>
        {mode === 'signup' && (
          <label>
            Display name
            <input value={name} onChange={(event) => setName(event.target.value)} autoComplete="name" required minLength={1} maxLength={80} placeholder="How fans will see you" />
          </label>
        )}
        <label>
          Email address
          <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} autoComplete="email" required placeholder="you@example.com" />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required minLength={mode === 'signup' ? 8 : 1} placeholder={mode === 'signup' ? 'At least 8 characters' : 'Your password'} />
        </label>
        <button className="button button-primary button-full" disabled={busy} type="submit">
          {busy ? 'Please wait…' : mode === 'signup' ? 'Create fan account' : 'Log in'}
        </button>
      </form>
      {message && <p className="inline-message" role="status">{message}</p>}
      <p className="muted tiny">A fan account is required to predict and post in chat. The match and Ask the Match are viewable without signing in.</p>
    </section>
  );
}

function Scoreboard({ match, connected }: { match: NonNullable<ReturnType<typeof useLiveMatch>['match']>; connected: boolean }) {
  const battingTeam = match.current_innings === 1 ? match.home_team : match.away_team;
  return (
    <section className="score-hero" aria-label="Live score" aria-live="polite">
      <div className="score-topline">
        <span className="live-pill"><span className="pulse-dot" /> LIVE DEMO MATCH</span>
        <span className={connected ? 'connection connected' : 'connection'}>
          <span className="connection-dot" /> {connected ? 'Live connection' : 'Reconnecting'}
        </span>
      </div>
      <div className="match-title-row">
        <div>
          <p className="eyebrow">{match.title} <span className="cycle-tag">CYCLE {match.current_cycle}</span></p>
          <h1>{match.home_team} <span className="versus">vs</span> {match.away_team}</h1>
          <p className="innings-label">{battingTeam} batting · Innings {match.current_innings}</p>
        </div>
        <div className="cricket-mark" aria-hidden="true"><span>🏏</span></div>
      </div>
      <div className="score-main">
        <div className="score-number">{match.innings_runs}<span className="wicket-count">/{match.innings_wickets}</span></div>
        <div className="score-side">
          <div><span>OVERS</span><strong>{match.overs}</strong></div>
          <div><span>RUN RATE</span><strong>{match.run_rate.toFixed(2)}</strong></div>
          <div><span>LAST BALL ID</span><strong>#{match.last_seq}</strong></div>
        </div>
      </div>
      <div className="score-bottomline">
        <span>Legal deliveries only count towards overs</span>
        <span>Always-live synthetic feed</span>
      </div>
    </section>
  );
}

function BallFeed({ balls, loading }: { balls: ReturnType<typeof useLiveMatch>['balls']; loading: boolean }) {
  return (
    <section className="panel feed-panel" aria-labelledby="feed-heading">
      <div className="section-heading">
        <div><p className="eyebrow">THE ACTION, DELIVERY BY DELIVERY</p><h2 id="feed-heading">Ball-by-ball</h2></div>
        <span className="count-chip">{balls.length} recent</span>
      </div>
      {loading ? <p className="empty-state">Loading the live feed…</p> : balls.length === 0 ? (
        <p className="empty-state">Waiting for the first delivery.</p>
      ) : (
        <ol className="ball-list" aria-label="Recent deliveries">
          {[...balls].reverse().map((ball) => (
            <li className="ball-row" key={ball.seq}>
              <div className="ball-index">{ball.over}.{ball.ball}</div>
              <div className="ball-detail">
                <div className="ball-meta"><strong>{ball.batter}</strong><span>vs {ball.bowler}</span></div>
                <p>{ball.commentary || (ball.wicket ? 'Wicket recorded — generating commentary…' : 'Generating AI commentary…')}</p>
                <span className="ball-id">DELIVERY #{ball.seq}{ball.extra_type ? ` · ${ball.extra_type.replace('_', ' ').toUpperCase()}` : ''}</span>
              </div>
              <div className={ball.wicket ? 'ball-outcome wicket' : ball.total_runs >= 4 ? 'ball-outcome boundary' : 'ball-outcome'}>
                {ball.wicket ? 'W' : ball.total_runs === 0 ? '·' : `+${ball.total_runs}`}
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

function PredictionPanel({
  match,
  token,
  user,
  onScored,
}: {
  match: NonNullable<ReturnType<typeof useLiveMatch>['match']>;
  token: string;
  user: User | null;
  onScored: () => void;
}) {
  const [bucket, setBucket] = useState('6-10');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !user) {
      setError(true);
      setMessage('Log in to submit a prediction.');
      return;
    }
    setBusy(true);
    setMessage('');
    try {
      await api.predict(MATCH_ID, {
        innings: match.current_innings,
        over: match.next_prediction_over,
        bucket,
      }, token);
      setError(false);
      setMessage(`Prediction locked for over ${match.next_prediction_over}. Good luck!`);
      onScored();
    } catch (cause) {
      setError(true);
      setMessage(cause instanceof Error ? cause.message : 'Could not submit prediction.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel prediction-panel" aria-labelledby="prediction-heading">
      <div className="section-heading">
        <div><p className="eyebrow">CALL THE NEXT OVER</p><h2 id="prediction-heading">Over predictor</h2></div>
        <span className="points-chip">10 PTS</span>
      </div>
      <p className="panel-copy">Predict total runs for innings {match.current_innings}, over <strong>{match.next_prediction_over}</strong>. Your pick locks as soon as that over starts.</p>
      <form onSubmit={submit}>
        <div className="bucket-options" role="radiogroup" aria-label="Next over runs bucket">
          {['0-5', '6-10', '11+'].map((option) => (
            <button
              key={option}
              type="button"
              role="radio"
              aria-checked={bucket === option}
              className={bucket === option ? 'bucket-option selected' : 'bucket-option'}
              onClick={() => setBucket(option)}
            >
              <strong>{option}</strong><span>{option === '0-5' ? 'Quiet over' : option === '6-10' ? 'Steady over' : 'Big over'}</span>
            </button>
          ))}
        </div>
        <button className="button button-primary button-full" type="submit" disabled={busy}>
          {busy ? 'Submitting…' : user ? `Predict over ${match.next_prediction_over}` : 'Log in to predict'}
        </button>
      </form>
      <p className={error ? 'inline-message error-text' : 'inline-message'} role="status">{message || '10 points for the exact bucket · 3 points for an adjacent bucket.'}</p>
    </section>
  );
}

function Leaderboard({ entries }: { entries: ReturnType<typeof useLiveMatch>['leaderboard'] }) {
  return (
    <section className="panel leaderboard-panel" aria-labelledby="leaderboard-heading">
      <div className="section-heading">
        <div><p className="eyebrow">FAN COMPETITION</p><h2 id="leaderboard-heading">Leaderboard</h2></div>
        <span className="count-chip">TOP FANS</span>
      </div>
      {entries.length === 0 ? <p className="empty-state">Make the first prediction to enter the leaderboard.</p> : (
        <ol className="leader-list">
          {entries.slice(0, 8).map((entry, index) => (
            <li key={entry.user_id} className="leader-row">
              <span className={`rank rank-${index + 1}`}>{index + 1}</span>
              <div className="leader-name"><strong>{entry.name}</strong><span>{entry.exact_hits} exact · {entry.predictions} picks</span></div>
              <strong className="leader-points">{entry.points}<small> pts</small></strong>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}

function FanChat({
  chat,
  token,
  user,
}: {
  chat: ReturnType<typeof useLiveMatch>['chat'];
  token: string;
  user: User | null;
}) {
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const [error, setError] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token || !user) {
      setError(true);
      setMessage('Log in to join the fan chat.');
      return;
    }
    if (!text.trim()) return;
    setBusy(true);
    setMessage('');
    try {
      await api.sendChat(MATCH_ID, text.trim(), token);
      setText('');
      setError(false);
    } catch (cause) {
      setError(true);
      setMessage(cause instanceof Error ? cause.message : 'Message could not be sent.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel chat-panel" aria-labelledby="chat-heading">
      <div className="section-heading">
        <div><p className="eyebrow">THE STANDS ARE OPEN</p><h2 id="chat-heading">Fan chat</h2></div>
        <span className="moderation-chip">AI MODERATED</span>
      </div>
      <div className="chat-stream" aria-live="polite" aria-label="Live fan messages">
        {chat.length === 0 ? <p className="empty-state">No messages yet. Start the match-day conversation.</p> : chat.slice(-25).map((item) => (
          <article className="chat-message" key={item.id}>
            <span className="chat-avatar" aria-hidden="true">{item.user_name.slice(0, 1).toUpperCase()}</span>
            <div><strong>{item.user_name}</strong><p>{item.text}</p></div>
          </article>
        ))}
      </div>
      <form className="chat-compose" onSubmit={submit}>
        <label className="sr-only" htmlFor="chat-input">Write a fan chat message</label>
        <input id="chat-input" value={text} onChange={(event) => setText(event.target.value)} maxLength={500} placeholder={user ? 'Share your match take…' : 'Log in to chat…'} />
        <button className="button button-primary" type="submit" disabled={busy || !text.trim()} aria-label="Send chat message">{busy ? '…' : 'Send'}</button>
      </form>
      <p className={error ? 'inline-message error-text' : 'inline-message'} role="status">{message || '5 messages per 10 seconds · Abusive messages are blocked.'}</p>
    </section>
  );
}

function AskMatch() {
  const [question, setQuestion] = useState('Who is the top scorer?');
  const [answer, setAnswer] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError('');
    setAnswer('');
    try {
      const result = await api.ask(MATCH_ID, question);
      setAnswer(result.answer);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : 'Ask the Match is unavailable.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="panel ask-panel" aria-labelledby="ask-heading">
      <div className="section-heading">
        <div><p className="eyebrow">ASK THE LIVE DATA</p><h2 id="ask-heading">Ask the match</h2></div>
        <span className="ai-sparkle" aria-hidden="true">✳</span>
      </div>
      <form className="ask-form" onSubmit={submit}>
        <label className="sr-only" htmlFor="ask-input">Ask a question about this match</label>
        <input id="ask-input" value={question} onChange={(event) => setQuestion(event.target.value)} maxLength={500} required minLength={3} />
        <button className="button button-dark" type="submit" disabled={busy}>{busy ? 'Thinking…' : 'Ask'}</button>
      </form>
      <div className="answer-box" aria-live="polite">
        {error ? <p className="error-text">{error}</p> : answer ? <p>{answer}</p> : <p className="muted">Try “What is the current score?”, “Who is the top scorer?” or “What happened on the last ball?”</p>}
      </div>
      <p className="tiny muted">Answers are grounded in stored deliveries. Questions the match data cannot answer are declined.</p>
    </section>
  );
}

export default function App() {
  const live = useLiveMatch();
  const [token, setToken] = useState(() => localStorage.getItem('krikbuzz_token') || '');
  const [user, setUser] = useState<User | null>(null);
  const [authLoading, setAuthLoading] = useState(Boolean(token));
  const [adminMessage, setAdminMessage] = useState('');

  useEffect(() => {
    if (!token) {
      setUser(null);
      setAuthLoading(false);
      return;
    }
    let active = true;
    setAuthLoading(true);
    api.me(token)
      .then((currentUser) => { if (active) setUser(currentUser); })
      .catch(() => {
        localStorage.removeItem('krikbuzz_token');
        if (active) { setToken(''); setUser(null); }
      })
      .finally(() => { if (active) setAuthLoading(false); });
    return () => { active = false; };
  }, [token]);

  function authenticated(nextToken: string, nextUser: User) {
    localStorage.setItem('krikbuzz_token', nextToken);
    setToken(nextToken);
    setUser(nextUser);
  }

  function logout() {
    localStorage.removeItem('krikbuzz_token');
    setToken('');
    setUser(null);
  }

  async function simulateBall() {
    if (!token) return;
    setAdminMessage('');
    try {
      await api.simulate(MATCH_ID, token);
      setAdminMessage('A manual demo delivery was emitted.');
      await live.refreshMatch();
    } catch (cause) {
      setAdminMessage(cause instanceof Error ? cause.message : 'Simulation request failed.');
    }
  }

  return (
    <div className="app-shell">
      <header className="site-header">
        <a className="brand" href="#top" aria-label="Krikbuzz Live home">
          <span className="brand-icon" aria-hidden="true">K</span>
          <span>KRIKBUZZ <em>LIVE</em></span>
        </a>
        <nav className="header-nav" aria-label="Main navigation">
          <a href="#score">Match centre</a>
          <a href="#predictions">Predictions</a>
          <a href="#community">Community</a>
        </nav>
        <div className="header-account">
          {authLoading ? <span className="muted tiny">Checking account…</span> : user ? <span className="user-chip">{user.name}</span> : <a className="button button-outline button-small" href="#account">Sign in</a>}
        </div>
      </header>

      <main id="top" className="page-container">
        <div className="intro-row">
          <div><p className="eyebrow">EVERY BALL. EVERY FAN. ONE LIVE SCREEN.</p><h1 className="page-title">The match is <span>always on.</span></h1></div>
          <p className="intro-copy">Live scores, instant ball updates, fan predictions and match-aware AI — all in one place.</p>
        </div>

        {live.error && <div className="notice notice-error" role="alert">{live.error} The live connection will retry automatically.</div>}
        {live.loading || !live.match ? (
          <section className="loading-card" aria-live="polite"><span className="spinner" /> Loading the demo match centre…</section>
        ) : (
          <>
            <div id="score"><Scoreboard match={live.match} connected={live.connected} /></div>
            <div className="dashboard-grid">
              <div className="main-column">
                <BallFeed balls={live.balls} loading={live.loading} />
                <div id="predictions"><PredictionPanel match={live.match} token={token} user={user} onScored={live.refreshLeaderboard} /></div>
              </div>
              <aside className="side-column">
                <AskMatch />
                <Leaderboard entries={live.leaderboard} />
                {user?.role === 'admin' && (
                  <section className="panel admin-panel">
                    <div className="section-heading"><div><p className="eyebrow">ADMIN CONTROL</p><h2>Simulator</h2></div><span className="admin-chip">ADMIN</span></div>
                    <p className="panel-copy">The background simulator is already running. Use this control to emit one extra delivery manually.</p>
                    <button className="button button-outline button-full" onClick={simulateBall}>Emit one demo ball</button>
                    {adminMessage && <p className="inline-message" role="status">{adminMessage}</p>}
                  </section>
                )}
                <div id="account"><AuthPanel token={token} user={user} onAuthenticated={authenticated} onLogout={logout} /></div>
              </aside>
            </div>
            <div id="community" className="community-grid">
              <FanChat chat={live.chat} token={token} user={user} />
              <section className="panel match-rules-panel">
                <p className="eyebrow">HOW KRICKBUZZ WORKS</p>
                <h2>Built for the full match-day loop.</h2>
                <div className="rule-item"><span>01</span><div><strong>Follow every delivery</strong><p>Sequence-numbered balls are replayed after reconnects, so the feed catches up in order.</p></div></div>
                <div className="rule-item"><span>02</span><div><strong>Predict before the over</strong><p>One pick per fan for the next unstarted over. Exact bucket earns 10 points; adjacent earns 3.</p></div></div>
                <div className="rule-item"><span>03</span><div><strong>Ask from match facts</strong><p>AI classifies your question; answers are calculated from stored deliveries, not invented.</p></div></div>
              </section>
            </div>
          </>
        )}
      </main>

      <footer className="site-footer">
        <span className="brand brand-footer"><span className="brand-icon">K</span><span>KRIKBUZZ <em>LIVE</em></span></span>
        <span>Demo match data is simulated for this project.</span>
        <a href="#top">Back to top ↑</a>
      </footer>
    </div>
  );
}
