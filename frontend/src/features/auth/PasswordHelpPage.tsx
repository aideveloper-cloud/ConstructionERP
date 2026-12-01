// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP
// Copyright (c) 2026 Artem Boiko / DataDrivenConstruction
//
// Thai edition: a forgotten password is reported to IT through the KGarden IT
// system (IT_REPORT_URL), not an emailed reset link. This page says what to
// put in that form; IT then sets a temporary password in user management and
// the person picks their own at the next sign-in.
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { ArrowLeft, Check, Copy, ExternalLink } from 'lucide-react';
import { Logo } from '@/shared/ui';
import { IT_REPORT_URL, PRODUCT_NAME } from '@/app/thai/flags';
import { AuthBackground } from './AuthBackground';

export function PasswordHelpPage() {
  const { t } = useTranslation();
  const subject = t('th_ui.password_help.subject', {
    defaultValue: 'ลืมรหัสผ่าน {{product}}',
    product: PRODUCT_NAME,
  });
  const [copied, setCopied] = useState(false);

  const copySubject = () => {
    void navigator.clipboard?.writeText(subject).then(() => {
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    });
  };

  const steps = [
    t('th_ui.password_help.step_name', { defaultValue: 'กรอกชื่อ-นามสกุล แผนก และเบอร์ติดต่อ' }),
    t('th_ui.password_help.step_type', { defaultValue: 'ประเภทปัญหา: เลือก "ขอความช่วยเหลือ IT"' }),
    t('th_ui.password_help.step_detail', { defaultValue: 'รายละเอียด: ใส่รหัสพนักงานของคุณ' }),
  ];

  return (
    <div className="relative flex min-h-screen items-center justify-center bg-surface-secondary p-4 overflow-hidden">
      <AuthBackground />

      <div className="relative z-10 w-full max-w-[420px]">
        <div className="mb-6 text-center animate-stagger-in">
          <div className="mx-auto mb-3 w-fit rounded-[20px] dark:bg-white dark:p-1.5">
            <Logo size="xl" className="mx-auto" />
          </div>
          <div className="text-base font-semibold text-content-primary">{PRODUCT_NAME}</div>
        </div>

        <div className="glass-strong rounded-2xl p-7 shadow-lg animate-form-scale-in">
          <Link
            to="/login"
            className="mb-4 inline-flex items-center gap-1.5 text-sm font-medium text-oe-blue hover:text-oe-blue-hover transition-colors"
          >
            <ArrowLeft size={14} />
            {t('auth.back_to_login', 'Back to sign in')}
          </Link>

          <h2 className="text-lg font-semibold text-content-primary mb-1">
            {t('th_ui.password_help.title', { defaultValue: 'ลืมรหัสผ่าน' })}
          </h2>
          <p className="text-sm text-content-secondary mb-5">
            {t('th_ui.password_help.subtitle', {
              defaultValue: 'แจ้งฝ่ายไอทีผ่านระบบแจ้งปัญหา IT ฝ่ายไอทีจะตั้งรหัสผ่านชั่วคราวและติดต่อกลับ',
            })}
          </p>

          <ol className="mb-5 space-y-3 text-sm text-content-primary">
            <li className="flex gap-3">
              <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-oe-blue/10 text-xs font-semibold text-oe-blue">
                1
              </span>
              <div className="min-w-0 flex-1">
                <div>{t('th_ui.password_help.step_subject', { defaultValue: 'หัวข้อปัญหา:' })}</div>
                <div className="mt-1 flex items-center gap-2">
                  <code className="min-w-0 flex-1 truncate rounded-md bg-surface-secondary px-2 py-1 text-xs">
                    {subject}
                  </code>
                  <button
                    type="button"
                    onClick={copySubject}
                    className="flex shrink-0 items-center gap-1 rounded-md px-2 py-1 text-xs font-medium text-oe-blue hover:bg-oe-blue/10"
                  >
                    {copied ? <Check size={12} /> : <Copy size={12} />}
                    {copied
                      ? t('th_ui.password_help.copied', { defaultValue: 'คัดลอกแล้ว' })
                      : t('th_ui.password_help.copy', { defaultValue: 'คัดลอก' })}
                  </button>
                </div>
              </div>
            </li>
            {steps.map((step, i) => (
              <li key={step} className="flex gap-3">
                <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-oe-blue/10 text-xs font-semibold text-oe-blue">
                  {i + 2}
                </span>
                <span>{step}</span>
              </li>
            ))}
          </ol>

          <a
            href={IT_REPORT_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-oe-blue text-sm font-medium text-white transition-colors hover:bg-oe-blue-hover"
          >
            {t('th_ui.password_help.open_it', { defaultValue: 'ไปที่ระบบแจ้งปัญหา IT' })}
            <ExternalLink size={15} />
          </a>

          <p className="mt-4 text-xs text-content-tertiary">
            {t('th_ui.password_help.after', {
              defaultValue:
                'เมื่อได้รับรหัสผ่านชั่วคราวจากฝ่ายไอที ให้เข้าระบบด้วยรหัสนั้น แล้วระบบจะให้ตั้งรหัสผ่านของตัวเอง',
            })}
          </p>
        </div>
      </div>
    </div>
  );
}
