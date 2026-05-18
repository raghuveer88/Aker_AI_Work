export interface RentRollRow {
  unit: string;
  building: string;
  floorplan: string;
  status: string;
  current_rent: number;
  market_rent: number;
  monthly_upside: number;
  lease_end: string;
  renovation_status: string;
  make_ready_status: string;
}

export interface RentRollResponse {
  property_id: string;
  total_monthly_rent_upside: number;
  top_upside_units: RentRollRow[];
  rows: RentRollRow[];
}

