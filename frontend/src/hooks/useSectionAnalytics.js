/**
 * useSectionAnalytics Hook
 * =========================
 * Observes portfolio section visibility using IntersectionObserver and logs
 * each viewed section at most once per page visit to understand engagement
 * without invasive scroll tracking or inflating event counts.
 */

import { useEffect, useRef } from 'react';
import { trackSectionView } from '../services/analyticsService';

const DEFAULT_SECTIONS = [
  'home',
  'about',
  'skills',
  'projects',
  'experience',
  'contact',
];

export const useSectionAnalytics = (sectionIds = DEFAULT_SECTIONS) => {
  const viewedRef = useRef(new Set());

  useEffect(() => {
    if (typeof window === 'undefined' || typeof IntersectionObserver === 'undefined') {
      return undefined;
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting && entry.target?.id) {
            const sectionId = entry.target.id;
            if (!viewedRef.current.has(sectionId)) {
              viewedRef.current.add(sectionId);
              trackSectionView(sectionId);
            }
          }
        });
      },
      {
        // Low threshold so tall sections (e.g. projects/experience on mobile) register reliably
        threshold: 0.15,
      }
    );

    const observedElements = [];
    sectionIds.forEach((id) => {
      const el = document.getElementById(id);
      if (el) {
        observer.observe(el);
        observedElements.push(el);
      }
    });

    return () => {
      observedElements.forEach((el) => observer.unobserve(el));
      observer.disconnect();
    };
  }, [sectionIds]);
};

export default useSectionAnalytics;
