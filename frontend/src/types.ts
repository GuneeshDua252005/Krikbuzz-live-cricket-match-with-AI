export type User = {
  id: number;
  email: string;
  name: string;
  role: 'fan' | 'admin';
  created_at?: string;
};

export type Match = {
  id: string;
  title: string;
  home_team: string;
  away_team: string;
  status: string;
  current_cycle: number;
  current_innings: number;
  innings_runs: number;
  innings_wickets: number;
  innings_legal_balls: number;
  overs: string;
  run_rate: number;
  next_prediction_over: number;
  last_seq: number;
};

export type Ball = {
  match_id: string;
  seq: number;
  cycle: number;
  innings: number;
  over: number;
  ball: number;
  batter: string;
  bowler: string;
  batter_runs: number;
  extra_runs: number;
  total_runs: number;
  extra_type?: string | null;
  legal: boolean;
  wicket: boolean;
  wicket_type?: string | null;
  commentary: string;
  innings_complete?: boolean;
  created_at: string;
  scoreboard?: {
    runs: number;
    wickets: number;
    legal_balls: number;
    overs: string;
    run_rate: number;
  };
};

export type ChatMessage = {
  id: number;
  match_id: string;
  user_id: number;
  user_name: string;
  text: string;
  created_at: string;
};

export type LeaderboardEntry = {
  user_id: number;
  name: string;
  points: number;
  predictions: number;
  exact_hits: number;
};

export type AuthResponse = { token: string; user: User };
