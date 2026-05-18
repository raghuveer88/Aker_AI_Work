import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-error-state',
  standalone: true,
  template: '<div class="error">{{ message }}</div>',
  styles: ['.error{padding:14px;border:1px solid #efb3b3;border-radius:8px;background:#fff5f5;color:var(--red)}']
})
export class ErrorStateComponent {
  @Input() message = 'Something went wrong.';
}

