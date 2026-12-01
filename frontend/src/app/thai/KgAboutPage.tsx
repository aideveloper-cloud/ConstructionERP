/**
 * หน้า "เกี่ยวกับระบบ" ของฉบับ K Garden — แทนหน้า About ต้นฉบับ (ข่าว ชุมชน บริจาค) ในฉบับไทย
 *
 * ระบบนี้ดัดแปลงจาก OpenConstructionERP ซึ่งใช้สัญญาอนุญาต GNU AGPL-3.0 สัญญานี้กำหนดให้แจ้งที่มา
 * และให้ผู้ใช้ขอซอร์สโค้ดฉบับที่ดัดแปลงได้ หน้านี้จึงต้องคงไว้ (อย่าลบข้อความลิขสิทธิ์ด้านล่าง)
 */
import { ExternalLink, FileText, Scale } from 'lucide-react';
import { ThirdPartyLicenses } from '@/features/about/ThirdPartyLicenses';
import { APP_VERSION } from '@/shared/lib/version';
import { BRAND_LOGO_SRC, IT_REPORT_URL, PRODUCT_NAME } from './flags';

const UPSTREAM_URL = 'https://github.com/datadrivenconstruction/OpenConstructionERP';
const LICENSE_URL = 'https://www.gnu.org/licenses/agpl-3.0.html';

export function KgAboutPage() {
  return (
    <div className="mx-auto max-w-3xl space-y-6 py-4">
      <div className="flex items-center gap-5 rounded-2xl border border-border-light bg-surface-primary p-6">
        <img src={BRAND_LOGO_SRC} alt="KGF" className="h-20 w-auto shrink-0" draggable={false} />
        <div className="min-w-0">
          <h1 className="text-2xl font-bold text-content-primary">{PRODUCT_NAME}</h1>
          <p className="mt-1 text-sm text-content-secondary">
            ระบบบริหารงานรับเหมาก่อสร้างของ K Garden &amp; Fence
          </p>
          <p className="mt-2 font-mono text-xs text-content-tertiary">เวอร์ชัน {APP_VERSION}-kgf</p>
        </div>
      </div>

      <section className="rounded-2xl border border-border-light bg-surface-primary p-6 text-sm leading-relaxed text-content-secondary">
        <h2 className="mb-3 flex items-center gap-2 text-base font-semibold text-content-primary">
          <Scale size={18} className="text-amber-600" /> ลิขสิทธิ์และซอร์สโค้ด
        </h2>
        <p>
          {PRODUCT_NAME} ดัดแปลงจาก <strong>OpenConstructionERP</strong> ของ DataDrivenConstruction
          ซึ่งเผยแพร่ภายใต้สัญญาอนุญาต <strong>GNU Affero General Public License v3.0 (AGPL-3.0)</strong>
          {' '}ส่วนที่ K Garden &amp; Fence เพิ่มหรือแก้ไขใช้สัญญาอนุญาตเดียวกัน
        </p>
        <p className="mt-3">
          ผู้ใช้ระบบมีสิทธิ์ขอรับซอร์สโค้ดของฉบับที่ใช้งานอยู่นี้ได้โดยไม่เสียค่าใช้จ่าย — แจ้งขอได้ที่ฝ่าย IT
        </p>
        <div className="mt-4 flex flex-wrap gap-2">
          <a href={IT_REPORT_URL} target="_blank" rel="noopener noreferrer"
             className="inline-flex items-center gap-1.5 rounded-lg border border-border-light px-3 py-1.5 text-content-primary hover:bg-surface-secondary">
            <FileText size={14} /> ขอซอร์สโค้ด (ฝ่าย IT)
          </a>
          <a href={LICENSE_URL} target="_blank" rel="noopener noreferrer"
             className="inline-flex items-center gap-1.5 rounded-lg border border-border-light px-3 py-1.5 text-content-primary hover:bg-surface-secondary">
            <ExternalLink size={14} /> สัญญาอนุญาต AGPL-3.0
          </a>
          <a href={UPSTREAM_URL} target="_blank" rel="noopener noreferrer"
             className="inline-flex items-center gap-1.5 rounded-lg border border-border-light px-3 py-1.5 text-content-primary hover:bg-surface-secondary">
            <ExternalLink size={14} /> ซอร์สโค้ดต้นฉบับ OpenConstructionERP
          </a>
        </div>
      </section>

      <ThirdPartyLicenses />
    </div>
  );
}
