/**
 * K Garden company assets: staff phone lines, company vehicles, tools and consumables with their check
 * status. Replaces the machinery-and-equipment page (the Equipment & Fleet page stays at /equipment/fleet).
 * Layout follows K Garden's earlier asset app: summary cards, search and filters, then cards.
 */
import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import clsx from 'clsx';
import {
  AlertCircle, ArrowRight, Boxes, Camera, Car, CheckCheck, Clock, CreditCard, KeyRound, Loader2, MessageSquare,
  Navigation, Phone, Plus, Search, Trash2, User, Users, Wrench, X, XCircle,
} from 'lucide-react';
import { useAuthStore } from '@/stores/useAuthStore';
import { useNameCollator } from '@/shared/lib/collator';
import { getNumberLocale } from '@/stores/usePreferencesStore';
import {
  CHECK_LABEL, ITEM_CATEGORY_LABEL, createAsset, deleteAsset, listAssets, num, photoUrl, thaiStamp, updateAsset,
  uploadPhoto, type AssetKind, type CheckStatus, type KgAsset, type KgAssetInput,
} from './api';

type Tab = 'phone' | 'vehicle' | 'item';
const TABS: { key: Tab; label: string; icon: typeof Users }[] = [
  { key: 'phone', label: 'พนักงาน', icon: Users },
  { key: 'vehicle', label: 'รถส่วนกลาง', icon: Car },
  { key: 'item', label: 'วัสดุ', icon: Boxes },
];
// the reader's number style (the app's number locale), up to 2 decimals
const fmt = (n: number) => new Intl.NumberFormat(getNumberLocale(), { maximumFractionDigits: 2 }).format(n);
const str = (v: unknown) => (typeof v === 'string' && v.trim() ? v.trim() : null);

export function KgAssetsPage() {
  const [params, setParams] = useSearchParams();
  const tab = (['phone', 'vehicle', 'item'].includes(params.get('tab') || '') ? params.get('tab') : 'item') as Tab;
  const role = useAuthStore((s) => s.userRole);
  const canEdit = role === 'admin' || role === 'manager' || role === 'editor';
  const canDelete = role === 'admin' || role === 'manager';
  const byName = useNameCollator();
  const { data = [], isLoading, error } = useQuery({ queryKey: ['kg-assets'], queryFn: listAssets });
  const [editing, setEditing] = useState<KgAsset | 'new' | null>(null);
  const rows = useMemo(
    () => data.filter((a) => a.kind === tab).sort((x, y) => byName(x.name, y.name)),
    [data, tab, byName],
  );
  const counts = useMemo(() => Object.fromEntries(TABS.map((t) => [t.key, data.filter((a) => a.kind === t.key).length])), [data]);

  return (
    <div className="mx-auto max-w-[1600px] space-y-5 pb-10">
      <div className="sticky top-0 z-10 -mx-1 bg-surface-secondary/90 px-1 pb-2 pt-1 backdrop-blur">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="inline-flex rounded-2xl border border-border-light bg-surface-primary p-1" role="tablist">
            {TABS.map((t) => (
              <button
                key={t.key}
                role="tab"
                aria-selected={tab === t.key}
                onClick={() => setParams({ tab: t.key }, { replace: true })}
                className={clsx(
                  'flex items-center gap-2 rounded-xl px-3.5 py-2 text-sm font-medium transition',
                  tab === t.key ? 'bg-oe-blue text-white shadow-sm' : 'text-content-secondary hover:bg-surface-secondary',
                )}
              >
                <t.icon size={16} />
                {t.label}
                <span className={clsx('tabular-nums text-xs', tab === t.key ? 'text-white/80' : 'text-content-tertiary')}>{counts[t.key] ?? 0}</span>
              </button>
            ))}
          </div>
          <div className="flex items-center gap-2">
            {canEdit && (
              <button onClick={() => setEditing('new')} className="flex items-center gap-1.5 rounded-xl bg-oe-blue px-3.5 py-2 text-sm font-medium text-white hover:opacity-90">
                <Plus size={16} /> เพิ่มรายการ
              </button>
            )}
            <Link to="/equipment/fleet" className="flex items-center gap-1 rounded-xl border border-border-light bg-surface-primary px-3 py-2 text-xs text-content-secondary hover:text-content-primary">
              ซ่อมบำรุงเครื่องจักร (ระบบเดิม) <ArrowRight size={14} />
            </Link>
          </div>
        </div>
      </div>

      {isLoading && <div className="flex items-center gap-2 py-16 text-content-tertiary"><Loader2 className="animate-spin" size={18} /> กำลังโหลด…</div>}
      {error && <div className="rounded-2xl border border-rose-300 bg-rose-50 p-4 text-sm text-rose-700">โหลดข้อมูลไม่สำเร็จ: {String((error as Error).message)}</div>}
      {!isLoading && !error && tab === 'phone' && <PhonesTab rows={rows} onOpen={canEdit ? setEditing : undefined} />}
      {!isLoading && !error && tab === 'vehicle' && <VehiclesTab rows={rows} onOpen={canEdit ? setEditing : undefined} />}
      {!isLoading && !error && tab === 'item' && <ItemsTab rows={rows} onOpen={canEdit ? setEditing : undefined} />}

      {editing && (
        <EditDialog
          asset={editing === 'new' ? null : editing}
          kind={editing === 'new' ? tab : editing.kind}
          canDelete={canDelete}
          onClose={() => setEditing(null)}
        />
      )}
    </div>
  );
}

