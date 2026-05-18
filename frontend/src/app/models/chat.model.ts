export interface Source {
  source_file: string;
  report_date: string;
  property_id?: string;
  property_name: string;
  chunk_index?: number;
  snippet: string;
  score?: number;
}

export interface ChatResponse {
  answer?: string;
  update?: string;
  sources: Source[];
  confidence: string;
  tool_calls: string[];
  metrics_used: Record<string, unknown>;
  planner_type?: string;
  selected_tools?: string[];
  executed_tools?: string[];
  fallback_used?: boolean;
}
