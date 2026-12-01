// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP
/**
 * A new release takes over the page only where a reload loses nothing.
 *
 * Run: npx vitest run src/pwa/__tests__/reloadOnNewVersion.test.ts
 */
import { describe, expect, it, vi } from 'vitest';

import { isSafeToReload, reloadOnNewVersion } from '../reloadOnNewVersion';

function fakeWorker(hasController: boolean) {
  let listener: (() => void) | undefined;
  return {
    sw: {
      controller: hasController ? ({} as ServiceWorker) : null,
      addEventListener: (_: string, fn: () => void) => {
        listener = fn;
      },
    } as unknown as Pick<ServiceWorkerContainer, 'controller' | 'addEventListener'>,
    takeOver: () => listener?.(),
  };
}

describe('reloadOnNewVersion', () => {
  it('reloads the sign-in screen when a new release takes over', () => {
    const { sw, takeOver } = fakeWorker(true);
    const reload = vi.fn();
    reloadOnNewVersion(sw, { pathname: '/forgot-password', reload });
    takeOver();
    takeOver();
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it('leaves a working page alone', () => {
    const { sw, takeOver } = fakeWorker(true);
    const reload = vi.fn();
    reloadOnNewVersion(sw, { pathname: '/procurement/requisitions/new', reload });
    takeOver();
    expect(reload).not.toHaveBeenCalled();
  });

  it('does not reload on a first visit, when the worker installs for the first time', () => {
    const { sw, takeOver } = fakeWorker(false);
    const reload = vi.fn();
    reloadOnNewVersion(sw, { pathname: '/login', reload });
    takeOver();
    expect(reload).not.toHaveBeenCalled();
    takeOver();
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it('knows which pages are safe', () => {
    expect(isSafeToReload('/login')).toBe(true);
    expect(isSafeToReload('/set-password')).toBe(true);
    expect(isSafeToReload('/login-next')).toBe(false);
    expect(isSafeToReload('/users')).toBe(false);
  });
});
