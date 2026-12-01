// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP
// Copyright (c) 2026 Artem Boiko / DataDrivenConstruction
//
// Admin sets a temporary password for someone who forgot theirs. Staff report
// it through the KGarden IT system; IT sets the password here, reads it out
// to them, and the person picks their own at the next sign-in.
import { useState } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { Copy, KeyRound, RefreshCw } from 'lucide-react';
import { Button, WideModal } from '@/shared/ui';
import { useToastStore } from '@/stores/useToastStore';
import { adminResetPassword, type User } from './api';

/** Passes the admin policy (12+ chars, a letter and a digit) and reads out
 *  easily over the phone: no 0/O, 1/l/I. */
function generatePassword(): string {
  const letters = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ';
  const digits = '23456789';
  const pick = (set: string, n: number) =>
    Array.from(crypto.getRandomValues(new Uint32Array(n)), (v) => set[v % set.length]).join('');
  return `${pick(letters, 4)}-${pick(digits, 4)}-${pick(letters, 4)}`;
}

const passwordOk = (p: string) => p.length >= 6 && /\d/.test(p);

export function ResetPasswordModal({ user, onClose }: { user: User; onClose: () => void }) {
  const { t } = useTranslation();
  const queryClient = useQueryClient();
  const addToast = useToastStore((s) => s.addToast);
  const [password, setPassword] = useState(generatePassword);
  const who = user.employee_code ?? user.full_name;

  const reset = useMutation({
    mutationFn: () => adminResetPassword(user.id, password),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['users'] });
      addToast({
        type: 'success',
        title: t('th_ui.reset_password.done', { defaultValue: 'ตั้งรหัสผ่านชั่วคราวแล้ว' }),
        message: t('th_ui.reset_password.done_hint', {
          defaultValue: 'แจ้งรหัสผ่านให้ {{who}} ระบบจะให้ตั้งรหัสของตัวเองเมื่อเข้าระบบ',
          who,
        }),
      });
      onClose();
    },
    onError: (e: Error) => {
      addToast({ type: 'error', title: t('common.error', { defaultValue: 'Error' }), message: e.message });
    },
  });

  const copy = () => {
    void navigator.clipboard
      ?.writeText(password)
      .then(() =>
        addToast({ type: 'success', title: t('th_ui.reset_password.copied', { defaultValue: 'คัดลอกรหัสผ่านแล้ว' }) }),
      );
  };

  return (
    <WideModal
      open
      onClose={onClose}
      size="sm"
      busy={reset.isPending}
      title={t('th_ui.reset_password.title', { defaultValue: 'ตั้งรหัสผ่านใหม่ให้ {{who}}', who })}
      footer={
        <>
          <Button variant="ghost" onClick={onClose} disabled={reset.isPending}>
            {t('common.cancel', { defaultValue: 'Cancel' })}
          </Button>
          <Button
            variant="primary"
            icon={<KeyRound size={14} />}
            disabled={!passwordOk(password)}
            loading={reset.isPending}
            onClick={() => reset.mutate()}
          >
            {t('th_ui.reset_password.confirm', { defaultValue: 'บันทึกรหัสผ่านชั่วคราว' })}
          </Button>
        </>
      }
    >
      <div className="space-y-4 text-sm">
        <div className="rounded-lg bg-surface-secondary px-3 py-2.5 text-content-secondary">
          <span className="font-medium text-content-primary">{user.full_name}</span>
          {user.employee_code && <span className="ms-1 font-mono">· {user.employee_code}</span>}
        </div>
        <div>
          <label htmlFor="reset_password_new" className="block text-xs font-medium text-content-secondary mb-1">
            {t('th_ui.reset_password.new', { defaultValue: 'รหัสผ่านชั่วคราว' })}
          </label>
          <div className="flex gap-2">
            <input
              id="reset_password_new"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              autoComplete="off"
              spellCheck={false}
              className="h-9 flex-1 rounded-lg border border-border bg-surface-primary px-3 font-mono text-sm text-content-primary focus:outline-none focus:ring-2 focus:ring-oe-blue"
            />
            <Button
              variant="secondary"
              size="sm"
              icon={<RefreshCw size={14} />}
              onClick={() => setPassword(generatePassword())}
              aria-label={t('th_ui.reset_password.regenerate', { defaultValue: 'สุ่มรหัสใหม่' })}
            />
            <Button
              variant="secondary"
              size="sm"
              icon={<Copy size={14} />}
              onClick={copy}
              aria-label={t('th_ui.reset_password.copy', { defaultValue: 'คัดลอก' })}
            />
          </div>
          <p className={`mt-1 text-xs ${passwordOk(password) ? 'text-content-tertiary' : 'text-semantic-error'}`}>
            {t('th_ui.reset_password.rule', { defaultValue: 'อย่างน้อย 6 ตัว และมีตัวเลขอย่างน้อย 1 ตัว' })}
          </p>
        </div>
        <p className="text-xs text-content-tertiary">
          {t('th_ui.reset_password.note', {
            defaultValue:
              'บันทึกแล้วผู้ใช้จะถูกออกจากระบบทุกอุปกรณ์ แจ้งรหัสนี้ให้ผู้ใช้ เมื่อเข้าระบบครั้งถัดไประบบจะให้ตั้งรหัสผ่านของตัวเอง',
          })}
        </p>
      </div>
    </WideModal>
  );
}
