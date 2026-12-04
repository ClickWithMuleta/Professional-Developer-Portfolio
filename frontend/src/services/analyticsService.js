/**
 * Privacy-Conscious Analytics Service (Umami Cloud)
 * ==================================================
 * Lightweight, cookieless analytics wrapper configured via environment variables.
 *
 * Privacy Guarantees:
 *   - No cookies, no localStorage tracking IDs, and no cross-site fingerprinting.
 *   - Honors visitor Do-Not-Track (`DNT`) browser settings (`navigator.doNotTrack` / `window.doNotTrack`).
 *   - Automatically disabled on localhost/127.0.0.1 and automated webdriver bots.
 *   - Strips query strings (`data-exclude-search="true"`).
 *   - Enforces a strict PII blocklist on all custom event payloads.
 *   - Never exposes private API secrets — uses public `VITE_UMAMI_WEBSITE_ID` only.
 */

const DEFAULT_UMAMI_SCRIPT_URL = 'https://cloud.umami.is/script.js';
const SCRIPT_ELEMENT_ID = 'umami-analytics-script';
const MAX_PENDING_EVENTS = 10;

let pendingEvents = [];
let scriptLoadFailed = false;

const PII_BLOCKED_KEYS = new Set([
  'name',
  'full_name',
  'fullname',
  'sender_name',
  'email',
  'sender_email',
  'phone',
  'message',
  'message_body',
  'subject',
  'ip',
  'ip_address',
  'token',
  'password',
  'address',
]);

/**
 * Resolve public Umami configuration from Vite/Node environment.
 */
export const getAnalyticsConfig = (envOverride) => {
  const envSource =
    envOverride ||
    (typeof import.meta !== 'undefined' && import.meta.env) ||
    (typeof process !== 'undefined' && process.env) ||
    {};

  const websiteId = (envSource.VITE_UMAMI_WEBSITE_ID || '').trim();
  const scriptUrl = (envSource.VITE_UMAMI_SCRIPT_URL || DEFAULT_UMAMI_SCRIPT_URL).trim();
  const domains = (envSource.VITE_UMAMI_DOMAINS || '').trim();

  return {
    websiteId,
    scriptUrl,
    domains,
    isConfigured: Boolean(websiteId),
  };
};

/**
 * Check whether the visitor has opted out via Do Not Track.
 */
export const isDoNotTrackEnabled = (win = typeof window !== 'undefined' ? window : null, nav = typeof navigator !== 'undefined' ? navigator : null) => {
  const dnt = nav?.doNotTrack || win?.doNotTrack || nav?.msDoNotTrack;
  return dnt === '1' || dnt === 'yes';
};

/**
 * Check if running on local development hostnames or automated test browsers.
 */
export const isExcludedEnvironment = (win = typeof window !== 'undefined' ? window : null, nav = typeof navigator !== 'undefined' ? navigator : null) => {
  if (!win || !win.location) return true;
  const host = (win.location.hostname || '').toLowerCase();
  if (host === 'localhost' || host === '127.0.0.1' || host === '[::1]') {
    return true;
  }
  if (nav?.webdriver) {
    return true;
  }
  return false;
};

/**
 * Strip any potentially sensitive/PII fields and cap string length.
 */
export const sanitizeEventPayload = (data) => {
  if (!data || typeof data !== 'object' || Array.isArray(data)) {
    return undefined;
  }

  const clean = {};
  for (const [key, value] of Object.entries(data)) {
    const normalizedKey = String(key).trim().toLowerCase();
    if (!normalizedKey || PII_BLOCKED_KEYS.has(normalizedKey)) {
      continue;
    }
    if (value === null || value === undefined) continue;
    if (typeof value === 'string') {
      clean[key] = value.trim().slice(0, 100);
    } else if (typeof value === 'number' || typeof value === 'boolean') {
      clean[key] = value;
    }
  }

  return Object.keys(clean).length > 0 ? clean : undefined;
};

