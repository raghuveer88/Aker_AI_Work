import { CommonModule } from '@angular/common';
import { Component, OnInit } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { Property } from '../../models/property.model';
import { ApiService } from '../../services/api.service';
import { PropertyStateService } from '../../services/property-state.service';

@Component({
  selector: 'app-property-selector',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './property-selector.component.html',
  styleUrl: './property-selector.component.css'
})
export class PropertySelectorComponent implements OnInit {
  properties: Property[] = [];
  selected = this.state.selectedProperty;
  loading = false;
  error = '';

  constructor(
    private readonly api: ApiService,
    private readonly state: PropertyStateService
  ) {}

  ngOnInit(): void {
    this.loading = true;
    this.api.getProperties().subscribe({
      next: (properties) => {
        this.properties = properties;
        if (properties.length && !properties.some((item) => item.property_id === this.selected)) {
          this.selected = properties[0].property_id;
          this.state.setSelectedProperty(this.selected);
        }
        this.loading = false;
      },
      error: () => {
        this.error = 'Run ingestion first';
        this.loading = false;
      }
    });
  }

  onChange(propertyId: string): void {
    this.selected = propertyId;
    this.state.setSelectedProperty(propertyId);
  }
}

