import { CommonModule } from '@angular/common';
import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-tool-call-list',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './tool-call-list.component.html',
  styleUrl: './tool-call-list.component.css'
})
export class ToolCallListComponent {
  @Input() toolCalls: string[] = [];
  @Input() plannerType = '';
  @Input() selectedTools: string[] = [];
  @Input() executedTools: string[] = [];
  @Input() fallbackUsed?: boolean;
}
