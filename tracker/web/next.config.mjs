// Static export. On Vercel the site is served under the hub at whosyurgoat.app/ai,
// so the base path defaults to /ai there; local builds use "" unless
// NEXT_PUBLIC_BASE_PATH is set.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? (process.env.VERCEL ? "/ai" : "");
/** @type {import('next').NextConfig} */
const nextConfig = {
  // Static export everywhere except Vercel, which serves Next natively (needed for basePath).
  output: process.env.VERCEL ? undefined : "export",
  basePath,
  env: { NEXT_PUBLIC_BASE_PATH: basePath },
  assetPrefix: basePath || undefined,
  images: { unoptimized: true },
  trailingSlash: true,
};
export default nextConfig;
