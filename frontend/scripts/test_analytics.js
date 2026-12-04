/**
 * Privacy-Conscious Analytics Unit Tests
 * ======================================
 * Runs via: node frontend/scripts/test_analytics.js
 */

import assert from 'node:assert';
import {
  getAnalyticsConfig,
  isDoNotTrackEnabled,
  isExcludedEnvironment,
  sanitizeEventPayload,
  trackEvent,
  trackSectionView,
  trackProjectClick,
  trackResumeDownload,
  trackContactConversion,
} from '../src/services/analyticsService.js';

console.log('\n=================================================');
console.log('  PRIVACY ANALYTICS — SERVICE & GUARDRAIL TESTS');
console.log('=================================================\n');

const test = (name, fn) => {
  try {
    fn();
    console.log(`  [PASS] ${name}`);
  } catch (err) {
    console.error(`  [FAIL] ${name}`);
    console.error(`         ${err.message}`);
    process.exitCode = 1;
  }
};

test('getAnalyticsConfig stays disabled when VITE_UMAMI_WEBSITE_ID is missing', () => {
  const cfg = getAnalyticsConfig({});
  assert.strictEqual(cfg.isConfigured, false);
  assert.strictEqual(cfg.websiteId, '');
  assert.strictEqual(cfg.scriptUrl, 'https://cloud.umami.is/script.js');
});

test('getAnalyticsConfig resolves public website ID cleanly', () => {
  const cfg = getAnalyticsConfig({
    VITE_UMAMI_WEBSITE_ID: 'ab12cd34-5678-90ef-1234-567890abcdef',
  });
  assert.strictEqual(cfg.isConfigured, true);
  assert.strictEqual(cfg.websiteId, 'ab12cd34-5678-90ef-1234-567890abcdef');
});

test('isDoNotTrackEnabled respects browser DNT signals', () => {
  assert.strictEqual(isDoNotTrackEnabled({}, { doNotTrack: '1' }), true);
  assert.strictEqual(isDoNotTrackEnabled({ doNotTrack: '1' }, {}), true);
  assert.strictEqual(isDoNotTrackEnabled({}, { doNotTrack: 'yes' }), true);
  assert.strictEqual(isDoNotTrackEnabled({}, { doNotTrack: '0' }), false);
  assert.strictEqual(isDoNotTrackEnabled({}, {}), false);
});

test('isExcludedEnvironment blocks localhost, loopback, and headless bots', () => {
  assert.strictEqual(isExcludedEnvironment({ location: { hostname: 'localhost' } }, {}), true);
  assert.strictEqual(isExcludedEnvironment({ location: { hostname: '127.0.0.1' } }, {}), true);
  assert.strictEqual(
    isExcludedEnvironment({ location: { hostname: 'muleta.pages.dev' } }, { webdriver: true }),
    true
  );
  assert.strictEqual(
    isExcludedEnvironment({ location: { hostname: 'muleta.pages.dev' } }, { webdriver: false }),
    false
  );
});

test('sanitizeEventPayload strips all PII fields and retains safe non-PII attributes', () => {
  const clean = sanitizeEventPayload({
    project: 'moibirr',
    action: 'demo',
    email: 'visitor@example.com',
    name: 'Jane Doe',
    sender_email: 'secret@example.com',
    message: 'Private inquiry body',
    subject: 'Private subject',
    ip_address: '1.2.3.4',
    token: 'secret-token',
    emptyField: null,
  });

  assert.deepStrictEqual(clean, {
    project: 'moibirr',
    action: 'demo',
  });
});

test('trackEvent blocks tracking when DNT is enabled or on localhost', () => {
  let called = 0;
  const mockUmami = { track: () => { called += 1; } };
  const configOverride = { VITE_UMAMI_WEBSITE_ID: 'public-site-id' };

  // Localhost blocked
  assert.strictEqual(
    trackEvent('section_view', { section: 'hero' }, {
      win: { location: { hostname: 'localhost' }, umami: mockUmami },
      nav: {},
      configOverride,
    }),
    false
  );

  // DNT blocked
  assert.strictEqual(
    trackEvent('section_view', { section: 'hero' }, {
      win: { location: { hostname: 'muleta.pages.dev' }, umami: mockUmami },
      nav: { doNotTrack: '1' },
      configOverride,
    }),
    false
  );

  assert.strictEqual(called, 0);
});

test('domain tracking helpers emit expected non-PII payloads in production', () => {
  const captured = [];
  const win = {
    location: { hostname: 'muleta.pages.dev' },
    umami: {
      track: (name, data) => captured.push({ name, data }),
    },
  };
  const nav = { doNotTrack: '0', webdriver: false };
  const opts = {
    win,
    nav,
    configOverride: { VITE_UMAMI_WEBSITE_ID: 'public-site-id' },
  };

  assert.strictEqual(trackSectionView('projects', opts), true);
  assert.strictEqual(trackProjectClick({ slug: 'moibirr', action: 'demo' }, opts), true);
  assert.strictEqual(trackResumeDownload('hero', opts), true);
  assert.strictEqual(trackContactConversion(opts), true);

  assert.deepStrictEqual(captured, [
    { name: 'section_view', data: { section: 'projects' } },
    { name: 'project_click', data: { project: 'moibirr', action: 'demo' } },
    { name: 'resume_download', data: { source: 'hero' } },
    { name: 'contact_conversion', data: { status: 'submitted' } },
  ]);
});

console.log('\n=================================================');
if (process.exitCode) {
  console.log('  RESULT: SOME TESTS FAILED');
} else {
  console.log('  RESULT: ALL 7 ANALYTICS TESTS PASSED ✓');
}
console.log('=================================================\n');
