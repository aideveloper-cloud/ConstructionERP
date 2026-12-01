// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP
// Copyright (c) 2026 Artem Boiko / DataDrivenConstruction
/**
 * OIDC callback handler. The OIDC provider redirects here with an
 * authorization code in the URL. We POST it to the backend, which
 * exchanges it for tokens and returns local JWT credentials.
 */
import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { Loader2 } from 'lucide-react';
import { OIDC_LOGOUT_KEY, readRememberChoice, useAuthStore } from '@/stores/useAuthStore';
import { safeNextPath } from './nextPath';

export function OidcCallback() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const setTokens = useAuthStore((s) => s.setTokens);
  const [error, setError] = useState('');

  useEffect(() => {
    const oidcError = searchParams.get('error');
    if (oidcError) {
      const desc = searchParams.get('error_description') || oidcError;
      setError(desc);
      return;
    }

    const code = searchParams.get('code');
    if (!code) {
      setError('No authorization code received from the identity provider.');
      return;
    }

    // The answer must belong to the sign-in this browser started (see LoginPage).
    const expectedState = sessionStorage.getItem('oe_oidc_state');
    sessionStorage.removeItem('oe_oidc_state');
    if (expectedState && searchParams.get('state') !== expectedState) {
      setError('The sign-in expired or did not start here. Please try again.');
      return;
    }

    const nonce = sessionStorage.getItem('oe_oidc_nonce') || '';
    const endSession = sessionStorage.getItem('oe_oidc_end_session') || '';
    sessionStorage.removeItem('oe_oidc_nonce');
    sessionStorage.removeItem('oe_oidc_end_session');

    fetch('/api/v1/users/auth/oidc/callback/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        code,
        nonce,
        redirect_uri: `${window.location.origin}/auth/oidc/callback`,
      }),
    })
      .then(async (res) => {
        if (!res.ok) {
          const body = await res.json().catch(() => ({ detail: 'Authentication failed' }));
          throw new Error(body.detail || 'Authentication failed');
        }
        return res.json();
      })
      .then((data) => {
        // K Garden: signing out here also ends the K Garden (Keycloak) session (see useAuthStore.logout).
        if (data.id_token && endSession) {
          localStorage.setItem(OIDC_LOGOUT_KEY, JSON.stringify({ end: endSession, id_token: data.id_token }));
        }
        setTokens(data.access_token, data.refresh_token, readRememberChoice());
        // back to the page the sign-in started from (validated: internal paths only)
        const next = safeNextPath(`next=${encodeURIComponent(sessionStorage.getItem('oe_oidc_next') || '/')}`);
        sessionStorage.removeItem('oe_oidc_next');
        navigate(next, { replace: true });
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'SSO login failed');
      });
  }, [searchParams, navigate, setTokens]);

  if (error) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-surface-primary">
        <div className="rounded-xl border border-semantic-error/30 bg-semantic-error/10 px-6 py-4 text-sm text-semantic-error max-w-md text-center">
          <p className="font-semibold mb-1">SSO login failed</p>
          <p>{error}</p>
          <a href="/login" className="mt-3 inline-block text-oe-blue hover:underline text-xs">
            Back to login
          </a>
        </div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-surface-primary">
      <div className="flex items-center gap-2 text-sm text-content-secondary">
        <Loader2 size={16} className="animate-spin" />
        Completing SSO login...
      </div>
    </div>
  );
}
