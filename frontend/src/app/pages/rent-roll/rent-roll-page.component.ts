import { CommonModule, CurrencyPipe } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { LoadingStateComponent } from '../../components/loading-state/loading-state.component';
import { MetricCardComponent } from '../../components/metric-card/metric-card.component';
import { RentRollResponse, RentRollRow } from '../../models/rent-roll.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-rent-roll-page',
  standalone: true,
  imports: [CommonModule, FormsModule, MetricCardComponent, LoadingStateComponent, ErrorStateComponent],
  providers: [CurrencyPipe],
  templateUrl: './rent-roll-page.component.html',
  styleUrl: './rent-roll-page.component.css'
})
export class RentRollPageComponent implements OnInit {
  data?: RentRollResponse;
  loading = false;
  error = '';
  statusFilter = '';
  buildingFilter = '';
  search = '';

  constructor(
    private readonly api: ApiService,
    private readonly state: PropertyStateService,
    private readonly currency: CurrencyPipe
  ) {}

  ngOnInit(): void {
    this.state.selectedProperty$.subscribe((propertyId) => this.load(propertyId));
  }

  load(propertyId: string): void {
    this.loading = true;
    this.api.getRentRoll(propertyId).subscribe({
      next: (data) => {
        this.data = data;
        this.loading = false;
      },
      error: () => {
        this.error = 'Unable to load rent roll.';
        this.loading = false;
      }
    });
  }

  get buildings(): string[] {
    return Array.from(new Set(this.data?.rows.map((row) => row.building) ?? [])).sort();
  }

  get topUpsideUnit(): RentRollRow | undefined {
    return this.data?.top_upside_units[0];
  }

  get rows(): RentRollRow[] {
    const query = this.search.toLowerCase();
    return (this.data?.rows ?? []).filter((row) => {
      return (!this.statusFilter || row.status === this.statusFilter)
        && (!this.buildingFilter || row.building === this.buildingFilter)
        && (!query || row.unit.toLowerCase().includes(query));
    });
  }

  money(value: number): string {
    return this.currency.transform(value, 'USD', 'symbol', '1.0-0') ?? '$0';
  }
}
