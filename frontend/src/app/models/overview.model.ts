import { Risk } from './risk.model';

export interface OverviewMetrics {
  occupancy_rate: number;
  vacant_units: number;
  make_ready_units: number;
  leases_expiring_60d: number;
  monthly_rent_upside: number;
  open_maintenance_tickets: number;
  high_risk_tickets: number;
  overall_risk_level: string;
}

export interface Overview {
  property_id: string;
  property_name: string;
  metrics: OverviewMetrics;
  executive_summary: string;
  top_risks: Risk[];
  recommended_actions: string[];
}

