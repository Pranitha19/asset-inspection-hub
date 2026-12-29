export type AssetStatus = 'active' | 'maintenance' | 'retired';
export type RiskLevel = 'low' | 'medium' | 'high' | 'critical';
export type InspectionStatus = 'scheduled' | 'in_progress' | 'completed' | 'flagged' | 'cancelled';

export interface Asset {
  id: number;
  tag: string;
  name: string;
  asset_type: string;
  location: string;
  status: AssetStatus;
  risk_level: RiskLevel;
  description: string | null;
  created_at: string;
  updated_at: string;
}

export interface Inspection {
  id: number;
  asset_id: number;
  title: string;
  inspector: string;
  status: InspectionStatus;
  findings: string | null;
  scheduled_for: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface AssetDocument {
  id: number;
  asset_id: number;
  filename: string;
  content_type: string;
  size_bytes: number;
  storage_backend: string;
  storage_key: string;
  created_at: string;
}

export interface DashboardSummary {
  total_assets: number;
  active_assets: number;
  high_risk_assets: number;
  scheduled_inspections: number;
  flagged_inspections: number;
  completed_inspections: number;
  documents: number;
}
