import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { LoadingStateComponent } from '../../components/loading-state/loading-state.component';
import { SourceListComponent } from '../../components/source-list/source-list.component';
import { Diagnostics } from '../../models/diagnostics.model';
import { Source } from '../../models/chat.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-diagnostics-page',
  standalone: true,
  imports: [CommonModule, FormsModule, LoadingStateComponent, ErrorStateComponent, SourceListComponent],
  templateUrl: './diagnostics-page.component.html',
  styleUrl: './diagnostics-page.component.css'
})
export class DiagnosticsPageComponent implements OnInit {
  diagnostics?: Diagnostics;
  propertyId = 'canfield';
  query = 'latest HVAC issues and resident complaints';
  results: Source[] = [];
  loading = false;
  ingesting = false;
  retrieving = false;
  error = '';

  constructor(
    private readonly api: ApiService,
    private readonly state: PropertyStateService
  ) {}

  ngOnInit(): void {
    this.state.selectedProperty$.subscribe((propertyId) => {
      this.propertyId = propertyId;
      this.results = [];
    });
    this.load();
  }

  load(): void {
    this.loading = true;
    this.api.diagnostics().subscribe({
      next: (diagnostics) => {
        this.diagnostics = diagnostics;
        this.loading = false;
      },
      error: () => {
        this.error = 'Unable to load diagnostics.';
        this.loading = false;
      }
    });
  }

  ingest(): void {
    this.ingesting = true;
    this.error = '';
    this.api.ingest().subscribe({
      next: () => {
        this.ingesting = false;
        this.load();
      },
      error: (err) => {
        this.error = err?.error?.detail ?? 'Ingestion failed.';
        this.ingesting = false;
      }
    });
  }

  retrieve(): void {
    this.retrieving = true;
    this.api.retrieve(this.propertyId, this.query).subscribe({
      next: (response) => {
        this.results = response.results;
        this.retrieving = false;
      },
      error: () => {
        this.error = 'Retrieval failed. Run ingestion first.';
        this.retrieving = false;
      }
    });
  }
}