/* ── shared pieces ─────────────────────────────────────────────────────── */

function Heading({ title, subtitle }: { title: string; subtitle: string }) {
  return (
    <div>
      <h1 className="text-xl font-bold text-content-primary sm:text-2xl">{title}</h1>
      <p className="mt-1 text-sm text-content-secondary">{subtitle}</p>
    </div>
  );
}

function Stat({ label, value, unit, tone }: { label: string; value: ReactNode; unit: string; tone?: 'blue' | 'green' }) {
  return (
    <div className="rounded-2xl border border-border-light bg-surface-primary p-4 sm:p-5">
      <p className="text-xs font-medium text-content-tertiary">{label}</p>
      <p className={clsx('mt-1.5 text-2xl font-bold tabular-nums', tone === 'blue' ? 'text-blue-600' : tone === 'green' ? 'text-emerald-600' : 'text-content-primary')}>
        {value} <span className="text-sm font-medium text-content-tertiary">{unit}</span>
      </p>
    </div>
  );
}

function SearchBox({ value, onChange, placeholder }: { value: string; onChange: (v: string) => void; placeholder: string }) {
  return (
    <div className="relative flex-1">
      <Search size={18} className="absolute left-3.5 top-1/2 -translate-y-1/2 text-content-tertiary" />
      <input
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full rounded-xl border border-border-light bg-surface-primary py-2.5 pl-10 pr-3 text-sm text-content-primary outline-none focus:border-oe-blue"
      />
    </div>
  );
}

