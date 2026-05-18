export interface Risk {
  risk_type: string;
  severity: string;
  title: string;
  evidence: string;
  recommended_action: string;
  affected_units?: string[];
  affected_buildings?: string[];
}

