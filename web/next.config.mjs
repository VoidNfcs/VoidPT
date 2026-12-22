/** @type {import('next').NextConfig} */
const nextConfig = {
  output: 'export',
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
  poweredByHeader: false,
  // The exported UI is served from a loopback HTTP server inside the desktop
  // shell. A fixed empty base path keeps /_next/* asset URLs valid.
  assetPrefix: undefined,
};

export default nextConfig;
