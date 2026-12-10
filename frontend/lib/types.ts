export type UserRole = "user" | "admin";

export interface AuthUser {
  id: string;
  email: string;
  name: string;
  role: UserRole;
}

export interface VisionAnalysis {
  category: string;
  colour?: string | null;
  brand?: string | null;
  ocr_text?: string | null;
  distinctive_features: string[];
  confidence: number;
  cached?: boolean;
  source?: string;
  image_url?: string | null;
}

export type AgentStatus = "completed" | "running" | "waiting" | "locked";

export interface AgentStep {
  name: string;
  description: string;
  status: AgentStatus;
}

export interface ReportItem {
  id: string;
  user_id: string;
  type: "lost" | "found";
  category: string;
  colour?: string | null;
  brand?: string | null;
  ocr_text?: string | null;
  distinctive_features: string[];
  description?: string | null;
  image_url?: string | null;
  zone: string;
  lat?: number | null;
  lng?: number | null;
  event_time: string;
  status: string;
  gemini_analysis: Record<string, unknown>;
  has_private_clues?: boolean;
  matched_match_id?: string | null;
  private_details?: Record<string, unknown>;
  created_at?: string;
}

export interface ScoreBreakdown {
  image: number;
  text: number;
  location: number;
  time: number;
  features: number;
  category_brand: number;
}

export interface MapPoint {
  lat: number;
  lng: number;
  label: string;
  zone?: string | null;
}

export interface LocationIntelligence {
  lost_zone: string;
  found_zone: string;
  distance_m: number;
  time_gap_minutes: number;
  plausibility: string;
  pickup_desk: MapPoint;
  lost_point: MapPoint;
  found_point: MapPoint;
}

export interface MatchSummary {
  id: string;
  lost_report_id: string;
  found_report_id: string;
  score: number;
  label: string;
  breakdown: ScoreBreakdown;
  explanation?: string | null;
  status: string;
  created_at?: string;
}

export interface MatchDetail extends MatchSummary {
  lost_report: ReportItem;
  found_report: ReportItem;
  location_intelligence: LocationIntelligence;
  agent_timeline: AgentStep[];
  verification_passed: boolean;
  handover_token?: string | null;
}

export interface VerificationQuestion {
  index: number;
  question: string;
  hint?: string | null;
}

export interface VerificationStart {
  match_id: string;
  questions: VerificationQuestion[];
  attempts: number;
  passed: boolean;
  score: number;
  required_score: number;
  handover_token?: string | null;
}

export interface VerificationResult {
  match_id: string;
  score: number;
  total: number;
  passed: boolean;
  attempts: number;
  feedback: string[];
  handover_token?: string | null;
  pickup_desk?: string | null;
}

export interface HandoverStatus {
  id: string;
  match_id: string;
  token: string;
  desk: string;
  expires_at: string;
  expires_in_seconds: number;
  valid: boolean;
  scanned_at?: string | null;
  match_status: string;
  item_summary?: string | null;
  qr_image_url: string;
}

export interface AdminMatchRow extends MatchSummary {
  item_title?: string;
  lost_zone?: string;
  found_zone?: string;
}

export interface MatchNote {
  id: string;
  match_id: string;
  author_role: string;
  message: string;
  created_at: string;
}

export interface AdminOverview {
  stats: {
    total_reports: number;
    open_reports: number;
    matched_count: number;
    verified_count: number;
    returned_count: number;
    avg_match_score: number;
    admin_name: string;
  };
  reports: ReportItem[];
  matches: AdminMatchRow[];
  handovers: Array<{
    id: string;
    match_id: string;
    desk: string;
    expires_at: string;
    scanned_at?: string | null;
  }>;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  match_id?: string;
  title: string;
  body: string;
  read: boolean;
  created_at: string;
}

export interface AIStatus {
  gemini_configured: boolean;
  masked_key: string;
  active_model: string;
  embedding_model: string;
  can_configure_in_ui: boolean;
  capabilities: string[];
}

export interface SemanticSearchResult {
  report: ReportItem;
  relevance: number;
  method: string;
}

