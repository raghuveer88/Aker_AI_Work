import { CommonModule, CurrencyPipe, DecimalPipe } from '@angular/common';
import { Component, OnInit } from '@angular/core';

import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { LoadingStateComponent } from '../../components/loading-state/loading-state.component';
import { MetricCardComponent } from '../../components/metric-card/metric-card.component';
import { Overview } from '../../models/overview.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-overview-page',
  standalone: true,
  imports: [CommonModule, MetricCardComponent, LoadingStateComponent, ErrorStateComponent],
  providers: [CurrencyPipe, DecimalPipe],
  templateUrl: './overview-page.component.html',
  styleUrl: './overview-page.component.css'
})
export class OverviewPageComponent implements OnInit {
  overview?: Overview;
  loading = false;
  error = '';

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
    this.error = '';
    this.api.getOverview(propertyId).subscribe({
      next: (overview) => {
        this.overview = overview;
        this.loading = false;
      },
      error: () => {
        this.error = 'Unable to load overview. Run /ingest from Diagnostics if the database is empty.';
        this.loading = false;
      }
    });
  }

  money(value: number): string {
    return this.currency.transform(value, 'USD', 'symbol', '1.0-0') ?? '$0';
  }
}

