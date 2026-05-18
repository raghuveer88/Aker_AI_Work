import { CommonModule, JsonPipe } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { ConfidenceBadgeComponent } from '../../components/confidence-badge/confidence-badge.component';
import { ErrorStateComponent } from '../../components/error-state/error-state.component';
import { SourceListComponent } from '../../components/source-list/source-list.component';
import { ToolCallListComponent } from '../../components/tool-call-list/tool-call-list.component';
import { ChatResponse } from '../../models/chat.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-ask-ai-page',
  standalone: true,
  imports: [CommonModule, FormsModule, ConfidenceBadgeComponent, SourceListComponent, ToolCallListComponent, ErrorStateComponent, JsonPipe],
  templateUrl: './ask-ai-page.component.html',
  styleUrl: './ask-ai-page.component.css'
})
export class AskAiPageComponent implements OnInit {
  prompts = [
    'What is the latest status of this property?',
    'What are the top risks from the latest available report?',
    'What changed compared with the previous report?',
    'Which leases expire in the next 60 days?',
    'Which units have the highest rent upside?',
    'Is the data reliable enough to make a recommendation?'
  ];
  question = this.prompts[0];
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
    });
  }

  ask(prompt?: string): void {
    if (prompt) {
      this.question = prompt;
    }
    this.loading = true;
    this.error = '';
    this.api.chat(this.propertyId, this.question).subscribe({
      next: (response) => {
        this.response = response;
        this.loading = false;
      },
      error: (err) => {
        this.error = err?.error?.detail ?? 'Unable to generate a grounded AI response.';
        this.loading = false;
      }
    });
  }
}
