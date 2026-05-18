import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-loading-state',
  standalone: true,
  template: '<div class="loading">{{ label }}</div>',
  styles: ['.loading{padding:18px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--muted)}']
})
export class LoadingStateComponent {
  @Input() label = 'Loading...';
}

