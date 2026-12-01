/**
 * K Garden company assets (backend: app/modules/kg_assets, /api/v1/kg-assets).
 * Staff phone lines, company vehicles, tools / consumables with a check status.
 */
import { apiDelete, apiGet, apiPatch, apiPost, fetchWithAuth } from '@/shared/lib/api';

export type AssetKind = 'phone' | 'vehicle' | 'item';
export type CheckStatus = 'not_checked' | 'checked_complete' | 'checked_incomplete';

export interface KgAsset {
  id: string;
  kind: AssetKind;
  name: string;
  category: string | null;
  code: string | null;
  description: string | null;
  quantity: string | number | null;
  check_status: CheckStatus;
  recheck: boolean;
  note: string | null;
  attributes: Record<string, unknown>;
  has_photo: boolean;
  created_at: string;
  updated_at: string;
}

export type KgAssetInput = Partial<Omit<KgAsset, 'id' | 'has_photo' | 'created_at' | 'updated_at'>> & { kind?: AssetKind };

export const listAssets = () => apiGet<KgAsset[]>('/v1/kg-assets/');
export const createAsset = (body: KgAssetInput) => apiPost<KgAsset, KgAssetInput>('/v1/kg-assets/', body);
export const updateAsset = (id: string, body: KgAssetInput) => apiPatch<KgAsset, KgAssetInput>(`/v1/kg-assets/${id}`, body);
export const deleteAsset = (id: string) => apiDelete(`/v1/kg-assets/${id}`);

export async function uploadPhoto(id: string, file: File): Promise<KgAsset> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetchWithAuth(`/api/v1/kg-assets/${id}/photo`, { method: 'PUT', body: form });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `อัปโหลดรูปไม่สำเร็จ (${res.status})`);
  }
  return res.json();
}

/** Photo as an object URL (the photo needs the sign-in token, so it cannot be a plain <img src>). */
const cache = new Map<string, Promise<string | null>>();
export function photoUrl(id: string, version: string): Promise<string | null> {
  const key = `${id}@${version}`;
  if (!cache.has(key)) {
    cache.set(
      key,
      fetchWithAuth(`/api/v1/kg-assets/${id}/photo`)
        .then(async (r) => (r.ok ? URL.createObjectURL(await r.blob()) : null))
        .catch(() => null),
    );
  }
  return cache.get(key)!;
}

export const CHECK_LABEL: Record<CheckStatus, string> = {
  checked_complete: 'ตรวจสอบแล้ว ครบ',
  checked_incomplete: 'ตรวจสอบแล้ว ไม่ครบ',
  not_checked: 'ยังไม่ตรวจ',
};
export const ITEM_CATEGORY_LABEL: Record<string, string> = { tool: 'เครื่องมือช่าง', consumable: 'วัสดุสิ้นเปลือง' };

export function num(v: unknown): number {
  const n = typeof v === 'number' ? v : parseFloat(String(v ?? ''));
  return Number.isFinite(n) ? n : 0;
}

/** "30/11/69 15:37 น." as in the earlier app (Thai Buddhist year, 2 digits). */
export function thaiStamp(a: KgAsset): string {
  // imported rows keep the earlier app's time until someone edits them here (the edit drops source_updated)
  const src = a.attributes?.source_updated;
  if (typeof src === 'string' && src) return src;
  const d = new Date(a.updated_at);
  const p = (n: number) => String(n).padStart(2, '0');
  return `${p(d.getDate())}/${p(d.getMonth() + 1)}/${String(d.getFullYear() + 543).slice(-2)} ${p(d.getHours())}:${p(d.getMinutes())} น.`;
}
