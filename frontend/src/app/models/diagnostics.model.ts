import { Source } from './chat.model';

export interface Diagnostics {
  database_loaded: boolean;
  rent_roll_rows: number;
  maintenance_ticket_rows: number;
  renewal_rows: number;
  renovation_rows: number;
  ops_chunks_indexed: number;
  vector_store: string;
  embedding_provider: string;
  embedding_model: string;
  openai_model: string;
  last_ingestion_timestamp: string | null;
}

export interface RetrieveResponse {
  results: Source[];
}

