import { useCallback, useEffect, useRef, useState } from 'react';
import { API_BASE, api } from './api';
import type { Ball, ChatMessage, LeaderboardEntry, Match } from './types';

const MATCH_ID = 'demo';

export function useLiveMatch() {
  const [match, setMatch] = useState<Match | null>(null);
  const [balls, setBalls] = useState<Ball[]>([]);
  const [chat, setChat] = useState<ChatMessage[]>([]);
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const lastSeqRef = useRef(0);

  const refreshLeaderboard = useCallback(async () => {
    try {
      const result = await api.leaderboard(MATCH_ID);
      setLeaderboard(result.leaderboard);
    } catch {
      // A leaderboard refresh must not disconnect the live score feed.
    }
  }, []);

  useEffect(() => {
    let active = true;
    let socket: WebSocket | null = null;
    let reconnectTimer: number | undefined;
    let retryDelay = 1000;

    const loadInitialState = async () => {
      try {
        const [matchesResult, ballsResult, chatResult, leaderboardResult] = await Promise.all([
          api.matches(),
          api.balls(MATCH_ID, 0, 50),
          api.chatHistory(MATCH_ID),
          api.leaderboard(MATCH_ID),
        ]);
        if (!active) return;
        const currentMatch = matchesResult.find((item) => item.id === MATCH_ID) || null;
        if (!currentMatch) throw new Error('The demo match is not available.');
        setMatch(currentMatch);
        setBalls(ballsResult.balls);
        setChat(chatResult.messages);
        setLeaderboard(leaderboardResult.leaderboard);
        lastSeqRef.current = ballsResult.balls.reduce((max, ball) => Math.max(max, ball.seq), 0);
        setError('');
        setLoading(false);
        connect();
      } catch (cause) {
        if (!active) return;
        setError(cause instanceof Error ? cause.message : 'Unable to load match data.');
        setLoading(false);
        reconnectTimer = window.setTimeout(loadInitialState, 3000);
      }
    };

    const handleMessage = (raw: MessageEvent<string>) => {
      try {
        const event = JSON.parse(raw.data) as Record<string, unknown>;
        if (event.type === 'ball') {
          const ball = event as unknown as Ball & { type: string };
          if (ball.seq <= lastSeqRef.current) return;
          lastSeqRef.current = ball.seq;
          setBalls((previous) => [...previous.filter((item) => item.seq !== ball.seq), ball].slice(-60));
          if (ball.scoreboard) {
            setMatch((previous) => previous ? {
              ...previous,
              innings_runs: ball.scoreboard!.runs,
              innings_wickets: ball.scoreboard!.wickets,
              innings_legal_balls: ball.scoreboard!.legal_balls,
              overs: ball.scoreboard!.overs,
              run_rate: ball.scoreboard!.run_rate,
              current_cycle: ball.cycle,
              current_innings: ball.innings,
            } : previous);
          }
          if (ball.innings_complete || (ball.legal && ball.scoreboard && ball.scoreboard.legal_balls % 6 === 0)) {
            void refreshLeaderboard();
          }
        } else if (event.type === 'commentary') {
          const seq = Number(event.seq);
          const commentary = String(event.commentary || '');
          setBalls((previous) => previous.map((ball) => ball.seq === seq ? { ...ball, commentary } : ball));
        } else if (event.type === 'chat') {
          const message = event.message as ChatMessage;
          setChat((previous) => previous.some((item) => item.id === message.id)
            ? previous : [...previous, message].slice(-60));
        }
      } catch {
        // Ignore malformed frames; the next reconnect replays from the last valid sequence.
      }
    };

    function connect() {
      if (!active) return;
      const websocketBase = API_BASE.replace(/^http:/, 'ws:').replace(/^https:/, 'wss:');
      socket = new WebSocket(`${websocketBase}/ws?matchId=${MATCH_ID}&since=${lastSeqRef.current}`);
      socket.onopen = () => {
        retryDelay = 1000;
        setConnected(true);
        setError('');
        // Refresh the current window so commentary generated during a disconnect is not missed.
        void api.balls(MATCH_ID, Math.max(0, lastSeqRef.current - 60), 60)
          .then((result) => {
            const storedBySeq = new Map(result.balls.map((ball) => [ball.seq, ball] as const));
            setBalls((previous) => previous.map((ball) => {
              const stored = storedBySeq.get(ball.seq);
              return stored && stored.commentary ? { ...ball, commentary: stored.commentary } : ball;
            }));
          })
          .catch(() => undefined);
        const sequenceAtRefresh = lastSeqRef.current;
        void api.matches().then((items) => {
          const current = items.find((item) => item.id === MATCH_ID);
          if (current && lastSeqRef.current === sequenceAtRefresh) setMatch(current);
        }).catch(() => undefined);
      };
      socket.onmessage = handleMessage;
      socket.onerror = () => socket?.close();
      socket.onclose = () => {
        setConnected(false);
        if (!active) return;
        reconnectTimer = window.setTimeout(connect, retryDelay);
        retryDelay = Math.min(retryDelay * 2, 10000);
      };
    }

    void loadInitialState();
    return () => {
      active = false;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [refreshLeaderboard]);

  const refreshMatch = useCallback(async () => {
    const matches = await api.matches();
    setMatch(matches.find((item) => item.id === MATCH_ID) || null);
  }, []);

  const refreshChat = useCallback(async () => {
    const result = await api.chatHistory(MATCH_ID);
    setChat(result.messages);
  }, []);

  return {
    match, balls, chat, leaderboard, connected, loading, error,
    refreshLeaderboard, refreshMatch, refreshChat,
  };
}