function Select({ value, onChange, options, label }: { value: string; onChange: (v: string) => void; options: [string, string][]; label?: string }) {
  return (
    <label className="flex items-center gap-2 text-sm text-content-secondary">
      {label && <span className="shrink-0">{label}</span>}
      <select value={value} onChange={(e) => onChange(e.target.value)} className="w-full rounded-xl border border-border-light bg-surface-primary px-3 py-2.5 text-sm text-content-primary outline-none focus:border-oe-blue">
        {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
      </select>
    </label>
  );
}

function Chip({ active, onClick, children, tone = 'slate' }: { active: boolean; onClick: () => void; children: ReactNode; tone?: 'slate' | 'green' | 'red' | 'orange' | 'yellow' | 'indigo' }) {
  const tones = {
    slate: 'border-border-light bg-surface-secondary text-content-secondary',
    green: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    red: 'border-rose-200 bg-rose-50 text-rose-700',
    orange: 'border-orange-200 bg-orange-50 text-orange-700',
    yellow: 'border-amber-200 bg-amber-50 text-amber-700',
    indigo: 'border-indigo-200 bg-indigo-50 text-indigo-700',
  } as const;
  return (
    <button onClick={onClick} className={clsx('flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-sm font-medium transition', active ? 'border-slate-900 bg-slate-900 text-white dark:border-white dark:bg-white dark:text-slate-900' : tones[tone])}>
      {children}
    </button>
  );
}

function Panel({ children }: { children: ReactNode }) {
  return <div className="space-y-3 rounded-2xl border border-border-light bg-surface-primary p-4">{children}</div>;
}

function Empty() {
  return <div className="rounded-2xl border border-dashed border-border-light py-14 text-center text-sm text-content-tertiary">ไม่พบรายการที่ตรงกับตัวกรอง</div>;
}

function AssetPhoto({ asset, className, placeholder }: { asset: KgAsset; className?: string; placeholder: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  const [url, setUrl] = useState<string | null>(null);
  useEffect(() => {
    if (!asset.has_photo || !ref.current) return;
    let alive = true;
    const io = new IntersectionObserver(([e]) => {
      if (e?.isIntersecting) {
        io.disconnect();
        photoUrl(asset.id, asset.updated_at).then((u) => alive && setUrl(u));
      }
    }, { rootMargin: '300px' });
    io.observe(ref.current);
    return () => { alive = false; io.disconnect(); };
  }, [asset.id, asset.has_photo, asset.updated_at]);
  return (
    <div ref={ref} className={clsx('flex items-center justify-center overflow-hidden bg-gradient-to-br from-surface-secondary to-slate-200/60 dark:to-slate-700/40', className)}>
      {url ? <img src={url} alt={asset.name} className="h-full w-full object-contain" /> : placeholder}
    </div>
  );
}

/* ── staff phone lines ─────────────────────────────────────────────────── */

function PhonesTab({ rows, onOpen }: { rows: KgAsset[]; onOpen?: (a: KgAsset) => void }) {
  const [q, setQ] = useState('');
  const [net, setNet] = useState('');
  const [dept, setDept] = useState('');
  const networks = [...new Set(rows.map((r) => str(r.attributes.network)).filter(Boolean) as string[])].sort();
  const depts = [...new Set(rows.map((r) => r.category).filter(Boolean) as string[])].sort();
  const shown = rows.filter((r) =>
    (!net || r.attributes.network === net) && (!dept || r.category === dept) &&
    (!q || [r.name, r.category, r.code].join(' ').toLowerCase().includes(q.toLowerCase())));
  const fee = rows.reduce((s, r) => s + num(r.attributes.monthly_fee), 0);
  return (
    <div className="space-y-5">
      <Heading title="ข้อมูลการติดต่อพนักงาน" subtitle="รายชื่อพนักงาน เบอร์โทรบริษัท เครือข่าย และค่าแพ็คเกจรายเดือน" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Stat label="พนักงานทั้งหมด" value={rows.length} unit="คน" />
        <Stat label="ค่าแพ็คเกจรวมต่อเดือน" value={fmt(fee)} unit="บาท" />
      </div>
      <Panel>
        <div className="flex flex-col gap-3 sm:flex-row">
          <SearchBox value={q} onChange={setQ} placeholder="ค้นหาชื่อพนักงาน ตำแหน่ง เบอร์โทร…" />
          <div className="sm:w-44"><Select value={net} onChange={setNet} options={[['', 'ทุกเครือข่าย'], ...networks.map((n): [string, string] => [n, n])]} /></div>
        </div>
        <div className="border-t border-border-light pt-3">
          <Select label="ตำแหน่ง:" value={dept} onChange={setDept} options={[['', `ทุกตำแหน่ง (${rows.length})`], ...depts.map((d): [string, string] => [d, `${d} (${rows.filter((r) => r.category === d).length})`])]} />
        </div>
      </Panel>
      {shown.length === 0 ? <Empty /> : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {shown.map((r) => (
            <div key={r.id} className="rounded-2xl border border-border-light bg-surface-primary p-5">
              <button className="flex w-full items-start justify-between gap-3 text-left" onClick={() => onOpen?.(r)} disabled={!onOpen}>
                <div className="min-w-0">
                  <p className="truncate text-base font-bold text-content-primary">{r.name}</p>
                  <p className="text-sm text-content-tertiary">{[r.category, str(r.attributes.network)].filter(Boolean).join(' · ')}</p>
                </div>
                <div className="shrink-0 text-right">
                  <p className="text-lg font-bold tabular-nums text-content-primary">{fmt(num(r.attributes.monthly_fee))} ฿</p>
                  <p className="text-xs text-content-tertiary">ต่อเดือน</p>
                </div>
              </button>
              <div className="mt-4 flex items-center justify-between border-t border-border-light pt-3 text-sm">
                <span className="text-content-tertiary">อัปเดตล่าสุด</span>
                <span className="font-mono text-content-secondary">{thaiStamp(r)}</span>
              </div>
              {r.code && (
                <a href={`tel:${r.code}`} className="mt-3 flex items-center justify-center gap-2 rounded-xl bg-blue-50 py-3 font-mono text-base text-blue-700 hover:bg-blue-100 dark:bg-blue-500/10 dark:text-blue-300">
                  <Phone size={18} /> {r.code}
                </a>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

/* ── company vehicles ──────────────────────────────────────────────────── */

function VehiclesTab({ rows, onOpen }: { rows: KgAsset[]; onOpen?: (a: KgAsset) => void }) {
  const [q, setQ] = useState('');
  const [type, setType] = useState('');
  const types = [...new Set(rows.map((r) => r.category).filter(Boolean) as string[])].sort();
  const shown = rows.filter((r) => (!type || r.category === type) &&
    (!q || [r.code, r.name, r.attributes.chassis_no, r.attributes.user].join(' ').toLowerCase().includes(q.toLowerCase())));
  const yes = (v: unknown) => (v === true ? 'มี' : 'ไม่มี');
  return (
    <div className="space-y-5">
      <Heading title="ทะเบียนรถส่วนกลาง" subtitle="ข้อมูลรถส่วนกลางของบริษัท ผู้ใช้งาน กุญแจสำรอง Fleet Card และ GPS" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label="รถส่วนกลางทั้งหมด" value={rows.length} unit="คัน" />
        <Stat label="ระบุผู้ใช้งานแล้ว" value={rows.filter((r) => str(r.attributes.user)).length} unit="คัน" />
        <Stat label="มีกุญแจสำรอง" value={rows.filter((r) => str(r.attributes.spare_key)).length} unit="คัน" />
      </div>
      <Panel>
        <SearchBox value={q} onChange={setQ} placeholder="ค้นหาเลขทะเบียน ยี่ห้อ รุ่น เลขตัวถัง ผู้ใช้งาน…" />
        <Select value={type} onChange={setType} options={[['', 'รถทุกประเภท'], ...types.map((t): [string, string] => [t, `${t} (${rows.filter((r) => r.category === t).length})`])]} />
      </Panel>
      {shown.length === 0 ? <Empty /> : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {shown.map((r) => (
            <button key={r.id} onClick={() => onOpen?.(r)} disabled={!onOpen} className="overflow-hidden rounded-2xl border border-border-light bg-surface-primary text-left">
              <AssetPhoto asset={r} className="h-48" placeholder={<div className="flex flex-col items-center gap-1 text-content-tertiary"><Car size={28} /><span className="text-sm">ยังไม่มีรูปรถ</span></div>} />
              <div className="space-y-3 p-5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <span className="inline-block rounded-lg border border-border-light bg-surface-secondary px-2.5 py-1 font-semibold text-content-primary">{r.code || '-'}</span>
                    <p className="mt-1 text-sm text-content-tertiary">{r.category}</p>
                  </div>
                  <p className="text-right font-semibold text-content-primary">{r.name}{str(r.attributes.color) ? ` · สี ${r.attributes.color}` : ''}</p>
                </div>
                <div className="grid grid-cols-2 gap-x-4 gap-y-3 border-t border-border-light pt-3 text-sm">
                  <Field label="เลขตัวถัง" value={str(r.attributes.chassis_no) || '-'} />
                  <Field icon={User} label="ผู้ใช้งาน" value={str(r.attributes.user) || '-'} />
                  <Field icon={KeyRound} label="กุญแจสำรอง" value={str(r.attributes.spare_key) || '-'} />
                  <Field icon={CreditCard} label="Fleet Card" value={yes(r.attributes.fleet_card)} />
                  <Field icon={Navigation} label="GPS" value={yes(r.attributes.gps)} />
                </div>
              </div>
              <div className="border-t border-border-light bg-surface-secondary/60 px-5 py-2.5 font-mono text-xs text-content-tertiary">อัปเดต {thaiStamp(r)}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}

function Field({ label, value, icon: Icon }: { label: string; value: string; icon?: typeof User }) {
  return (
    <div className="min-w-0">
      <p className="flex items-center gap-1 text-content-tertiary">{Icon && <Icon size={14} />}{label}</p>
      <p className="truncate font-medium text-content-primary">{value}</p>
    </div>
  );
}

/* ── tools and consumables ─────────────────────────────────────────────── */

type CheckFilter = '' | CheckStatus | 'recheck' | 'note';

function ItemsTab({ rows, onOpen }: { rows: KgAsset[]; onOpen?: (a: KgAsset) => void }) {
  const [q, setQ] = useState('');
  const [cat, setCat] = useState('');
  const [check, setCheck] = useState<CheckFilter>('');
  const inCat = rows.filter((r) => !cat || r.category === cat);
  const match = (r: KgAsset, f: CheckFilter) =>
    !f || (f === 'recheck' ? r.recheck : f === 'note' ? !!r.note : r.check_status === f);
  const shown = inCat.filter((r) => match(r, check) &&
    (!q || [r.name, r.description, r.note].join(' ').toLowerCase().includes(q.toLowerCase())));
  const n = (f: CheckFilter) => inCat.filter((r) => match(r, f)).length;
  return (
    <div className="space-y-5">
      <Heading title="รายการวัสดุและเครื่องมือ" subtitle="ตรวจสอบรายการเครื่องมือช่างและวัสดุสิ้นเปลืองในระบบของบริษัท" />
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <Stat label="รายการทั้งหมด" value={rows.length} unit="รายการ" />
        <Stat label="เครื่องมือช่าง" value={rows.filter((r) => r.category === 'tool').length} unit="รายการ" tone="blue" />
        <Stat label="วัสดุสิ้นเปลือง" value={rows.filter((r) => r.category === 'consumable').length} unit="รายการ" tone="green" />
      </div>
      <Panel>
        <SearchBox value={q} onChange={setQ} placeholder="ค้นหาชื่อสินค้า รายละเอียด หรือหมายเหตุ…" />
        <div className="flex flex-wrap gap-2">
          <Chip active={cat === ''} onClick={() => setCat('')}>ทั้งหมด ({rows.length})</Chip>
          {['tool', 'consumable'].map((c) => (
            <Chip key={c} active={cat === c} onClick={() => setCat(c)}>{ITEM_CATEGORY_LABEL[c]} ({rows.filter((r) => r.category === c).length})</Chip>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-2 border-t border-border-light pt-3">
          <span className="text-sm text-content-secondary">สถานะตรวจเช็ค:</span>
          <Chip active={check === ''} onClick={() => setCheck('')}>ทุกสถานะ ({inCat.length})</Chip>
          <Chip tone="green" active={check === 'checked_complete'} onClick={() => setCheck('checked_complete')}><CheckCheck size={15} /> ตรวจสอบแล้ว ครบ ({n('checked_complete')})</Chip>
          <Chip tone="red" active={check === 'checked_incomplete'} onClick={() => setCheck('checked_incomplete')}><XCircle size={15} /> ตรวจสอบแล้ว ไม่ครบ ({n('checked_incomplete')})</Chip>
          <Chip tone="orange" active={check === 'recheck'} onClick={() => setCheck('recheck')}><AlertCircle size={15} /> รอตรวจสอบเพิ่ม ({n('recheck')})</Chip>
          <Chip tone="yellow" active={check === 'not_checked'} onClick={() => setCheck('not_checked')}><Clock size={15} /> ยังไม่ตรวจ ({n('not_checked')})</Chip>
          <Chip tone="indigo" active={check === 'note'} onClick={() => setCheck('note')}><MessageSquare size={15} /> มีหมายเหตุ ({n('note')})</Chip>
        </div>
      </Panel>
      {shown.length === 0 ? <Empty /> : (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 2xl:grid-cols-5">
          {shown.map((r) => <ItemCard key={r.id} r={r} onOpen={onOpen} />)}
        </div>
      )}
    </div>
  );
}

function StatusBadge({ s }: { s: CheckStatus }) {
  const cls = {
    checked_complete: 'border-emerald-200 bg-emerald-50 text-emerald-700',
    checked_incomplete: 'border-rose-200 bg-rose-50 text-rose-700',
    not_checked: 'border-amber-200 bg-amber-50 text-amber-700',
  }[s];
  const Icon = s === 'checked_complete' ? CheckCheck : s === 'checked_incomplete' ? XCircle : Clock;
  return <span className={clsx('inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold', cls)}><Icon size={14} />{CHECK_LABEL[s]}</span>;
}

function ItemCard({ r, onOpen }: { r: KgAsset; onOpen?: (a: KgAsset) => void }) {
  const border = r.check_status === 'checked_complete' ? 'border-emerald-300' : r.check_status === 'checked_incomplete' ? 'border-rose-300' : 'border-border-light';
  return (
    <button onClick={() => onOpen?.(r)} disabled={!onOpen} className={clsx('flex flex-row overflow-hidden rounded-2xl border bg-surface-primary text-left sm:flex-col', border)}>
      <AssetPhoto asset={r} className="m-3 h-32 w-28 shrink-0 rounded-xl border border-border-light sm:m-0 sm:h-44 sm:w-full sm:rounded-none sm:border-0 sm:border-b" placeholder={<Wrench size={26} className="text-content-tertiary" />} />
      <div className="flex min-w-0 flex-1 flex-col">
        <div className="flex-1 space-y-2 p-3 sm:p-4">
          <div className="flex items-start justify-between gap-2">
            <span className="inline-flex items-center gap-1 rounded-lg border border-blue-200 bg-blue-50 px-2 py-0.5 text-xs font-medium text-blue-700">
              <Wrench size={12} /> {ITEM_CATEGORY_LABEL[r.category || ''] || r.category}
            </span>
            <div className="text-right">
              <p className="text-[11px] text-content-tertiary">จำนวน</p>
              <p className="text-lg font-semibold tabular-nums leading-none text-content-primary">{fmt(num(r.quantity))}</p>
            </div>
          </div>
          <p className="line-clamp-2 font-bold text-content-primary">{r.name}</p>
          <p className="line-clamp-2 text-sm text-content-tertiary">{r.description || 'ไม่มีรายละเอียดเพิ่มเติม'}</p>
          <div className="flex flex-wrap gap-1.5 border-t border-border-light pt-2">
            <StatusBadge s={r.check_status} />
            {r.recheck && <span className="inline-flex items-center gap-1.5 rounded-lg border border-orange-200 bg-orange-50 px-2.5 py-1 text-xs font-semibold text-orange-700"><AlertCircle size={14} />รอตรวจสอบเพิ่ม</span>}
          </div>
          {r.note && <p className="rounded-lg bg-surface-secondary px-2.5 py-1.5 text-xs font-medium text-content-secondary">หมายเหตุ: {r.note}</p>}
        </div>
        <div className="border-t border-border-light bg-surface-secondary/60 px-4 py-2 text-xs text-content-tertiary">{thaiStamp(r)}</div>
      </div>
    </button>
  );
}

/* ── add / edit ────────────────────────────────────────────────────────── */

function EditDialog({ asset, kind, canDelete, onClose }: { asset: KgAsset | null; kind: AssetKind; canDelete: boolean; onClose: () => void }) {
  const qc = useQueryClient();
  const a = asset?.attributes ?? {};
  const [f, setF] = useState({
    name: asset?.name ?? '', category: asset?.category ?? (kind === 'item' ? 'tool' : ''), code: asset?.code ?? '',
    description: asset?.description ?? '', quantity: asset?.quantity != null ? String(num(asset.quantity)) : '',
    check_status: (asset?.check_status ?? 'not_checked') as CheckStatus, recheck: asset?.recheck ?? false, note: asset?.note ?? '',
    network: String(a.network ?? ''), monthly_fee: a.monthly_fee != null ? String(a.monthly_fee) : '',
    color: String(a.color ?? ''), chassis_no: String(a.chassis_no ?? ''), user: String(a.user ?? ''), spare_key: String(a.spare_key ?? ''),
    fleet_card: a.fleet_card === true, gps: a.gps === true,
  });
  const [file, setFile] = useState<File | null>(null);
  const [err, setErr] = useState('');
  const set = (k: keyof typeof f) => (v: string | boolean) => setF((s) => ({ ...s, [k]: v }));
  const save = useMutation({
    mutationFn: async () => {
      const attributes: Record<string, unknown> = { ...a };
      delete attributes.source_updated; // edited here: the card now shows this edit's time
      if (kind === 'phone') Object.assign(attributes, { network: f.network || null, monthly_fee: f.monthly_fee ? num(f.monthly_fee) : 0 });
      if (kind === 'vehicle') Object.assign(attributes, { color: f.color || null, chassis_no: f.chassis_no || null, user: f.user || null, spare_key: f.spare_key || null, fleet_card: f.fleet_card, gps: f.gps });
      const body: KgAssetInput = {
        name: f.name, category: f.category || null, code: f.code || null, description: f.description || null,
        note: f.note || null, attributes,
        ...(kind === 'item' ? { quantity: f.quantity === '' ? null : num(f.quantity), check_status: f.check_status, recheck: f.recheck } : {}),
      };
      const saved = asset ? await updateAsset(asset.id, body) : await createAsset({ ...body, kind });
      return file ? uploadPhoto(saved.id, file) : saved;
    },
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['kg-assets'] }); onClose(); },
    onError: (e: Error) => setErr(e.message),
  });
  const remove = useMutation({
    mutationFn: () => deleteAsset(asset!.id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ['kg-assets'] }); onClose(); },
    onError: (e: Error) => setErr(e.message),
  });
  const title = { phone: 'เบอร์โทรพนักงาน', vehicle: 'รถส่วนกลาง', item: 'วัสดุ / เครื่องมือ' }[kind];
  const input = 'w-full rounded-xl border border-border-light bg-surface-primary px-3 py-2 text-sm text-content-primary outline-none focus:border-oe-blue';
  const L = ({ label, children }: { label: string; children: ReactNode }) => <label className="block space-y-1 text-sm"><span className="text-content-secondary">{label}</span>{children}</label>;
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40 p-0 sm:items-center sm:p-4" onClick={onClose}>
      <div className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-2xl bg-surface-primary p-5 shadow-xl sm:rounded-2xl" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-bold text-content-primary">{asset ? 'แก้ไข' : 'เพิ่ม'}{title}</h2>
          <button onClick={onClose} aria-label="ปิด" className="rounded-lg p-1 text-content-tertiary hover:bg-surface-secondary"><X size={20} /></button>
        </div>
        <div className="space-y-3">
          {kind === 'item' && (
            <>
              <div className="flex flex-wrap gap-2">
                {(['checked_complete', 'checked_incomplete', 'not_checked'] as CheckStatus[]).map((s) => (
                  <Chip key={s} tone={s === 'checked_complete' ? 'green' : s === 'checked_incomplete' ? 'red' : 'yellow'} active={f.check_status === s} onClick={() => set('check_status')(s)}>{CHECK_LABEL[s]}</Chip>
                ))}
                <Chip tone="orange" active={f.recheck} onClick={() => set('recheck')(!f.recheck)}><AlertCircle size={15} /> รอตรวจสอบเพิ่ม</Chip>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <L label="ประเภท"><select className={input} value={f.category} onChange={(e) => set('category')(e.target.value)}><option value="tool">เครื่องมือช่าง</option><option value="consumable">วัสดุสิ้นเปลือง</option></select></L>
                <L label="จำนวน"><input className={input} inputMode="decimal" value={f.quantity} onChange={(e) => set('quantity')(e.target.value)} /></L>
              </div>
            </>
          )}
          <L label={kind === 'phone' ? 'ชื่อพนักงาน / ตำแหน่ง' : kind === 'vehicle' ? 'ยี่ห้อ / รุ่น' : 'ชื่อรายการ'}><input className={input} value={f.name} onChange={(e) => set('name')(e.target.value)} /></L>
          {kind === 'phone' && (
            <div className="grid grid-cols-2 gap-3">
              <L label="เบอร์โทร"><input className={input} inputMode="tel" value={f.code} onChange={(e) => set('code')(e.target.value)} /></L>
              <L label="แผนก"><input className={input} value={f.category} onChange={(e) => set('category')(e.target.value)} /></L>
              <L label="เครือข่าย"><input className={input} value={f.network} onChange={(e) => set('network')(e.target.value)} /></L>
              <L label="ค่าแพ็คเกจ / เดือน (บาท)"><input className={input} inputMode="decimal" value={f.monthly_fee} onChange={(e) => set('monthly_fee')(e.target.value)} /></L>
            </div>
          )}
          {kind === 'vehicle' && (
            <div className="grid grid-cols-2 gap-3">
              <L label="ทะเบียน"><input className={input} value={f.code} onChange={(e) => set('code')(e.target.value)} /></L>
              <L label="ประเภทรถ"><input className={input} value={f.category} onChange={(e) => set('category')(e.target.value)} /></L>
              <L label="สี"><input className={input} value={f.color} onChange={(e) => set('color')(e.target.value)} /></L>
              <L label="เลขตัวถัง"><input className={input} value={f.chassis_no} onChange={(e) => set('chassis_no')(e.target.value)} /></L>
              <L label="ผู้ใช้งาน"><input className={input} value={f.user} onChange={(e) => set('user')(e.target.value)} /></L>
              <L label="กุญแจสำรอง"><input className={input} value={f.spare_key} onChange={(e) => set('spare_key')(e.target.value)} /></L>
              <label className="flex items-center gap-2 text-sm text-content-secondary"><input type="checkbox" checked={f.fleet_card} onChange={(e) => set('fleet_card')(e.target.checked)} /> มี Fleet Card</label>
              <label className="flex items-center gap-2 text-sm text-content-secondary"><input type="checkbox" checked={f.gps} onChange={(e) => set('gps')(e.target.checked)} /> มี GPS</label>
            </div>
          )}
          {kind !== 'phone' && <L label="รายละเอียด"><textarea className={input} rows={2} value={f.description} onChange={(e) => set('description')(e.target.value)} /></L>}
          <L label="หมายเหตุ"><input className={input} value={f.note} onChange={(e) => set('note')(e.target.value)} placeholder={kind === 'item' ? 'เช่น ขาด 1, เกิน 2' : ''} /></L>
          {kind !== 'phone' && (
            <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-border-light px-3 py-2.5 text-sm text-content-secondary hover:bg-surface-secondary">
              <Camera size={18} /> {file ? file.name : asset?.has_photo ? 'เปลี่ยนรูป' : 'เพิ่มรูป'}
              <input type="file" accept="image/jpeg,image/png,image/webp" capture="environment" className="hidden" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
            </label>
          )}
          {err && <p className="rounded-lg bg-rose-50 px-3 py-2 text-sm text-rose-700">{err}</p>}
        </div>
        <div className="mt-5 flex items-center justify-between gap-2">
          {asset && canDelete ? (
            <button onClick={() => window.confirm('ลบรายการนี้? ลบแล้วกู้คืนไม่ได้') && remove.mutate()} className="flex items-center gap-1 rounded-xl px-3 py-2 text-sm text-rose-600 hover:bg-rose-50"><Trash2 size={16} /> ลบ</button>
          ) : <span />}
          <div className="flex gap-2">
            <button onClick={onClose} className="rounded-xl border border-border-light px-4 py-2 text-sm text-content-secondary">ยกเลิก</button>
            <button disabled={!f.name.trim() || save.isPending} onClick={() => save.mutate()} className="flex items-center gap-1.5 rounded-xl bg-oe-blue px-4 py-2 text-sm font-medium text-white disabled:opacity-50">
              {save.isPending && <Loader2 size={16} className="animate-spin" />} บันทึก
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
