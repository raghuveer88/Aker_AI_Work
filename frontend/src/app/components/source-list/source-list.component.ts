import { CommonModule } from '@angular/common';
import { Component, Input } from '@angular/core';

import { Source } from '../../models/chat.model';

@Component({
  selector: 'app-source-list',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './source-list.component.html',
  styleUrl: './source-list.component.css'
})
export class SourceListComponent {
  @Input() sources: Source[] = [];
}