/**
 * Inject Umami script asynchronously with `defer` if configured and permitted.
 * Flushes any early events (such as initial Hero section view) once loaded.
 * Safe to call multiple times (idempotent).
 */
export const initAnalytics = (configOverride) => {
  if (typeof document === 'undefined' || typeof window === 'undefined') {
    return false;
  }

  const config = getAnalyticsConfig(configOverride);
  if (!config.isConfigured) return false;
  if (isExcludedEnvironment()) return false;
  if (isDoNotTrackEnabled()) return false;

  if (document.getElementById(SCRIPT_ELEMENT_ID)) {
    return true;
  }

  scriptLoadFailed = false;
  const script = document.createElement('script');
  script.id = SCRIPT_ELEMENT_ID;
  script.src = config.scriptUrl;
  script.defer = true;
  script.async = true;
  script.setAttribute('data-website-id', config.websiteId);
  script.setAttribute('data-do-not-track', 'true');
  script.setAttribute('data-exclude-search', 'true');

  if (config.domains) {
    script.setAttribute('data-domains', config.domains);
  }

  script.onload = () => {
    const umami = window?.umami;
    if (umami && typeof umami.track === 'function' && pendingEvents.length > 0) {
      const queued = [...pendingEvents];
      pendingEvents = [];
      queued.forEach(({ name, data }) => {
        try {
          if (data) {
            umami.track(name, data);
          } else {
            umami.track(name);
          }
        } catch {
          // Ignore individual event errors
        }
      });
    }
  };

  script.onerror = () => {
    scriptLoadFailed = true;
    pendingEvents = [];
  };

  document.head.appendChild(script);
  return true;
};

/**
 * Send a sanitized custom event to Umami without blocking UI interactions.
 * Queues briefly if the async Umami script is still loading; silently no-ops
 * if blocked, unconfigured, DNT enabled, or running locally.
 */
export const trackEvent = (eventName, eventData, { win = typeof window !== 'undefined' ? window : null, nav = typeof navigator !== 'undefined' ? navigator : null, configOverride } = {}) => {
  if (!eventName || typeof eventName !== 'string') return false;
  const config = getAnalyticsConfig(configOverride);
  if (!config.isConfigured) return false;
  if (isExcludedEnvironment(win, nav)) return false;
  if (isDoNotTrackEnabled(win, nav)) return false;
  if (scriptLoadFailed) return false;

  const cleanName = eventName.trim().slice(0, 50);
  const cleanData = sanitizeEventPayload(eventData);
  const umami = win?.umami;

  if (!umami || typeof umami.track !== 'function') {
    if (typeof document !== 'undefined' && document.getElementById(SCRIPT_ELEMENT_ID)) {
      if (pendingEvents.length < MAX_PENDING_EVENTS) {
        pendingEvents.push({ name: cleanName, data: cleanData });
        return true;
      }
    }
    return false;
  }

  try {
    if (cleanData) {
      umami.track(cleanName, cleanData);
    } else {
      umami.track(cleanName);
    }
    return true;
  } catch {
    return false;
  }
};

// ---------------------------------------------------------------------------
// Domain-Specific Portfolio Analytics Events
// ---------------------------------------------------------------------------

export const trackSectionView = (sectionId, options) =>
  trackEvent('section_view', { section: sectionId }, options);

export const trackProjectClick = ({ slug, title, action }, options) =>
  trackEvent(
    'project_click',
    {
      project: slug || title || 'unknown',
      action: action === 'demo' ? 'demo' : 'github',
    },
    options
  );

export const trackResumeDownload = (source = 'hero', options) =>
  trackEvent('resume_download', { source }, options);

export const trackContactConversion = (options) =>
  trackEvent('contact_conversion', { status: 'submitted' }, options);

export default {
  initAnalytics,
  trackEvent,
  trackSectionView,
  trackProjectClick,
  trackResumeDownload,
  trackContactConversion,
  getAnalyticsConfig,
  isDoNotTrackEnabled,
  isExcludedEnvironment,
  sanitizeEventPayload,
};
