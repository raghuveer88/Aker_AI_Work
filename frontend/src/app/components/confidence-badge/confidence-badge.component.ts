import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-confidence-badge',
  standalone: true,
  templateUrl: './confidence-badge.component.html',
  styleUrl: './confidence-badge.component.css'
})
export class ConfidenceBadgeComponent {
  @Input() confidence = 'medium';
}

