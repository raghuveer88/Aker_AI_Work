import { Routes } from '@angular/router';

import { AskAiPageComponent } from './pages/ask-ai/ask-ai-page.component';
import { DiagnosticsPageComponent } from './pages/diagnostics/diagnostics-page.component';
import { InvestorUpdatePageComponent } from './pages/investor-update/investor-update-page.component';
import { OverviewPageComponent } from './pages/overview/overview-page.component';
import { RentRollPageComponent } from './pages/rent-roll/rent-roll-page.component';
import { RisksPageComponent } from './pages/risks/risks-page.component';

export const routes: Routes = [
  { path: 'overview', component: OverviewPageComponent },
  { path: 'ask-ai', component: AskAiPageComponent },
  { path: 'rent-roll', component: RentRollPageComponent },
  { path: 'risks', component: RisksPageComponent },
  { path: 'investor-update', component: InvestorUpdatePageComponent },
  { path: 'diagnostics', component: DiagnosticsPageComponent },
  { path: '', pathMatch: 'full', redirectTo: 'overview' },
  { path: '**', redirectTo: 'overview' }
];

