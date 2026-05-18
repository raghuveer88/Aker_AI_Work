import { CommonModule } from '@angular/common';
import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

import { PropertySelectorComponent } from './components/property-selector/property-selector.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive, PropertySelectorComponent],
  templateUrl: './app.component.html',
  styleUrl: './app.component.css'
})
export class AppComponent {
  readonly tabs = [
    { path: '/overview', label: 'Overview' },
    { path: '/ask-ai', label: 'Ask AI' },
    { path: '/rent-roll', label: 'Rent Roll' },
    { path: '/risks', label: 'Risks' },
    { path: '/investor-update', label: 'Investor Update' },
    { path: '/diagnostics', label: 'Diagnostics' }
  ];
}

