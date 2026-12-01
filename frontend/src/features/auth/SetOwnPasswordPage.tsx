// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP
// Copyright (c) 2026 Artem Boiko / DataDrivenConstruction
//
// First sign-in on a password an admin chose (a new account, an IT reset):
// the person replaces it with their own before anything else opens. The
// server refuses every other call until they do (password_change_required).
import { useState, type FormEvent } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { KeyRound, Lock, LogOut } from 'lucide-react';
import { Button, Input, Logo } from '@/shared/ui';
import { PRODUCT_NAME } from '@/app/thai/flags';
import { apiPost } from '@/shared/lib/api';
import { readRememberChoice, useAuthStore } from '@/stores/useAuthStore';
import { AuthBackground } from './AuthBackground';

/** Mirrors the server rule (users/schemas.py ``_validate_strong_password``). */
const strongEnough = (p: string) => p.length >= 6 && /\d/.test(p);

export function SetOwnPasswordPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);
  const logout = useAuthStore((s) => s.logout);
  const userEmail = useAuthStore((s) => s.userEmail);
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [confirm, setConfirm] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const nextOk = strongEnough(next);
  const sameAsCurrent = !!next && next === current;
  const matches = !!confirm && next === confirm;
  const canSubmit = !!current && nextOk && !sameAsCurrent && matches && !loading;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!canSubmit) return;
    setError('');
    setLoading(true);
    try {
      const data = await apiPost<{
        access_token: string;
        refresh_token: string;
      }>('/v1/users/me/change-password/', {
        current_password: current,
        new_password: next,
      });
      setTokens(data.access_token, data.refresh_token, readRememberChoice(), userEmail ?? undefined);
      navigate('/', { replace: true });
    } catch (err) {
      const message = err instanceof Error ? err.message : '';
      setError(
        /current password is incorrect/i.test(message)
          ? t('th_ui.set_password.wrong_current', {
              defaultValue: 'รหัสผ่านปัจจุบันไม่ถูกต้อง',
            })
          : /too common/i.test(message)
            ? t('th_ui.set_password.too_common', {
                defaultValue: 'รหัสผ่านนี้ง่ายเกินไป กรุณาตั้งใหม่',
              })
            : message || t('auth.server_error', 'Unable to connect to server. Please try again.'),
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center bg-surface-secondary p-4 overflow-hidden">
      <AuthBackground />

      <div className="relative z-10 w-full max-w-[400px]">
        <div className="mb-6 text-center animate-stagger-in">
          <div className="mx-auto mb-3 w-fit rounded-[20px] dark:bg-white dark:p-1.5">
            <Logo size="xl" className="mx-auto" />
          </div>
          <div className="text-base font-semibold text-content-primary">{PRODUCT_NAME}</div>
        </div>

        <div className="glass-strong rounded-2xl p-7 shadow-lg animate-form-scale-in">
          <div className="mb-1 flex items-center gap-2">
            <KeyRound size={18} className="text-oe-blue" />
            <h2 className="text-lg font-semibold text-content-primary">
              {t('th_ui.set_password.title', {
                defaultValue: 'ตั้งรหัสผ่านของคุณเอง',
              })}
            </h2>
          </div>
          <p className="text-sm text-content-secondary mb-6">
            {t('th_ui.set_password.subtitle', {
              defaultValue: 'รหัสผ่านที่ใช้อยู่ตั้งโดยผู้ดูแลระบบ กรุณาตั้งรหัสผ่านใหม่ที่มีเพียงคุณรู้ก่อนเริ่มใช้งาน',
            })}
          </p>

          <form onSubmit={handleSubmit} className="space-y-4">
            <Input
              label={t('th_ui.set_password.current', {
                defaultValue: 'รหัสผ่านที่ได้รับจากผู้ดูแลระบบ',
              })}
              type="password"
              value={current}
              onChange={(e) => setCurrent(e.target.value)}
              autoComplete="current-password"
              required
              autoFocus
              icon={<Lock size={16} />}
            />
            <div>
              <Input
                label={t('th_ui.set_password.new', {
                  defaultValue: 'รหัสผ่านใหม่',
                })}
                type="password"
                value={next}
                onChange={(e) => setNext(e.target.value)}
                autoComplete="new-password"
                required
                icon={<KeyRound size={16} />}
              />
              <p
                className={`mt-1 text-xs ${next && (!nextOk || sameAsCurrent) ? 'text-semantic-error' : 'text-content-tertiary'}`}
              >
                {sameAsCurrent
                  ? t('th_ui.set_password.same', {
                      defaultValue: 'ต้องไม่ซ้ำกับรหัสผ่านเดิม',
                    })
                  : t('th_ui.set_password.rule', {
                      defaultValue: 'อย่างน้อย 6 ตัว และมีตัวเลขอย่างน้อย 1 ตัว',
                    })}
              </p>
            </div>
            <div>
              <Input
                label={t('th_ui.set_password.confirm', {
                  defaultValue: 'ยืนยันรหัสผ่านใหม่',
                })}
                type="password"
                value={confirm}
                onChange={(e) => setConfirm(e.target.value)}
                autoComplete="new-password"
                required
                icon={<KeyRound size={16} />}
              />
              {confirm && !matches && (
                <p className="mt-1 text-xs text-semantic-error">
                  {t('th_ui.set_password.mismatch', {
                    defaultValue: 'รหัสผ่านไม่ตรงกัน',
                  })}
                </p>
              )}
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-lg bg-semantic-error-bg px-3.5 py-2.5 text-sm text-semantic-error">
                <span className="shrink-0 mt-0.5">!</span>
                <span>{error}</span>
              </div>
            )}

            <Button
              type="submit"
              variant="primary"
              size="lg"
              loading={loading}
              disabled={!canSubmit}
              className="w-full"
            >
              {t('th_ui.set_password.submit', {
                defaultValue: 'บันทึกและเข้าสู่ระบบ',
              })}
            </Button>
          </form>

          <button
            type="button"
            onClick={() => {
              logout();
              navigate('/login', { replace: true });
            }}
            className="mt-4 flex w-full items-center justify-center gap-1.5 text-xs text-content-tertiary hover:text-content-secondary"
          >
            <LogOut size={12} />
            {t('auth.logout', { defaultValue: 'ออกจากระบบ' })}
          </button>
        </div>
      </div>
    </div>
  );
}
