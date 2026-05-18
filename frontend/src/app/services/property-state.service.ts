import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

@Injectable({ providedIn: 'root' })
export class PropertyStateService {
  private readonly selectedPropertySubject = new BehaviorSubject<string>('canfield');
  readonly selectedProperty$ = this.selectedPropertySubject.asObservable();

  setSelectedProperty(propertyId: string): void {
    this.selectedPropertySubject.next(propertyId);
  }

  get selectedProperty(): string {
    return this.selectedPropertySubject.value;
  }
}

