import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';

import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { LoadingStateComponent } from '../../components/loading-state/loading-state.component';
import { Risk } from '../../models/risk.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-risks-page',
  standalone: true,
  imports: [CommonModule, LoadingStateComponent, ErrorStateComponent],
  templateUrl: './risks-page.component.html',
  styleUrl: './risks-page.component.css'
})
export class RisksPageComponent implements OnInit {
  risks: Risk[] = [];
  loading = false;
  error = '';

  constructor(
    private readonly api: ApiService,
    private readonly state: PropertyStateService
  ) {}

  ngOnInit(): void {
    this.state.selectedProperty$.subscribe((propertyId) => this.load(propertyId));
  }

  load(propertyId: string): void {
    this.loading = true;
    this.api.getRisks(propertyId).subscribe({
      next: (response) => {
        this.risks = response.risks;
        this.loading = false;
      },
      error: () => {
        this.error = 'Unable to load risks.';
        this.loading = false;
      }
    });
  }

  bySeverity(severity: string): Risk[] {
    return this.risks.filter((risk) => risk.severity === severity);
  }
}

