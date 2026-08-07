/**
 * Telemetry Types
 * ----------------
 * TypeScript mirror of backend/app/schemas/telemetry.py
 *
 * Keep these in sync with the Python schemas — they are the single
 * source of truth for the data contract between frontend and backend.
 */

export interface CPUMetrics {
  percent: number;
  per_core: number[];
  frequency_mhz: number | null;
  load_avg_1m: number | null;
  load_avg_5m: number | null;
  load_avg_15m: number | null;
}

export interface MemoryMetrics {
  total_bytes: number;
  available_bytes: number;
  used_bytes: number;
  percent: number;
  swap_total_bytes: number;
  swap_used_bytes: number;
  swap_percent: number;
}

export interface DiskMetrics {
  total_bytes: number;
  used_bytes: number;
  free_bytes: number;
  percent: number;
  mount_point: string;
  read_bytes: number;
  write_bytes: number;
}

export interface NetworkMetrics {
  bytes_sent: number;
  bytes_recv: number;
  packets_sent: number;
  packets_recv: number;
  errors_in: number;
  errors_out: number;
}

export interface ProcessMetrics {
  total: number;
  running: number;
  sleeping: number;
  zombie: number;
}

export interface TelemetryPayload {
  hostname: string;
  collected_at: string; // ISO-8601 UTC
  agent_version: string;
  cpu: CPUMetrics;
  memory: MemoryMetrics;
  disk: DiskMetrics;
  network: NetworkMetrics;
  processes: ProcessMetrics;
  extra: Record<string, unknown>;
}

export interface TelemetrySnapshotResponse {
  id: string;
  hostname: string;
  collected_at: string;
  cpu_percent: number;
  memory_percent: number;
  disk_percent: number;
}
