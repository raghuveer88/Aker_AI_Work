import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

import { ChatResponse } from '../models/chat.model';
import { Diagnostics, RetrieveResponse } from '../models/diagnostics.model';
import { Overview } from '../models/overview.model';
import { Property } from '../models/property.model';
import { RentRollResponse } from '../models/rent-roll.model';
import { Risk } from '../models/risk.model';

@Injectable({ providedIn: 'root' })
export class ApiService {
  // private readonly baseUrl = 'http://localhost:8000';
  private readonly baseUrl = 'https://multifamily-ops-backend-628380369194.us-central1.run.app/';

  constructor(private readonly http: HttpClient) {}

  ingest(): Observable<Record<string, unknown>> {
    return this.http.post<Record<string, unknown>>(`${this.baseUrl}/ingest`, {});
  }

  getProperties(): Observable<Property[]> {
    return this.http.get<Property[]>(`${this.baseUrl}/properties`);
  }

  getOverview(propertyId: string): Observable<Overview> {
    return this.http.get<Overview>(`${this.baseUrl}/properties/${propertyId}/overview`);
  }

  getRentRoll(propertyId: string): Observable<RentRollResponse> {
    return this.http.get<RentRollResponse>(`${this.baseUrl}/properties/${propertyId}/rent-roll`);
  }

  getRisks(propertyId: string): Observable<{ property_id: string; risks: Risk[] }> {
    return this.http.get<{ property_id: string; risks: Risk[] }>(`${this.baseUrl}/properties/${propertyId}/risks`);
  }

  chat(propertyId: string, question: string): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(`${this.baseUrl}/chat`, { property_id: propertyId, question });
  }

  generateInvestorUpdate(propertyId: string): Observable<ChatResponse> {
    return this.http.post<ChatResponse>(`${this.baseUrl}/generate-investor-update`, { property_id: propertyId });
  }

  diagnostics(): Observable<Diagnostics> {
    return this.http.get<Diagnostics>(`${this.baseUrl}/diagnostics`);
  }

  retrieve(propertyId: string, query: string): Observable<RetrieveResponse> {
    return this.http.post<RetrieveResponse>(`${this.baseUrl}/diagnostics/retrieve`, { property_id: propertyId, query });
  }
}

