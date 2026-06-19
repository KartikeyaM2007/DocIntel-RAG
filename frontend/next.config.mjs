/** @type {import('next').NextConfig} */
const nextConfig = {
  images: {
    remotePatterns: [
      { protocol: 'http', hostname: 'localhost', port: '8000', pathname: '/api/page-image/**' },
      { protocol: 'https', hostname: '**', pathname: '/api/page-image/**' }
    ]
  }
};

export default nextConfig;
