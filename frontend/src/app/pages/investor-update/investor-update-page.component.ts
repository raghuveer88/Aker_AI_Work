import { CommonModule, JsonPipe } from '@angular/common';
import { Component, OnInit } from '@angular/core';

import { ConfidenceBadgeComponent } from '../../components/confidence-badge/confidence-badge.component';
import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { SourceListComponent } from '../../components/source-list/source-list.component';
import { ToolCallListComponent } from '../../components/tool-call-list/tool-call-list.component';
import { ChatResponse } from '../../models/chat.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-investor-update-page',
  standalone: true,
  imports: [CommonModule, ConfidenceBadgeComponent, SourceListComponent, ToolCallListComponent, ErrorStateComponent, JsonPipe],
  templateUrl: './investor-update-page.component.html',
  styleUrl: './investor-update-page.component.css'
})
export class InvestorUpdatePageComponent implements OnInit {
  propertyId = 'canfield';
  response?: ChatResponse;
  loading = false;
  error = '';

  constructor(
    private readonly api: ApiService,
    private readonly state: PropertyStateService
  ) {}

  ngOnInit(): void {
    this.state.selectedProperty$.subscribe((propertyId) => {
      this.propertyId = propertyId;
      this.response = undefined;
      this.error = '';
    });
  }

  generate(): void {
    this.loading = true;
    this.error = '';
    this.api.generateInvestorUpdate(this.propertyId).subscribe({
      next: (response) => {
        this.response = response;
        this.loading = false;
      },
      error: (err) => {
        this.error = err?.error?.detail ?? 'Unable to generate investor update.';
        this.loading = false;
      }
    });
  }
}

