// DDC-CWICR-OE: DataDrivenConstruction · OpenConstructionERP

/**
 * Pages where reloading loses nothing: no one is in the middle of work there.
 * Everywhere else a reload could throw away a half-filled form, so the new
 * version waits for the next full page load instead.
 */
export const SAFE_TO_RELOAD_PATHS = ['/login', '/forgot-password', '/set-password', '/auth/reset'];

export function isSafeToReload(pathname: string): boolean {
  return SAFE_TO_RELOAD_PATHS.some((p) => pathname === p || pathname.startsWith(`${p}/`));
}

/**
 * Reload into a new release as soon as its service worker takes over, but only
 * on a page where that loses nothing.
 *
 * The workbox worker (registerType ``autoUpdate``, ``skipWaiting`` +
 * ``clientsClaim``) installs a new release in the background, yet the page that
 * is already open keeps running the code it loaded. After a redeploy the first
 * visit to the sign-in screen therefore showed the previous release's screens
 * until a second reload, which staff read as the change not having shipped.
 *
 * Only a *change* of controller triggers the reload: on a first visit there was
 * no controller before, and reloading then would only cost a round trip.
 */
export function reloadOnNewVersion(
  sw: Pick<ServiceWorkerContainer, 'controller' | 'addEventListener'> | undefined = typeof navigator !== 'undefined' &&
  'serviceWorker' in navigator
    ? navigator.serviceWorker
    : undefined,
  location: Pick<Location, 'pathname' | 'reload'> = window.location,
): void {
  if (!sw) return;
  let hadController = !!sw.controller;
  let reloading = false;
  sw.addEventListener('controllerchange', () => {
    if (!hadController) {
      hadController = true;
      return;
    }
    if (reloading || !isSafeToReload(location.pathname)) return;
    reloading = true;
    location.reload();
  });
}
