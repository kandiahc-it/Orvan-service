import React from 'react';

/**
 * Renders the crisp ORVAN AI square brand mark across navigation, auth, and footer surfaces.
 */
function OrvanLogo({ size = 34 }) {
  return (
    <img
      src={`${process.env.PUBLIC_URL || ''}/orvan-logo.png`}
      alt="ORVAN AI"
      width={size}
      height={size}
      style={{
        borderRadius: `${Math.max(6, Math.round(size * 0.24))}px`,
        display: 'block',
        objectFit: 'cover',
        flexShrink: 0
      }}
    />
  );
}

export default OrvanLogo;
