// Central configuration for the customer-facing product demo video.
// Paste your YouTube video URL (watch, youtu.be, shorts, or embed link) below,
// or set REACT_APP_DEMO_VIDEO_URL in your frontend environment.
export const DEMO_VIDEO_URL =
  process.env.REACT_APP_DEMO_VIDEO_URL || 'https://youtu.be/q_t069p7S6Y';

/**
 * Extracts an 11-character YouTube video ID from common URL formats.
 * @param {string} rawUrl
 * @returns {string|null}
 */
export function extractYouTubeVideoId(rawUrl) {
  if (!rawUrl || typeof rawUrl !== 'string') return null;
  const trimmed = rawUrl.trim();
  if (!trimmed) return null;

  if (/^[a-zA-Z0-9_-]{11}$/.test(trimmed)) {
    return trimmed;
  }

  try {
    const parsed = new URL(trimmed);
    const host = parsed.hostname.replace(/^www\./, '').toLowerCase();

    if (host === 'youtu.be') {
      const id = parsed.pathname.split('/').filter(Boolean)[0];
      return id && /^[a-zA-Z0-9_-]{11}$/.test(id) ? id : null;
    }

    if (host === 'youtube.com' || host === 'm.youtube.com' || host === 'youtube-nocookie.com') {
      const v = parsed.searchParams.get('v');
      if (v && /^[a-zA-Z0-9_-]{11}$/.test(v)) return v;

      const parts = parsed.pathname.split('/').filter(Boolean);
      if (parts.length >= 2 && ['embed', 'shorts', 'live', 'v'].includes(parts[0])) {
        const candidate = parts[1];
        return /^[a-zA-Z0-9_-]{11}$/.test(candidate) ? candidate : null;
      }
    }
  } catch {
    return null;
  }

  return null;
}

/**
 * Returns an embeddable YouTube URL or null when no valid video URL is set.
 * @param {string} rawUrl
 * @param {{ autoplay?: boolean }} options
 * @returns {string|null}
 */
export function getYouTubeEmbedUrl(rawUrl = DEMO_VIDEO_URL, { autoplay = true } = {}) {
  const id = extractYouTubeVideoId(rawUrl);
  if (!id) return null;
  const autoplayFlag = autoplay ? 1 : 0;
  return `https://www.youtube.com/embed/${id}?autoplay=${autoplayFlag}&rel=0&modestbranding=1`;
}
